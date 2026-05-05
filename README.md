# Istanbul Earthquake: Telecom Network Capacity Analysis Using Maximum Flow

---

## 1. Real-World Problem Context

Istanbul sits directly above the North Anatolian Fault. Kandilli Observatory (KOERI) and IBB experts estimate a 65% probability of a magnitude 7.0+ earthquake in the Marmara Sea within the next 30 years.

The 2023 Kahramanmaraş earthquakes demonstrated that mobile communication failures result from two distinct causes: power grid collapse and physical infrastructure damage. AFAD field reports documented both base station destruction and power-related outages at surviving stations. This motivated the project's two-layer damage model.

The April 2025 Mw 6.2 earthquake (the strongest to hit Istanbul since 1999) showed that 80% of building damage was concentrated on the European side, which is why the damage model applies heavier reductions to European-side links.

IBB district loss estimate booklets project up to 1,484 deaths in Fatih and 668 in Zeytinburnu under a Mw 7.5 scenario. We used these projections to guide which districts to include and how to set relative demand levels.

---

## 2. Problem Definition

This project models Istanbul's emergency communication network as a directed flow graph and asks: **how much coordination capacity can IBB AKOM deliver to each at-risk district, and which districts face the worst shortfalls when the network is damaged?**

The goal is to identify capacity gaps so that planners can prioritize mobile base station deployment, backup satellite links, and hospital communication hardening before a disaster strikes.

> **Disclaimer:** This is a decision-support prototype. Telecom link capacities, routing topology, and demand values are synthetic or proxy-based, as no publicly available data exists for Istanbul's emergency telecom infrastructure. District risk parameters (building stock vulnerability, soil amplification risk) are grounded in published AFAD, KOERI, and IBB data.

---

## 3. Network Model

```
IBB_AKOM (Source)
    ├── Istanbul_AFAD
    ├── Istanbul_112_Call_Center
    ├── European_Backbone_Hub ─── 6 European districts ─── hospitals
    ├── Anatolian_Backbone_Hub ── 4 Anatolian districts ── hospitals
    ├── Mobile_Command_Unit ───── 5 districts (backup path)
    └── Backup_Satellite_Link ─── 3 districts (tertiary path)
                                        └── Search_and_Rescue_Field_Team (Sink)
```

The network reflects the actual institutional structure of Istanbul's emergency management system. IBB AKOM is the single coordination source. Communication flows through backbone hubs to district emergency nodes, then to hospitals and the Search and Rescue Field Team.

Each directed edge carries a `capacity` (requests/min) representing the maximum coordination traffic the link can carry, and a `status` field that changes to `damaged` in the earthquake scenario.

---

## 4. Nodes and Edges

**28 nodes total:**
- 3 coordination nodes: IBB AKOM, Istanbul AFAD, Istanbul 112 Call Center
- 4 support nodes: European Backbone Hub, Anatolian Backbone Hub, Mobile Command Unit, Backup Satellite Link
- 10 district emergency nodes (6 European-side, 4 Anatolian-side)
- 10 hospitals: Haseki EAH, Kartal Lütfi Kırdar Şehir Hastanesi, Marmara Pendik EAH, and 7 district devlet hastaneleri
- 1 field operations node: Search and Rescue Field Team

**62 directed edges** across three routing layers:

| Layer | Path | Purpose |
|-------|------|---------|
| Primary | Backbone Hub → District | Main coordination channel |
| Secondary | Mobile Command Unit → District | Backup when backbone is degraded |
| Tertiary | Backup Satellite Link → District | Last-resort narrowband link |

**10 districts selected by official risk data:**

| District | Side | Risk Level | IBB Mw 7.5 Context |
|----------|------|-----------|---------------------|
| Fatih | European | 5 | 1,484 projected deaths |
| Zeytinburnu | European | 5 | 668 projected deaths |
| Esenyurt | European | 5 | 978K population, AFAD red zone |
| Kucukcekmece | European | 5 | Highest soil amplification risk |
| Avcilar | European | 5 | Highest PGA in April 2025 Mw 6.2 |
| Beylikduzu | European | 4 | High soil amplification risk |
| Pendik | Anatolian | 4 | No fallback path, major hospital |
| Kartal | Anatolian | 4 | No fallback path, major hospital |
| Maltepe | Anatolian | 4 | No fallback path |
| Tuzla | Anatolian | 5 | Eastern fault proximity |

---

## 5. Selected Algorithm

### Maximum Flow
`nx.maximum_flow(G, source, target)`: finds the maximum volume of coordination traffic (requests/min) that can be routed from IBB AKOM to each district node. Uses the Preflow-Push algorithm internally.

### Minimum Cut
`nx.minimum_cut(G, source, target)`: identifies the bottleneck edges. By the **Max-Flow Min-Cut theorem**, the minimum cut value always equals the maximum flow value. The cut edges reveal exactly which links are the binding constraints for each district.

### Capacity Gap
```
capacity_gap = available_capacity - estimated_demand
```
A negative gap means demand exceeds what the network can deliver. Districts are ranked by capacity gap ascending so the worst shortfalls appear first.

---

## 6. Python Implementation

