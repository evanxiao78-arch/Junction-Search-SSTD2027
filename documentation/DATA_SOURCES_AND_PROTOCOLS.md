# Data Sources, Preprocessing, and Experimental Protocols

## 1. Public Municipal GIS Sources

The graphs come from the municipal stormwater layers listed below. Download the original layers from each municipality under its open-data terms. The archives contain the derived records used for verification.

| Register | Role in Paper | Cells | 2 km Blocks | Maps | Multi-Outlet Share* | Public Source URL |
|---|---|---:|---:|---:|---:|---|
| Chesterfield County, VA | Main panel | 697 | 197 | 5,576 | 561 / 37,342 (1.50%) | https://www.arcgis.com/home/item.html?id=37826120f89d482ca99d315ff3834193 |
| El Paso County, CO | Main panel | 75 | 44 | 600 | 4 / 741 (0.54%) | https://www.arcgis.com/home/item.html?id=8ca2b440ff2544f286fc682d8ef688dc |
| Baytown, TX | Main panel | 121 | 43 | 968 | 219 / 2,503 (8.75%) | https://mapdata.baytown.org/arcgis/rest/services/CITYWORKS/Stormwater/MapServer |
| Bakersfield, CA | Prospective (`X-H`) and follow-ups | 180 | 73 | 5,760 | 8 / 2,066 (0.39%) | https://gis.bakersfieldcity.us/webmaps/rest/services/General/StormWater/MapServer |
| Virginia Beach, VA | Earlier held-out test (`Live-C6`) and filter | 471 | 114 | 3,768 | 452 / 15,251 (2.96%) | https://geo.vbgov.com/mapservices/rest/services/Public_Works/Stormwater/MapServer |
| Beaverton, OR | Earlier test (`I3-T`, `I3-I2`) and filter | 138 | 28 | 1,104 | 500 / 4,380 (11.42%) | Municipal GIS (`Evidence.zip/new/README.md`) |
| Kamloops, BC | Earlier test (`G-I3`) and filter | 86 | 40 | 688 | 15 / 1,212 (1.24%) | https://maps.kamloops.ca/arcgis/rest/services/OpenData/OpenDataDrainage/MapServer |
| Austin, TX | Predictor training, entropy, delayed entry | 587 | 209 | 1,761 / 587 | 372 / 13,130 (2.83%) | https://data.austintexas.gov/City-Infrastructure/Drainage-Pipe/d5s6-axa4/about_data |

*Multi-outlet share equals inlets reaching two or more outlets divided by inlets reaching at least one outlet in the unmasked in-cell reference graph `G*` (`Evidence.zip/filter18/structure.csv`). The Austin snapshot date is August 4, 2026. Predictor `C` (120 boosted trees) was trained on 3,976 maps from Seattle, Portland, Bellevue, Santa Cruz, San José, Hamilton, and Christchurch. San José (265 cells, 530 uniform pairs per batch) provides the exploratory request-list sensitivity summaries in `trackB25/new_reversal.csv` and `rep_reversal.csv`.

### Bakersfield study design

Before obtaining Bakersfield geometry, we fixed the data source order, eligibility criteria, weights, code and tests locally. The planned comparison used X minus H with six shared checks, own lists and fixed weights A. We tested the uniform-minus-connected contrast first and the gain under uniform omissions second. The remaining Bakersfield analyses were exploratory.

The dated plan and checksums are in `Evidence.zip/prospective/PROTOCOL.md` and `prospective/protocol_lock.json`. The plan was recorded locally without external preregistration. The earlier Beaverton, Kamloops and Virginia Beach studies have their own protocols in `new/`, `guard/` and `external/`.

## 2. Graph Construction and Eligibility Rules

Unique endpoints are snapped within 1 m, and self-loops, duplicates, and reciprocal conflicts are dropped. Layers are oriented by degree-one inlet and outlet votes, requiring at least 50 votes and 90% directional agreement. Tiles of 1 km² with more than 300 vertices are subdivided, and crossing arcs are discarded. Eligible cells have 20 to 300 vertices, at least one outlet, at least one internal arc, and at least 12 unrecorded candidate pairs `{u, v}` within Euclidean distance `R = 500 ft` (`152.4 m`, Eq. 1). Each unit-cost inspection returns `u -> v`, `v -> u`, or absent.

## 3. Omission Masks and Request-List Semantics

The default omission rate is 30%. The Baytown sweep in Fig. 6c varies omission rate across 10%, 20%, 30%, and 50%, and budget across 6, 12, 18, and 24.

- **Uniform (`random`):** Sample hidden pipes uniformly without replacement.
- **Connected (`connected`):** Grow a connected front along incident pipes, restarting when the frontier empties.
- **Band (`band`):** Hide consecutive pipes sorted by midpoint projection along a chosen axis.
- **Mixed (`mix`):** Rotate cell coordinates randomly, divide at both medians into quadrants, and assign uniform, connected, band, and local-cluster omissions to the four quadrants.

