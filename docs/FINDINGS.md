# Preliminary findings

Evidence cutoff: 14 December 2026; annual outcomes through 2025.

## Historical manufacturing and deployment

The principal manufacturing figure includes a timeline from 2000, but no China module-output observation is reported for 2000. Output was **over 33 GW in 2014** and **over 499 GW in 2023**; Figure 1 shows these as lower bounds, not exact values. The preferred 2018 value is 85.7 GW from survey Table 23; conflicting survey prose says 83.4 GW. The 2024 and 2025 preferred national-survey values are 627.5 GW and 574.5 GW. MIIT's 2024 estimate of 588 GW and an earlier 2025 country update of 620 GW remain unresolved scope/vintage alternatives and are marked in Figure 1.

The selected national-survey readings imply an 8.45% decline in Chinese module output from 2024 to 2025. This describes industrial adjustment and does not identify an effect of export rebates or manufacturing standards. The 2025 value of 574.5 GW is consistent with IEA PVPS Trends 2026's rounded figure of about 575 GW.

Figure 4 uses IRENA PV capacity only. China's installed capacity reached **1,200.359 GW** in 2025, up **314.239 GW** on the prior year; the global series reached **2,383.162 GW**, up **510.349 GW**. These are year-to-year net changes in installed stock, not gross installations. The China series covers 2000–2025; global PV coverage begins in 2006, the earliest year with a retained IRENA global PV observation. IRENA's complete world “Solar energy” series combines PV and solar thermal, so it is not substituted for global PV.

Matched China/world module production gives a 2024 share of 86.36% (627/726 GW) from the same IEA PVPS factsheet. Its rounded 627 GW numerator is distinct from the 627.5 GW national-survey value used in Figure 1. The fixed four-issuer subsidy/R&D cohort covers each year from 2016 through 2025. It shows issuer totals, not Chinese-industry totals. Verified commercial technology shares and efficiencies remain distinct from R&D inputs.

## Model 1 — estimated result

The reviewed sample contains 60 observations from ten firms, with design rank 22 and residual degrees of freedom 38. All 360 required Model 1 cell references pass the retained-text and reconciliation checks in this local copy; 21 also have independent original-page reviews.

A one-percentage-point increase in prior-year recognized grants/revenue is associated with **−0.521 percentage points** of current R&D/revenue, conditional on firm and year effects, lagged size and leverage (95% CI −0.842 to −0.200; p=0.0051). This negative preliminary association does not support a positive H1 association in this sample and is not a causal estimate.

Scaling prior grants by assets gives (eta=-0.908), 95% CI −1.949 to 0.134, p=0.0802. Leave-one-firm-out coefficients range from −0.616 to −0.362 and stay negative. Excluding Aiko gives (eta=-0.362), 95% CI −0.890 to 0.166, p=0.1528, with 58 cases and nine firms. The sign persists, but conventional 5% significance does not. Ten firm clusters make inference fragile.

## Model 2 — proposed

The capacity-growth sample has 13 observations across two firms, design rank 13 and zero residual degrees of freedom. No coefficients are estimated. H2 remains a theoretical expectation, not an empirical conclusion.

## Limitations

The listed-firm sample is small, unbalanced and selected. Recognized accounting grants omit other industrial-policy support. Reported R&D is an input, not innovation productivity. Grant targeting, reverse causality, demand changes, consolidation, accounting restatements and revenue denominators limit interpretation. Corporate data are globally consolidated while national production follows source-specific geographic attribution. Historical sources differ in vintage and definition; gaps and AC/DC conventions are retained rather than smoothed.

The eight annual export observations are qualified and sparse. The larger monthly customs downloads were truncated and incomplete; they are excluded, and no separate export-policy figure is produced.

## Traceability

The 130-source register, 447 corporate evidence cells, 251 historical readings, accounting reconciliations, rejected values and review history remain represented in the source and cell-provenance registers. The persistent results are `data/processed/firm_year.csv`, `industry_year.csv`, `policy_events.csv`, optional `solar_exports.csv`, two analytical tables, and five figures. Model samples, source audits and influence checks are reconstructed in the notebook rather than exported as extra files.
