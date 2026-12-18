# Sources and verification

The authoritative source register is `data/metadata/sources.csv` (130 sources). It records publication information, URLs, data coverage, retrieval dates, cached-text checksums and access limitations. Checksums identify retained extracted text where present; they do not imply that original PDF bytes were cached.

The cell-level register, `data/metadata/cell_provenance.csv`, preserves the 447 corporate observations, 251 historical readings, source locators, original labels and units, accounting reconciliations, alternative readings, rejected cells, verification status and limitations. It also retains the legacy review registers and source-cache index in tagged records. Raw source documents and text caches remain local under `data/raw/`.

## Principal sources

- IRENA, [Renewable Energy Statistics 2026](https://www.irena.org/Publications/2026/Jul/Renewable-Energy-Statistics-2026) and the [IRENASTAT country table](https://pxweb.irena.org/pxweb/en/IRENASTAT/IRENASTAT__Power%20Capacity%20and%20Generation/Country_ELECSTAT_2026_H2_PX.px/): China solar PV installed capacity is queried for every year from 2000–2025. The preferred global PV series covers 2006–2025, using IRENA 2016 through 2015 and the 2026 revision from 2016. The regional table labels its complete 2000–2025 total “Solar energy” (PV and solar thermal); it is not relabeled as PV, and country values with missing cells are not summed as if missing meant zero.
- IEA PVPS, [China National Survey 2025](https://iea-pvps.org/wp-content/uploads/2026/11/IEA-PVPS-NSR-China-2025.pdf), [Trends in Photovoltaic Applications 2026](https://iea-pvps.org/wp-content/uploads/2026/09/Trends-In-PV-Applications-2026.pdf), [China National Survey 2024](https://iea-pvps.org/wp-content/uploads/2025/10/IEA-PVPS-Task-1-NSR-China-2024.pdf), earlier national surveys and Trends reports: historical module production, capacity and matched world production. Trends 2026 corroborates 2025 China module output at about 575 GW; its historical production table groups IEA PVPS and other countries rather than providing China-specific annual output.
- IEA PVPS, [China National Survey 2022](https://iea-pvps.org/national_survey/national-survey-report-of-pv-power-applications-in-china-2022/), [China National Survey 2023](https://iea-pvps.org/wp-content/uploads/2025/01/IEA-PVPS-Task-1-NSR-China-2023.pdf), the 2024 and 2025 national surveys, and the 2021 survey: preferred typical standard crystalline-silicon module prices for 2010–2025, in nominal RMB/W. The reported tax basis is not stated consistently.
- CPIA and MIIT: manufacturing, commercial technology observations and annual export context. Source-specific definitions and coverage remain in the registers.
- Listed-issuer annual reports and the Jinko IPO audit: consolidated financial statements, total R&D investment, grant components and achieved manufacturing capacity.
- Official laws, notices and policy releases: policy dates, descriptions and source identifiers in `data/processed/policy_events.csv`.

Eight qualified annual module-export observations are retained in `data/processed/solar_exports.csv`. The two incomplete monthly export downloads are documented in `cell_provenance.csv` with their checksums and truncation limitations. They are excluded from national aggregation, and the sparse annual series does not support a separate export-policy figure.

## Preferred historical series

- Figure 1 plots one preferred China module-output observation per year. A 2018 table/prose conflict is marked and resolved in favor of the more detailed Table 23 value (85.7 GW); the alternative 83.4 GW prose value remains recorded. The 2024 CPIA survey value (627.5 GW) is selected over MIIT's 588 GW, and the full 2025 survey value (574.5 GW) over an earlier 620 GW country update. Those scope/vintage differences remain unresolved and are marked in the chart; values are not averaged.
- Figure 4 uses IRENA PV only. China uses one IRENASTAT 2000–2025 series. Global PV uses IRENA 2016 values through 2015 and IRENA 2026 values from 2016 through 2025. Annual net additions are differences in consecutive installed-capacity observations, not gross installations. There is no global PV-specific IRENA value in this extract for 2000–2005.
- Figure 5 plots one preferred price observation per year: the 2021 survey's historical table for 2010–2021, followed by the 2022, 2023, 2024 and 2025 survey tables. All report a typical price for a standard crystalline-silicon module. The series remains nominal; tax treatment is unspecified, and no inflation adjustment or cross-currency conversion is applied.

## Accounting and page review

Grant-component calculations and tax/fee exclusions are preserved as `grant_component_reconciliation` and `grant_tax_exclusion` records in the cell-provenance register. Original Chinese labels, issuer/year, source IDs, locators and review decisions remain available. The source-text cache supports repeated value checks when local; 21 Model 1 input references also have independent original-page reviews. Text-based review is not a financial audit.

## Academic literature

- Banares-Sanchez et al. (2026), [“Ray of Hope? China and the Rise of Solar Energy”](https://www.nber.org/papers/w34893), NBER Working Paper 34893. Bibliographic metadata verified; full text was inaccessible. Its existence limits claims that a longer solar history is novel.
- Jonas Nahm (2023), [“Trailing the Market or Governing It? Two Decades of Industrial Policy for China’s Solar Sector”](https://ucigcc.org/wp-content/uploads/2023/01/2023_wp1_nahm-v2-FINAL.pdf), IGCC Working Paper 1. Publisher page and PDF abstract/introduction reviewed.
- Jonas Nahm and Edward S. Steinfeld (2014), [“Scale-up Nation: China’s Specialization in Innovative Manufacturing”](https://www.sciencedirect.com/science/article/pii/S0305750X13002040), *World Development* 54:288–300. Publisher metadata and abstract reviewed.
- Chen, Zhao, Suarez Serrato and Xu (2021), [“Notching R&D Investment with Corporate Income Tax Cuts in China”](https://www.aeaweb.org/articles?id=10.1257/aer.20191758), *American Economic Review* 111(7):2065–2100. Publisher abstract and bibliographic record reviewed.
- Hu et al. (2020), [“The Impact of Policy Intensity on Overcapacity in Low Carbon Energy Industry: Evidence From Photovoltaic Firms”](https://discovery.ucl.ac.uk/id/eprint/10177980/), *Frontiers in Energy Research* 8:577515. Repository abstract and metadata reviewed.
- OECD, [“Subsidies and the solar panel industry”](https://www.oecd.org/en/publications/subsidies-and-the-solar-panel-industry_68481900-en/full-report.html). Official report inspected; the project’s recognized-grant ratio measures one support channel, not total industrial-policy support.

Model inference follows the [Statsmodels clustered covariance documentation](https://www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.OLSResults.get_robustcov_results.html). Ten clusters remain a weak basis for conventional asymptotic inference.