Each inlet queries up to three nearest in-cell outlets. **Own** lists keep all pending requests on that map (1,295,278 Main and 377,285 Bakersfield pending, with 119,625 and 37,206 individually attainable within 12 checks). **Rescore** evaluates the original inspection trace on the matched intersection of pending requests across all four masks of the same cell and draw (1,194,768 and 350,792 pending, leaving 19,589 and 12,182 attainable). **Replan** reruns the full planner from check 1 on that matched intersection.

## 4. Predictors and Spatial Block Bootstrap

Default weights **A** come from an elevation-free Austin fold-0 directed GNN (two layers, width 64, endpoint-swap equivariant, 15 masks per cell, all positives and 1/16 negatives, 18 AdamW epochs, cosine LR `0.0025 -> 0.0002`, presence loss plus `0.5 *` direction loss). Fold-1 calibration maps presence logits via `0.628108 z + 0.118737` and multiplies direction logits by `1.188438`. Predictor **C** uses 120 boosted trees trained on geometry, visible topology, and Austin scores over 3,976 maps from seven disjoint registers.

Pointwise 95% percentile intervals use 10,000 paired bootstrap resamples of 2 km spatial blocks with replacement within each register. Observed register weights stay fixed, and all cells, draws, masks, and paired policies in a sampled block move together. Random streams recorded in code are `SeedSequence(151235)` (matched comparisons), `default_rng(20261216)` (own-list layered comparisons), `default_rng(20261217)` (`verify_ablations.py` and `verify_regions.py`), and `SeedSequence(161223)` (additional registers).

## 5. Exploratory Score-Update Rules (Table 7, Sec. 5.6)

The main policy **I3F** uses fixed directional weights. Table 7 also reports exploratory updates applied fresh to unmodified base weights at each check `t`. For past check `i`, let `e_i = y_i - p_i` (hit indicator minus original presence probability), `J_qi` indicate a shared endpoint between candidate `q` and check `i`, and `d_qi` denote midpoint distance in feet. With `p = clip(x + y, 1e-4, 1 - 1e-4)` and direction split `b = x / p`, the logit update sets `s = logistic(clip(logit(p) + a, -10, 10))` and returns `(s * b, s * (1 - b))`.

- **Outdegree discount (`ArbOut`):** Multiply outgoing weights leaving vertices with known outflow by `(N2 + 0.5) / (N1 + 25)`, where `Nj` counts vertices with verified outdegree `>= j`.
- **Incident update (`IncHit`):** Apply logit shift `a = 0.35 * sum_i(J_qi * e_i)`.
- **Both (`Joint`):** Apply Incident shift followed by Outdegree discount (depth cap 3).
- **Geometry update (`GeoAdapt`):** Apply local shift `logistic(4 * (kappa - 0.15)) * sum_i(e_i * (0.55 * J_qi + 0.25 * exp(-d_qi^2 / (2 * 140^2))))`, then Outdegree discount, setting depth cap 4 when `kappa > 0.35` and 3 otherwise.
- **Full update (`FullUnified`):** Apply global shift `1.5 * sum_i(e_i) / (t + 6)`, then the local shift above, then Outdegree discount, setting depth cap 4 when `kappa > 0.35` and 3 otherwise.

## Two additional archive checks

**Span by depth, Sec. 5.4.** Use own lists, fixed weights A and one common first check within a budget of twelve. For each map, let each policy name denote its number of distinct verified requests. The interaction without filtering is `I3 − I2 − A3 + A2`. With filtering it is `I3F − I2F − A3F + A2F`. Subtract the two interactions within each map before resampling. This contrast measures how filtering changes complementarity. The direct filtering effect on joint search is the separate contrast `I3F − I3`.

Check 14 uses `numpy.random.default_rng(20261217)` separately for each panel and 10,000 paired draws of 2 km blocks within each register. The main panel contains 284 blocks and Bakersfield contains 73. Each draw preserves register weights. The pointwise 95% percentile intervals use rates per 100 maps. The stronger single extension is selected once per panel and held fixed over resamples. Intervals for that comparison do not adjust for selection.

**Austin delayed entry, Sec. 5.7.** The archive contains 53,433 initially pending requests in 587 cells. Of the 396 that initially need two hits, six require separated gaps. The remaining-hit breakdown has a different denominator. For each of the four score and prefix settings, take the proof IDs exclusive to I3F or to T within each cell, assigning +1 or −1 respectively. Group those IDs by the minimum additional hits needed immediately after that setting's common prefix. The script reports 1, 2 and 3+ separately and pools 1–2 for the text. Shared proofs cancel.

Check 15 follows `austin16/recount16.py` with `random.Random(20261214)` and 10,000 draws of 209 spatial blocks with replacement. Each draw divides the paired net proof count by its resampled cell count and multiplies by 100. The pointwise 95% intervals describe the total I3F minus T rate in each setting. Changing the prefix changes both the remaining requests and the available budget. The split describes which requests contributed to each observed margin.
