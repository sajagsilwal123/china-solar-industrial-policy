# Preliminary findings and proposal evidence

Source review updated 18 December 2026; annual outcomes through 2025. Corporate data cutoff remains 12 December 2026.

## Historical evidence

China's reported module output fell from 627.5 GW in 2024 to 574.5 GW in 2025 (-8.45%), using the compatible national-survey series. The national survey also reports manufacturing capability declining from 1,156.5 to 1,089.4 GW/year. These are industry annual capacity figures, not corporate year-end capacity. The comparable 2024–25 contraction describes industrial adjustment, not an identified rebate or standards effect. The policy figure uses one preferred published module-output observation per year from 2001–2025; 2000 remains missing. New national-survey readings replace the older 2014 and 2023 lower bounds without deleting them from provenance. Early report revisions are not treated as exact growth across publication boundaries.

IRENASTAT's September 2026 release covers 2000–2025 for China and the world (aggregated from country/area data in the same download). China's year-end photovoltaic capacity reached 1,200.4 GW in 2025, out of 2,388.4 GW globally. Net annual additions were 314.2 GW in China and 512.7 GW worldwide. The world numbers sum reported country/area entries; missing entries make the sum potentially incomplete, and changes may also reflect reporting coverage. These differences are net changes in the reported stocks, not gross installations.

The PVPS surveys report the typical standard crystalline-silicon module price falling from RMB 11.11/W in 2010 to RMB 0.69/W in 2025, with a temporary increase in 2021. The 2022 and 2023 survey readings (RMB 1.90 and 1.00/W) fill the prior gap. The common table heading supports a nominal typical-price series, but tax basis, quote timing and changes in module technology are not controlled. These are not volume-weighted transaction averages or causal cost estimates.

The matched 2024 global share is 86.36% (627/726 GW), from the same PVPS source. Its 627 GW numerator differs from the later national survey's 627.5 GW; these vintages are retained and never combined to form a share. Earlier matched shares are plotted at actual years, not equally spaced categories. Updated Trends pairs retain 2019–2022 coverage; earlier matched annual report pairs add 2011–2013 and 2015. No defensible same-source 2025 pair was verified. The separate matched 2024 estimate uses the rounded numerator only for the share.

The fiscal-support/R&D figure holds four issuers fixed over 2016–2025: Eging PV; GCL System Integration; LONGi Green Energy; Risen Energy. It shows nominal recognized grants and R&D inputs, alongside median intensities. These are issuer totals, not Chinese industry totals, and consolidation changes remain a qualification. Commercial TOPCon share (23.0% in 2023; 71.1% in 2024) and mass-production cell efficiency (25.4% in 2024) remain verified supplementary technology evidence, distinct from R&D expenditure.

## Model 1: actual preliminary estimate

The unchanged reviewed sample contains 60 observations from ten firms, fiscal years 2016–2025, with design rank 22 and 38 residual degrees of freedom. The within R² after removing firm and year effects is 0.271. All 360 required input references pass the retained-text/reconciliation check; only 21 of those references have an independent original-PDF page recheck. This is preliminary source verification, not a financial audit.

A one-percentage-point increase in prior-year grant intensity is associated with a -0.521 percentage point change in current R&D intensity, conditional on firm/year effects, lagged size and leverage (95% CI [-0.842, -0.200], p=0.0051). The coefficient is negative and does not support the positive H1 association in this sample. It is not evidence that subsidies cause R&D to fall.

| specification | term | coefficient | cluster_se | ci95_low | ci95_high | p_value | N | firms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| preferred | sub_pct_lag | -0.521 | 0.142 | -0.842 | -0.200 | 0.005 | 60 | 10 |
| preferred | size_ln_rmb_lag | -0.263 | 0.197 | -0.708 | 0.182 | 0.214 | 60 | 10 |
| preferred | lev_pct_lag | 0.019 | 0.024 | -0.035 | 0.074 | 0.445 | 60 | 10 |
| grants/assets scaling | sub_assets_pct_lag | -0.908 | 0.460 | -1.949 | 0.134 | 0.080 | 60 | 10 |
| grants/assets scaling | size_ln_rmb_lag | -0.281 | 0.187 | -0.705 | 0.143 | 0.168 | 60 | 10 |
| grants/assets scaling | lev_pct_lag | 0.010 | 0.028 | -0.054 | 0.074 | 0.732 | 60 | 10 |

Inference uses firm-clustered CR1 covariance with a finite-sample correction and Student t reference with 9 degrees of freedom (ten clusters minus one). Conventional clustered inference remains fragile with so few clusters.

## Essential robustness

Scaling grants by lagged assets gives beta=-0.908, 95% CI [-1.949, 0.134], p=0.0802, on the same 60 cases. Leave-one-firm-out coefficients range from -0.616 to -0.362; all remain negative. Omitting Aiko gives beta=-0.362, CI [-0.890, 0.166], p=0.1528, N=58 and nine clusters. Thus the sign persists, while 5% significance does not. The original subsidy specification and the influential firm remain in the preferred sample; the sensitivity exercise is not a reason to select a convenient result.

## Model 2 and Section 5 expectations

Model 2 has 13 usable growth observations in 2 firms. The design has rank 13 and 0 residual degrees of freedom. Of 60 otherwise eligible rows, 47 lack comparable capacity pairs. H2 remains untested. No capacity coefficient or substitute outcome is reported.

The anticipated positive financing/technology mechanism in H1 competes with grant targeting toward weaker firms, recognition timing, revenue denominators and misallocation. Historical expansion also reflects global demand, scale and technology. Section 5 should present these expectations and implications separately from the negative preliminary Model 1 association. See METHODOLOGY.md for Sections 3–5.

## Data and inference limitations

The sample is unbalanced and selected from available listed module manufacturers. Recognized accounting grants omit other industrial-policy instruments; reported R&D is an input, sometimes including industrial pilot costs, rather than innovation productivity. Corporate records are globally consolidated; national manufacturing follows encapsulation geography. Accounting restatement breaks remain excluded. Grant targeting, reverse causality, changing consolidation and omitted firm-specific demand prevent causal interpretation. The small-cluster inference and scaling/influence sensitivity prevent a strong general conclusion.

Independent printed-page verification remains incomplete; exact labels, calculations, locators, rejected cells, source text and checksums are retained. Capacity histories are sparse and average/planned/bounded measures remain excluded from year-end growth. Historical manufacturing sources can disagree in scope and vintage; selected levels are recorded in the existing research-scope register, with alternatives preserved. Only the single IRENASTAT release is used for deployment (all grid connections; world sum excludes .. entries). Published early values and manufacturing capacity are descriptive; arbitrary cross-report growth rates are not calculated. The full monthly export release is unavailable; truncated downloads are excluded and are not a prerequisite for this proposal. Historical annual trade observations remain preserved. No new data-collection phase is required for usable preliminary evidence.

## Traceability

Every Model 1 case is identified in data/processed/model1_sample.csv and its six input cells in outputs/diagnostics/model1_source_audit.csv. External numerical findings resolve through data/metadata/finding_sources.csv, the source manifest and original raw locators. Figures and tables are regenerated by src/analysis.py and the importing notebook; full reconciliation and superseded-cell records remain under data/metadata/.
