"""
Istanbul Earthquake: Telecom Network Capacity Analysis Using Maximum Flow

Decision-support prototype. Telecom link capacities and demand values are
synthetic proxies. Building stock vulnerability and soil amplification risk
are grounded in AFAD, KOERI, and IBB District Loss Estimate Booklet data.
"""

import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

RESULTS_DIR = Path(BASE_DIR/"results")
RESULTS_DIR.mkdir(exist_ok=True)


SOURCE = "IBB_AKOM"

# Two-layer damage simulation:
# Layer 1 - power loss: backbone inputs cut ~50% (2023 Kahramanmaras data)
# Layer 2 - physical damage: European-side links cut ~60% (April 2025 Mw 6.2 data)
DAMAGE = {
    ("IBB_AKOM", "European_Backbone_Hub"): 60,
    ("IBB_AKOM", "Anatolian_Backbone_Hub"): 50,
    ("European_Backbone_Hub", "Avcilar_Emergency_Node"): 35,
    ("European_Backbone_Hub", "Kucukcekmece_Emergency_Node"): 40,
    ("European_Backbone_Hub", "Zeytinburnu_Emergency_Node"): 35,
    ("European_Backbone_Hub", "Esenyurt_Emergency_Node"): 45,
    ("European_Backbone_Hub", "Fatih_Emergency_Node"): 45,
    ("Anatolian_Backbone_Hub", "Maltepe_Emergency_Node"): 40,
    ("Anatolian_Backbone_Hub", "Kartal_Emergency_Node"): 45,
    ("Anatolian_Backbone_Hub", "Pendik_Emergency_Node"): 40,
    ("Anatolian_Backbone_Hub", "Tuzla_Emergency_Node"): 35,
    ("Avcilar_Emergency_Node", "Search_and_Rescue_Field_Team"): 15,
    ("Kucukcekmece_Emergency_Node", "Search_and_Rescue_Field_Team"): 20,
    ("Esenyurt_Emergency_Node", "Esenyurt_Devlet_Hastanesi"): 35,
    ("Pendik_Emergency_Node", "Marmara_Pendik_EAH"): 35,
}

# --- Load data ---
network_df = pd.read_csv(BASE_DIR/"data"/"network_data.csv")
demand_df = pd.read_csv(BASE_DIR/"data"/"district_demand.csv")

# --- Build graphs ---
G = nx.DiGraph()
for _, row in network_df.iterrows():
    G.add_edge(row["source"], row["target"],
               capacity=int(row["capacity"]), status=str(row["status"]))

G_damaged = G.copy()
for (u, v), cap in DAMAGE.items():
    if G_damaged.has_edge(u, v):
        G_damaged[u][v]["capacity"] = cap
        G_damaged[u][v]["status"] = "damaged"

# --- Maximum flow ---
district_nodes = demand_df["target_node"].tolist()
all_targets = district_nodes + ["Istanbul_AFAD", "Istanbul_112_Call_Center", "Search_and_Rescue_Field_Team"]

baseline_flow = {}
damaged_flow = {}
for t in all_targets:
    baseline_flow[t], _ = nx.maximum_flow(G, SOURCE, t, capacity="capacity")
    damaged_flow[t], _ = nx.maximum_flow(G_damaged, SOURCE, t, capacity="capacity")

# --- Capacity gap ---
rows = []
for _, r in demand_df.iterrows():
    t = r["target_node"]
    rows.append({
        "district": r["district"],
        "risk_level": r["risk_level"],
        "building_stock_vulnerability": r["building_stock_vulnerability"],
        "soil_amplification_risk": r["soil_amplification_risk"],
        "population_pressure": r["population_pressure"],
        "healthcare_importance": r["healthcare_importance"],
        "estimated_demand": int(r["estimated_demand"]),
        "available_capacity": baseline_flow[t],
        "capacity_gap": baseline_flow[t] - int(r["estimated_demand"]),
        "damaged_capacity": damaged_flow[t],
        "damaged_gap": damaged_flow[t] - int(r["estimated_demand"]),
    })

gap_df = pd.DataFrame(rows)
baseline_gap = gap_df.sort_values("capacity_gap")
damaged_gap = gap_df.sort_values("damaged_gap")

# --- Minimum cut ---
bottlenecks = {}
for t in district_nodes:
    cut_val, (reachable, non_reachable) = nx.minimum_cut(G_damaged, SOURCE, t, capacity="capacity")
    cut_edges = [
        (u, v, G_damaged[u][v]["capacity"])
        for u in reachable
        for v in G_damaged.successors(u)
        if v in non_reachable
    ]
    bottlenecks[t] = {"cut_value": cut_val, "cut_edges": cut_edges}