```
QUIZ1/
├── data/
│   ├── network_data.csv        # 62 directed edges, 4 columns
│   └── district_demand.csv     # 10 districts, 9 columns
├── src/
│   └── solution.py             # Runnable analysis script (~180 lines)
├── notebooks/
│   └── analysis.ipynb          # Step-by-step Jupyter walkthrough
├── results/                    # Auto-generated on run
│   ├── solution_output.txt
│   ├── network_visualization.png
│   ├── damaged_network_visualization.png
│   ├── flow_comparison_chart.png
│   └── demand_gap_chart.png
├── references/
│   └── references.md
└── requirements.txt
```

`solution.py` loads both CSVs, builds the NetworkX graph, applies the damage scenario, runs maximum flow and minimum cut for all targets, computes capacity gaps, and writes all results and charts to `results/`.

`analysis.ipynb` walks through the same analysis step by step with explanations, intermediate outputs, and colored visualizations. It is the primary explanation document; `solution.py` is the clean runner.

---

## 7. Results

### Baseline vs Damaged Flow Comparison

Baseline capacity ranges from 70 to 150 requests/min across districts. After damage, capacity drops by 0-50% depending on path diversity. Beylikduzu is the only district with no drop; its direct backbone link was not damaged and the hub receives sufficient flow through AFAD and 112 Call Center paths.

![Flow Comparison](results/flow_comparison_chart.png)

### District Demand Gap: Damaged Scenario

Every district has a negative capacity gap in the damaged scenario. All 10 districts also have negative gaps in the undamaged baseline, confirming that a major earthquake will overwhelm communication infrastructure regardless of network state.

![Demand Gap](results/demand_gap_chart.png)

### Top 5 Districts by Capacity Gap (Damaged Scenario)

| Rank | District | Capacity Gap | Available Capacity | Estimated Demand | Risk Level |
|------|----------|--------------|--------------------|------------------|------------|
| 1 | Pendik | -85 | 40 | 125 | 4 |
| 2 | Kartal | -80 | 45 | 125 | 4 |
| 3 | Maltepe | -75 | 40 | 115 | 4 |
| 4 | Tuzla | -75 | 35 | 110 | 5 |
| 5 | Fatih | -65 | 75 | 140 | 5 |

### Network Visualization

**Baseline:**
![Baseline Network](results/network_visualization.png)

**Post-Damage:**
![Damaged Network](results/damaged_network_visualization.png)

### Bottleneck Analysis

For European-side districts, the binding constraints after damage are the `European_Backbone_Hub -> District` link and the `Mobile_Command_Unit -> District` link (capped at 30-35).

For Anatolian-side districts (Pendik, Kartal, Maltepe, Tuzla), the bottleneck is entirely `Anatolian_Backbone_Hub -> District`. These districts have no satellite or mobile command fallback, so a single backbone failure fully isolates them.

---

## 8. Managerial Interpretation

**Pendik (-85) and Kartal (-80)** have the worst capacity gaps. Both host major seismically-isolated hospitals (Marmara Pendik EAH and Kartal Lütfi Kırdar Şehir Hastanesi) and have no fallback path; backbone failure means total communication loss.

**Maltepe and Tuzla (-75 each)** follow for the same structural reason: Anatolian side, single backbone path, no alternative routing.

**Fatih (-65)** carries the highest projected human toll: 1,484 deaths in a Mw 7.5 scenario, driven by extreme density (25,000/km2) and Ottoman-era building stock (vulnerability score 5).

**The Bosphorus crossing** creates a structural divide: the European and Anatolian backbone hubs operate independently. If the cross-strait link fails, the two sides cannot compensate for each other.

**What the results suggest for planners:**

The most urgent need is on the Anatolian side. Pendik, Kartal, Maltepe and Tuzla all have a single backbone path with no fallback, and if that link degrades, communication drops to zero. Pre-positioning mobile base stations in these four districts before a disaster would directly address the worst gaps in the model.

A second issue is power dependency. The 2023 Kahramanmaraş experience showed that power loss alone can cut base station capacity in half, and this model reproduces that effect. Generator-backed nodes at district sites would remove this failure layer entirely.

The third structural problem is the Bosphorus crossing. The European and Anatolian hubs have no direct link between them in this model, so a failure on one side cannot be compensated from the other. A marine relay or cross-strait backup link would fix this.

---

## 9. How to Run the Code

```bash
# Install dependencies
pip install -r requirements.txt

# Run the full analysis
python src/solution.py
```

All output files are written to the `results/` directory automatically. To run the step-by-step walkthrough, open `notebooks/analysis.ipynb` in Jupyter.

---

## 10. References

See [references/references.md](references/references.md) for the full list.

Key sources:
- IBB AKOM: https://akom.ibb.istanbul
- Istanbul AFAD: https://istanbul.afad.gov.tr
- AFAD Earthquake Hazard Map (TDTH 2018): https://tdth.afad.gov.tr
- Kandilli Observatory (KOERI): http://www.koeri.boun.edu.tr
- IBB District Loss Estimate Booklets: https://depremzemin.ibb.istanbul/en/possible-earthquake-loss-estimates-district-booklets
- TurkStat 2023 ABPRS (population data): https://www.tuik.gov.tr
- npj Natural Hazards 2025 Istanbul Study: https://www.nature.com/articles/s44304-025-00065-8
