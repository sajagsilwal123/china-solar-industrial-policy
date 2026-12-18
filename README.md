# China solar industrial policy: preliminary research

**Research question:** How have government subsidies and industrial policies shaped technological innovation and manufacturing expansion in China's solar PV industry?

This is a preliminary proposal project, not a production software platform. Annual outcomes run through 2025; the source cutoff is 14 December 2026. The notebook is the primary interface for the research.

## Run

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --no-user -r requirements.txt
python -m unittest discover -s src/tests -v
python src/analysis.py
python src/analysis.py --execute-notebook
```

The first analysis command rebuilds the four principal processed datasets, two analytical tables, and the affected figures (01, 04 and 05). The second executes the notebook in a fresh Jupyter kernel and saves its outputs. Standard execution makes no network requests. Optional source retrieval is available through `src/acquisition.py`; new source readings require review before use.

Raw source files and extraction workbooks belong in `data/raw/` and are ignored by Git. The cell-level evidence register preserves extracted values, units, source identifiers, locators, reconciliation and review status so the preliminary analysis can also be rebuilt from retained evidence when local raw files are unavailable. The cached source text is local-only; source text checks are repeated when that cache is present.

## Structure

- `src/acquisition.py`: optional retrieval, source-text checksum checks and table extraction.
- `src/cleaning.py`: unit conversion, accounting review, source-comparable annual series, calendar lags and sample construction.
- `src/analysis.py`: complete-case samples, feasibility diagnostics, Model 1, sensitivity checks and table generation.
- `src/visualization.py`: five research figures.
- `src/preliminary_analysis.ipynb`: eight-section research narrative and reproducible results.
- `src/tests/test_research.py`: consolidated integrity and econometric checks.
- `data/processed/`: firm-year, industry-year, policy-event and qualified annual-export datasets.
- `data/metadata/`: source register, cell-level provenance and data dictionary.
- `docs/SOURCES.md`, `docs/METHODOLOGY.md`, `docs/FINDINGS.md`: evidence, empirical strategy and preliminary results.
- `TODO.md`: unresolved source limitations that affect interpretation.
- `outputs/figures/` and `outputs/tables/`: only the five principal figures and two valid tables.

Model 1 estimates the association between prior-year recognized grant intensity and current R&D intensity using firm and year effects. Model 2 retains the approved capacity-growth specification but remains proposed because its available sample is too small. Neither specification identifies a causal policy effect.

This supplied folder has no Git metadata. The ignore rules are in place, but the tracked index and commit history cannot be checked from this copy.