# --- Save results ---
with open(RESULTS_DIR / "solution_output.txt", "w", encoding="utf-8") as f:
    f.write("Risk-Based Emergency Communication Capacity Planning - Istanbul Earthquake Response\n")
    f.write("=" * 85 + "\n\n")

    f.write("Baseline Maximum Flow Results\n" + "-" * 30 + "\n")
    for t, v in baseline_flow.items():
        f.write(f"  {SOURCE} -> {t}: {v} requests/min\n")

    f.write("\nDamaged Network Maximum Flow Results\n" + "-" * 30 + "\n")
    for t, v in damaged_flow.items():
        f.write(f"  {SOURCE} -> {t}: {v} requests/min\n")

    baseline_cols = ["district", "risk_level", "building_stock_vulnerability",
                     "soil_amplification_risk", "population_pressure",
                     "healthcare_importance", "estimated_demand",
                     "available_capacity", "capacity_gap"]
    f.write("\nDistrict Demand Gap - Baseline Scenario\n" + "-" * 30 + "\n")
    f.write(baseline_gap[baseline_cols].to_string(index=False) + "\n\n")

    damaged_cols = ["district", "risk_level", "building_stock_vulnerability",
                    "soil_amplification_risk", "population_pressure",
                    "healthcare_importance", "estimated_demand",
                    "damaged_capacity", "damaged_gap"]
    f.write("District Demand Gap - Damaged Scenario\n" + "-" * 30 + "\n")
    f.write(damaged_gap[damaged_cols].rename(columns={"damaged_capacity": "available_capacity",
                                                       "damaged_gap": "capacity_gap"}).to_string(index=False) + "\n\n")

    f.write("Top 5 Districts by Capacity Gap (Damaged Scenario)\n" + "-" * 30 + "\n")
    top5_cols = ["district", "risk_level", "building_stock_vulnerability",
                 "soil_amplification_risk", "population_pressure",
                 "healthcare_importance", "estimated_demand", "damaged_capacity", "damaged_gap"]
    f.write(damaged_gap.head(5)[top5_cols].rename(columns={"damaged_capacity": "available_capacity",
                                                             "damaged_gap": "capacity_gap"}).to_string(index=False) + "\n\n")

    f.write("Bottleneck Analysis - Damaged Network\n" + "-" * 30 + "\n")
    for t, data in bottlenecks.items():
        f.write(f"\nTarget: {t}\nMinimum cut value: {data['cut_value']}\nCut edges:\n")
        for u, v, c in data["cut_edges"]:
            f.write(f"  {u} -> {v}, capacity={c}\n")

    f.write("\nManagerial Interpretation\n" + "-" * 30 + "\n")
    f.write(
        "Every district has a negative capacity gap even in the undamaged baseline - a major\n"
        "earthquake will overwhelm communication infrastructure regardless of network state.\n\n"
        "Key findings:\n"
        "- Pendik (-85) and Kartal (-80): worst gaps after damage. Anatolian-side districts\n"
        "  with major seismically-isolated hospitals (Marmara Pendik EAH and Kartal Lutfi\n"
        "  Kirdar Sehir Hastanesi). Single backbone path, no satellite or mobile fallback -\n"
        "  backbone failure means total communication loss.\n"
        "- Maltepe and Tuzla (-75 each): same structural reason.\n"
        "- Fatih (-65): highest projected human toll - 1,484 deaths (IBB Mw 7.5 estimate),\n"
        "  driven by extreme density and Ottoman-era building stock (vulnerability score 5).\n"
        "- Kucukcekmece and Avcilar: highest soil amplification risk (score 5), confirmed\n"
        "  by April 2025 Mw 6.2 peak ground acceleration records.\n\n"
        "Recommended actions:\n"
        "1. Pre-position mobile base stations in Pendik, Kartal, Maltepe, Tuzla.\n"
        "2. Deploy generator-backed nodes at all district sites (dominant failure: power loss).\n"
        "3. Establish a Bosphorus marine relay to connect the two backbone hubs.\n"
    )

print(f"Results saved to {RESULTS_DIR / 'solution_output.txt'}")

# --- Visualizations ---

import matplotlib.patches as mpatches

