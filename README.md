<h1 align="center">Government Subsidies, Technological Innovation and Manufacturing Expansion in China's Solar PV Industry</h1>

<p align="center"><strong>Preliminary Empirical Research in Chinese Economy</strong></p>

<p align="center">Peking University HSBC Business School (PHBS)</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11 or later">
  <img src="https://img.shields.io/badge/Jupyter-Notebook-F37626?logo=jupyter&logoColor=white" alt="Jupyter Notebook">
  <img src="https://img.shields.io/badge/Research-Chinese%20Economy-0055A4" alt="Research: Chinese Economy">
  <img src="https://img.shields.io/badge/Data-2000%E2%80%932025-238636" alt="Industry data: 2000 to 2025">
</p>

---

## Overview

An empirical research project examining how government subsidies and industrial policies relate to technological innovation and manufacturing expansion in China's solar photovoltaic (PV) industry, using historical industry statistics, listed-company disclosures and a reproducible Python notebook workflow.

| Research Information | Details |
| :--- | :--- |
| **Research area** | Chinese Economy |
| **Country** | China |
| **Industry** | Solar photovoltaics (PV) |
| **Industry study period** | 2000–2025, where data are available |
| **Corporate analysis period** | 2016–2025, unbalanced annual panel |
| **Data frequency** | Annual |
| **Methodology** | Descriptive analysis and two-way fixed-effects regression |
| **Research environment** | Python and Jupyter Notebook |

### Research Question

> How have government subsidies and industrial policies shaped technological innovation and manufacturing expansion in China's solar PV industry?

## Data Sources

See [Data sources and verification](docs/SOURCES.md) for source links, coverage, measurement definitions and limitations.

## Empirical Methodology

The historical analysis examines manufacturing output, installed PV capacity, industrial policy milestones, technology adoption and international market shares.

The corporate analysis uses two proposed panel specifications with firm and year fixed effects, lagged firm size and leverage, and firm-clustered standard errors.

| Model | Explanatory variable | Outcome |
| :--- | :--- | :--- |
| Model 1 — Subsidies and R&D | Prior-year grants / revenue (%) | Current R&D investment / revenue (%) |
| Model 2 — Subsidies and manufacturing expansion | Prior-year grants / revenue (%) | Growth in comparable year-end module capacity (%) |

Grant intensity measures government grants recognized in income. R&D intensity measures technological investment. Both ratios use operating revenue as the denominator. Growth rates and lags require consecutive, comparable annual observations.

Model 1 is estimated on the reviewed panel. Model 2 requires sufficient comparable capacity observations before estimation. The analysis evaluates economic associations and does not establish causal policy effects. Further details are available in [METHODOLOGY.md](docs/METHODOLOGY.md).

## Research Workflow

| Stage | File | Responsibility |
| :--- | :--- | :--- |
| 01 | `src/acquisition.py` | Source retrieval, extraction and verification |
| 02 | `src/cleaning.py` | Data cleaning, annual alignment and variable construction |
| 03 | `src/analysis.py` | Descriptive statistics, regressions and sensitivity analysis |
| 04 | `src/visualization.py` | Historical and corporate figures |
| 05 | `src/preliminary_analysis.ipynb` | Reproducible preliminary analysis |

## Installation and Execution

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

## Data Quality and Reproducibility

- Preserve original source evidence and references.
- Maintain consistent accounting definitions, units and reporting periods.
- Select one comparable baseline per historical series.
- Retain missing observations and alternative source readings.
- Construct lags and growth rates using consecutive annual observations.
- Screen model samples before estimation.

Source provenance is documented in `data/raw/source_manifest.csv` and `data/metadata/`.

## Author

**Sajag Silwal**  
Master of Finance  
Peking University HSBC Business School (PHBS)

[GitHub Profile](https://github.com/sajagsilwal123)

*Introduction to Chinese Economy — Preliminary Research Project*
