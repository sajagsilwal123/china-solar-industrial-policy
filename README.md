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

See [Data sources and verification](docs/SOURCES.md) for source links, coverage, measurement definitions and limitations.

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