node_colors_map = {
    "IBB_AKOM": "gold",
    "Istanbul_AFAD": "orange", "Istanbul_112_Call_Center": "orange",
    "European_Backbone_Hub": "steelblue", "Anatolian_Backbone_Hub": "steelblue",
    "Mobile_Command_Unit": "mediumpurple", "Backup_Satellite_Link": "mediumpurple",
    # European-side district nodes
    "Avcilar_Emergency_Node": "lightcoral",
    "Kucukcekmece_Emergency_Node": "lightcoral",
    "Zeytinburnu_Emergency_Node": "lightcoral",
    "Beylikduzu_Emergency_Node": "lightcoral",
    "Esenyurt_Emergency_Node": "lightcoral",
    "Fatih_Emergency_Node": "lightcoral",
    # Anatolian-side district nodes
    "Maltepe_Emergency_Node": "lightsalmon",
    "Kartal_Emergency_Node": "lightsalmon",
    "Pendik_Emergency_Node": "lightsalmon",
    "Tuzla_Emergency_Node": "lightsalmon",
    "Search_and_Rescue_Field_Team": "limegreen",
}
key_nodes = list(node_colors_map.keys())
fixed_pos = {
    "IBB_AKOM": (0, 0),
    "Istanbul_AFAD": (-2, -1.5), "Backup_Satellite_Link": (0, -1.5), "Istanbul_112_Call_Center": (2, -1.5),
    "European_Backbone_Hub": (-4, -3.5), "Mobile_Command_Unit": (0, -3.5), "Anatolian_Backbone_Hub": (4, -3.5),
    # European-side districts (y = -6)
    "Avcilar_Emergency_Node":      (-8,   -6),
    "Kucukcekmece_Emergency_Node": (-6.5, -6),
    "Zeytinburnu_Emergency_Node":  (-5,   -6),
    "Beylikduzu_Emergency_Node":   (-3.5, -6),
    "Esenyurt_Emergency_Node":     (-2,   -6),
    "Fatih_Emergency_Node":        (-0.5, -6),
    # Anatolian-side districts (y = -6)
    "Maltepe_Emergency_Node": (1.5, -6),
    "Kartal_Emergency_Node":  (3,   -6),
    "Pendik_Emergency_Node":  (4.5, -6),
    "Tuzla_Emergency_Node":   (6,   -6),
    "Search_and_Rescue_Field_Team": (0, -8),
}
legend_patches = [
    mpatches.Patch(color="gold",         label="IBB AKOM (Source)"),
    mpatches.Patch(color="orange",       label="Coordination (AFAD, 112)"),
    mpatches.Patch(color="steelblue",    label="Backbone Hubs"),
    mpatches.Patch(color="mediumpurple", label="Support Nodes"),
    mpatches.Patch(color="lightcoral",   label="European District Nodes"),
    mpatches.Patch(color="lightsalmon",  label="Anatolian District Nodes"),
    mpatches.Patch(color="limegreen",    label="Field Team (Sink)"),
]

def draw_network(graph, path, title):
    G_sub = graph.subgraph(key_nodes)
    node_color_list = [node_colors_map[n] for n in G_sub.nodes()]
    labels = {n: n.replace("_", "\n") for n in G_sub.nodes()}
    edge_labels = {(u, v): graph[u][v]["capacity"] for u, v in G_sub.edges()}
    normal = [(u, v) for u, v in G_sub.edges() if graph[u][v].get("status") != "damaged"]
    damaged_edges = [(u, v) for u, v in G_sub.edges() if graph[u][v].get("status") == "damaged"]
    fig, ax = plt.subplots(figsize=(22, 12))
    nx.draw_networkx_nodes(G_sub, fixed_pos, node_color=node_color_list, node_size=2000, ax=ax)
    nx.draw_networkx_labels(G_sub, fixed_pos, labels=labels, font_size=7, ax=ax)
    nx.draw_networkx_edges(G_sub, fixed_pos, edgelist=normal, arrows=True, arrowsize=20,
                           edge_color="gray", width=1.5, ax=ax, connectionstyle="arc3,rad=0.1")
    nx.draw_networkx_edges(G_sub, fixed_pos, edgelist=damaged_edges, arrows=True, arrowsize=20,
                           edge_color="red", width=2, ax=ax, connectionstyle="arc3,rad=0.1")
    nx.draw_networkx_edge_labels(G_sub, fixed_pos, edge_labels=edge_labels, font_size=7, ax=ax)
    ax.legend(handles=legend_patches, loc="lower right", fontsize=8)
    ax.set_title(title, fontsize=12)
    ax.axis("off")
    plt.tight_layout()
    plt.savefig(path, dpi=150, facecolor="white")
    plt.close()

draw_network(G, RESULTS_DIR / "network_visualization.png",
             "Istanbul Emergency Communication Network - Core Topology (Baseline)")
draw_network(G_damaged, RESULTS_DIR / "damaged_network_visualization.png",
             "Istanbul Emergency Communication Network - Core Topology (Post-Damage)")
print("Network visualizations saved.")

# Flow comparison chart
labels = [t.replace("_Emergency_Node", "") for t in district_nodes]
x = range(len(district_nodes))
fig, ax = plt.subplots(figsize=(14, 6))
ax.bar([i - 0.2 for i in x], [baseline_flow[t] for t in district_nodes], 0.4,
       label="Baseline", color="steelblue")
ax.bar([i + 0.2 for i in x], [damaged_flow[t] for t in district_nodes], 0.4,
       label="Damaged", color="tomato")
ax.set_xticks(list(x))
ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=9)
ax.set_ylabel("Max Flow (requests/min)")
ax.set_title("Baseline vs Damaged Maximum Flow per District")
ax.legend()
ax.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig(RESULTS_DIR / "flow_comparison_chart.png", dpi=150)
plt.close()
print("Flow comparison chart saved.")

# Capacity gap chart
colors = ["tomato" if g < 0 else "steelblue" for g in damaged_gap["damaged_gap"]]
fig, ax = plt.subplots(figsize=(13, 6))
ax.barh(damaged_gap["district"], damaged_gap["damaged_gap"], color=colors)
ax.axvline(0, color="black", linewidth=0.8)
ax.set_xlabel("Capacity Gap (requests/min)")
ax.set_title("District Capacity Gap - Damaged Scenario (negative = shortfall)")
ax.grid(axis="x", alpha=0.3)
plt.tight_layout()
plt.savefig(RESULTS_DIR / "demand_gap_chart.png", dpi=150)
plt.close()
print("Demand gap chart saved.")
