# Government Subsidies, Technological Innovation and Manufacturing Expansion in China's Solar PV Industry

**Preliminary Empirical Research**

Introduction to Chinese Economy | Master of Finance  
Peking University HSBC Business School (PHBS)  
Sajag Silwal

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white) ![Jupyter](https://img.shields.io/badge/Jupyter-Notebook-F37626?logo=jupyter&logoColor=white) ![Research](https://img.shields.io/badge/Research-Chinese%20Economy-555555)

## 1. Research Overview

China's solar photovoltaic (PV) industry has expanded rapidly since the early 2000s, supported by industrial policies, technological improvements, domestic demand and integration into global markets.

This research examines how government subsidies and industrial policies relate to technological innovation and manufacturing expansion, using historical industry statistics and financial disclosures from listed solar manufacturers.

| Research Information | Details |
| :--- | :--- |
| Research area | Chinese Economy |
| Country | China |
| Industry | Solar photovoltaics (PV) |
| Industry study period | 2000–2025, where data are available |
| Corporate analysis period | 2016–2025, unbalanced annual panel |
| Methodology | Descriptive analysis and two-way fixed-effects regression |
| Research environment | Python and Jupyter Notebook |

### Research Question

> How have government subsidies and industrial policies shaped technological innovation and manufacturing expansion in China's solar PV industry?

## 2. Data Sources

The project prioritizes official statistical publications, publicly accessible datasets and consolidated company filings.

### 2.1 International Energy Agency — IEA PVPS

[National Survey Reports](https://iea-pvps.org/national-survey-reports/) · [Trends Reports](https://iea-pvps.org/trends_reports/) · [China National Survey 2025](https://iea-pvps.org/national_survey/nsr-china-2025/)

| Dataset | Coverage | Unit |
| :--- | :--- | :--- |
| China solar module production | 2001–2025 | GW |
| Annual national manufacturing capacity | 2014–2025 | GW/year |
| Typical module selling price | 2010–2025 | Nominal RMB/W |
| China's share of global module production | Selected comparable years | % |

A single preferred observation is selected for each indicator and year. Alternative readings and source definitions are retained in the provenance register.

### 2.2 International Renewable Energy Agency — IRENA

[IRENASTAT electricity statistics](https://pxweb.irena.org/pxweb/en/IRENASTAT/IRENASTAT__Power%20Capacity%20and%20Generation/Country_ELECSTAT_2026_H2_PX.px/) · [Renewable Energy Statistics 2026](https://www.irena.org/Publications/2026/Jul/Renewable-Energy-Statistics-2026)

| Dataset | Coverage | Unit |
| :--- | :--- | :--- |
| China's installed solar PV capacity | 2000–2025 | GW |
| Global installed solar PV capacity | 2000–2025 | GW |
| Annual net capacity additions | 2001–2025 | GW |

Annual net additions are calculated from consecutive year-end installed capacity observations using the September 2026 IRENASTAT release. The world series sums available country/area entries; missing entries are excluded, so the result may be incomplete and is not an official global total. Changes can also reflect changes in reporting coverage.

### 2.3 Corporate Financial and Operating Disclosures

[CNINFO](https://www.cninfo.com.cn/)

| Dataset | Measurement |
| :--- | :--- |
| Recognized government grants | RMB |
| Total R&D investment | RMB |
| Operating revenue | RMB |
| Total assets and liabilities | RMB |
| Comparable year-end module capacity | GW/year |

Consolidated annual reports provide the financial and operating variables. Accounting definitions, reporting scope and restatements are reviewed before observations are included in the analytical sample.

### 2.4 Supplementary Data Sources

| Institution or publication | Purpose | Source |
| :--- | :--- | :--- |
| NDRC, Ministry of Finance and NEA | 2018 photovoltaic support adjustment | [Official notice](https://hunb.nea.gov.cn/dtyw/gjnyjdt/202310/t20231022_188140.html) |
| Ministry of Finance and State Taxation Administration | 2024 export tax rebate adjustment | [Official announcement](https://szs.mof.gov.cn/zhengcefabu/202411/t20241115_3947628.htm) |
| CPIA and CCID | Commercial technology adoption and cell efficiency | [Industry Development Roadmap 2024–2025](https://pdf.dfcfw.com/pdf/H3_AP202503131644327919_1.pdf) |

The complete source list and measurement definitions are available in [SOURCES.md](docs/SOURCES.md).

## 3. Empirical Methodology

The historical analysis examines manufacturing output, installed PV capacity, industrial policy milestones, technology adoption and international market shares.

The corporate analysis uses two proposed panel specifications with firm and year fixed effects, lagged firm size and leverage, and firm-clustered standard errors.

| Model | Explanatory variable | Outcome |
| :--- | :--- | :--- |
| Model 1 — Subsidies and R&D | Prior-year grants / revenue (%) | Current R&D investment / revenue (%) |
| Model 2 — Subsidies and manufacturing expansion | Prior-year grants / revenue (%) | Growth in comparable year-end module capacity (%) |

Grant intensity measures government grants recognized in income. R&D intensity measures technological investment. Both ratios use operating revenue as the denominator. Growth rates and lags require consecutive, comparable annual observations.

Model 1 is estimated on the reviewed panel. Model 2 requires sufficient comparable capacity observations before estimation. The analysis evaluates economic associations and does not establish causal policy effects. Further details are available in [METHODOLOGY.md](docs/METHODOLOGY.md).

## 4. Research Workflow

| Stage | File | Responsibility |
| :--- | :--- | :--- |
| 01 | `src/acquisition.py` | Source retrieval, extraction and verification |
| 02 | `src/cleaning.py` | Data cleaning, annual alignment and variable construction |
| 03 | `src/analysis.py` | Descriptive statistics, regressions and sensitivity analysis |
| 04 | `src/visualization.py` | Historical and corporate figures |
| 05 | `src/preliminary_analysis.ipynb` | Reproducible preliminary analysis |

## 5. Repository Structure

```text
china-solar-industrial-policy/
├── src/
│   ├── acquisition.py
│   ├── cleaning.py
│   ├── analysis.py
│   ├── visualization.py
│   ├── preliminary_analysis.ipynb
│   └── tests/
├── data/
│   ├── raw/                 # Local research inputs; Git-ignored
│   ├── processed/
│   └── metadata/
├── outputs/
│   ├── tables/
│   └── diagnostics/
├── docs/
│   ├── SOURCES.md
│   ├── METHODOLOGY.md
│   └── FINDINGS.md
├── requirements.txt
├── .gitignore
├── TODO.md
└── README.md
```

The LaTeX project and PDFs are kept in the sibling `Research Paper/` folder outside this repository. Figures are generated in `outputs/figures/`.

## 6. Installation and Execution

### Prerequisites

- Python 3.11 or later
- Jupyter-compatible Python kernel
- Local research input files in `data/raw/`

### Create a Virtual Environment

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate using `.venv\Scripts\Activate.ps1`.

### Execution Order

```bash
python src/analysis.py
python src/analysis.py --execute-notebook
python -m unittest discover -s src/tests -v
```

Alternatively, open `src/preliminary_analysis.ipynb` in Jupyter and run all cells. If external kernel startup is unavailable, use `python src/analysis.py --execute-fresh-process`.

The analytical workflow runs offline using locally retained source evidence. Raw data is intentionally excluded from Git and must be supplied separately to reproduce the analysis.

## 7. Data Quality and Reproducibility

- Preserve original source evidence and references.
- Maintain consistent accounting definitions, units and reporting periods.
- Select one comparable baseline per historical series.
- Retain missing observations and alternative source readings.
- Construct lags and growth rates using consecutive annual observations.
- Screen model samples before estimation.

Source provenance is documented in `data/raw/source_manifest.csv` and `data/metadata/`.

## 8. Author

**Sajag Silwal**  
Master of Finance  
Peking University HSBC Business School (PHBS)

[GitHub Profile](https://github.com/sajagsilwal123)

*Introduction to Chinese Economy — Preliminary Research Project*
