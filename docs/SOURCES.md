# Sources and verification

The refined workflow uses the local `data/raw/source_manifest.csv`; `data/metadata/sources.csv` retains the earlier 130-source register. It records publication information, URLs, data coverage, retrieval dates, cached-text checksums and access limitations. Checksums identify retained extracted text where present; they do not imply that original PDF bytes were cached.

The cell-level register, `data/metadata/cell_provenance.csv`, preserves the 447 corporate observations, 251 historical readings, source locators, original labels and units, accounting reconciliations, alternative readings, rejected cells, verification status and limitations. It also retains the legacy review registers and source-cache index in tagged records. Raw source documents and text caches remain local under `data/raw/`.

## Principal sources

- IEA PVPS [national survey reports](https://iea-pvps.org/national-survey-reports/) and [Trends reports](https://iea-pvps.org/trends_reports/): China module production (2001–2025), national manufacturing capacity (2014–2025), typical module prices (2010–2025) and matched global production shares. The [China 2025 survey page](https://iea-pvps.org/national_survey/nsr-china-2025/) provides the latest survey used here.
- IRENA, [Renewable Energy Statistics 2026](https://www.irena.org/Publications/2026/Jul/Renewable-Energy-Statistics-2026): supplementary published capacity statistics.
- IRENA, [IRENASTAT country table](https://pxweb.irena.org/pxweb/en/IRENASTAT/IRENASTAT__Power%20Capacity%20and%20Generation/Country_ELECSTAT_2026_H2_PX.px/): the refined workflow uses China PV capacity and sums reported country/area PV observations for 2000–2025. Missing entries are excluded, so the world sum may be incomplete and changes may reflect reporting coverage. It is not an official global total. The earlier official global series and its provenance remain in the retained evidence registers.
- IEA PVPS, [China National Survey 2025](https://iea-pvps.org/wp-content/uploads/2026/11/IEA-PVPS-NSR-China-2025.pdf), [Trends in Photovoltaic Applications 2026](https://iea-pvps.org/wp-content/uploads/2026/09/Trends-In-PV-Applications-2026.pdf), [China National Survey 2024](https://iea-pvps.org/wp-content/uploads/2025/10/IEA-PVPS-Task-1-NSR-China-2024.pdf), earlier national surveys and Trends reports: historical module production, capacity and matched world production. Trends 2026 corroborates 2025 China module output at about 575 GW; its historical production table groups IEA PVPS and other countries rather than providing China-specific annual output.
- IEA PVPS, [China National Survey 2022](https://iea-pvps.org/national_survey/national-survey-report-of-pv-power-applications-in-china-2022/), [China National Survey 2023](https://iea-pvps.org/wp-content/uploads/2025/01/IEA-PVPS-Task-1-NSR-China-2023.pdf), the 2024 and 2025 national surveys, and the 2021 survey: preferred typical standard crystalline-silicon module prices for 2010–2025, in nominal RMB/W. The reported tax basis is not stated consistently.
- CPIA and MIIT: manufacturing, commercial technology observations and annual export context. Source-specific definitions and coverage remain in the registers.
- Listed-issuer annual reports and the Jinko IPO audit: consolidated financial statements, total R&D investment, grant components and achieved manufacturing capacity.
- Official laws, notices and policy releases: policy dates, descriptions and source identifiers in the local `data/raw/manual/policy_events.csv`.

Corporate financial and operating disclosures include recognized grants, R&D investment, revenue, assets, liabilities and comparable year-end module capacity. Consolidated issuer filings are available through [CNINFO](https://www.cninfo.com.cn/); accounting definitions, scope and restatements are reviewed before inclusion.

Supplementary policy and technology sources include the [2018 photovoltaic support notice](https://hunb.nea.gov.cn/dtyw/gjnyjdt/202310/t20231022_188140.html), the [2024 export tax rebate announcement](https://szs.mof.gov.cn/zhengcefabu/202411/t20241115_3947628.htm), and the [industry development roadmap for 2024–2025](https://pdf.dfcfw.com/pdf/H3_AP202503131644327919_1.pdf).

Earlier qualified annual module-export evidence remains in the provenance register. The two incomplete monthly export downloads are documented in `cell_provenance.csv` with their checksums and truncation limitations. They are excluded from national aggregation, and the sparse annual series does not support a separate export-policy figure.

## Preferred historical series

- Figure 1 uses selected China module-output observations and the IRENASTAT country extract; the country sum has the coverage limitation above. Selection IDs are recorded in `data/metadata/research_scope.json`.
- Figure 3 uses matched source-year production shares and typical standard crystalline-silicon module prices for 2010–2025, nominal RMB/W. The reported tax basis is unspecified.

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
