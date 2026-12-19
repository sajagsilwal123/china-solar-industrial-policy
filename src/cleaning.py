"""Reviewed data, calendar lags and source-consistent historical quantities."""
from pathlib import Path
from decimal import Decimal, InvalidOperation
import json
import hashlib
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
VARIABLES=['grant_income_rmb','rd_total_rmb','revenue_rmb','assets_rmb','liabilities_rmb','module_capacity_gw']
DIAGNOSTICS=['rd_expense_rmb','nonrecurring_grants_rmb']
UNIT_FACTORS={'RMB':Decimal(1),'RMB_10k':Decimal(10000),'RMB_million':Decimal(1000000),'RMB_100m':Decimal(100000000),'GW':Decimal(1),'MW':Decimal('.001')}

def normalize_value(value: str, unit: str, variable: str) -> float:
    """Parse explicit numbers only; reject unknown units, infinities and ambiguity."""
    if unit not in UNIT_FACTORS:
        raise ValueError(f"Unknown unit: {unit}")
    if variable.endswith("_rmb") and not unit.startswith("RMB"):
        raise ValueError(f"Currency/unit mismatch: {variable}, {unit}")
    if variable.endswith("_gw") and unit not in {"GW", "MW"}:
        raise ValueError(f"Capacity/unit mismatch: {variable}, {unit}")
    try:
        result = Decimal(str(value).replace(",", "").strip()) * UNIT_FACTORS[unit]
    except InvalidOperation as exc:
        raise ValueError(f"Invalid number: {value}") from exc
    if not result.is_finite() or result < 0:
        raise ValueError(f"Invalid nonnegative observation: {value}")
    return float(result)

def calendar_lag(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Join on year t-1, so missing years never become adjacent-year lags."""
    prior = frame[["firm_id", "fiscal_year", *columns]].copy()
    prior["fiscal_year"] += 1
    prior = prior.rename(columns={c: c + "_lag" for c in columns})
    return frame.merge(prior, on=["firm_id", "fiscal_year"], how="left", validate="one_to_one")

def derive(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    revenue = frame.revenue_rmb.where(frame.revenue_rmb > 0)
    assets = frame.assets_rmb.where(frame.assets_rmb > 0)
    frame["sub_pct"] = 100 * frame.grant_income_rmb / revenue
    frame["rdi_pct"] = 100 * frame.rd_total_rmb / revenue
    frame["sub_assets_pct"] = 100 * frame.grant_income_rmb / assets
    frame["lev_pct"] = 100 * frame.liabilities_rmb / assets
    frame["size_ln_rmb"] = np.log(assets)
    lag_columns = ["sub_assets_pct", "sub_pct", "size_ln_rmb", "lev_pct", "assets_rmb", "revenue_rmb",
                   "module_capacity_gw", "capacity_geography", "capacity_definition",
                   "grant_scope_reviewed", "financial_scope_reviewed", "capacity_scope_reviewed",
                   "preferred_sample_eligible", "financial_basis"]
    frame = calendar_lag(frame, lag_columns)
    valid_pair = (
        frame.module_capacity_gw.notna() & frame.module_capacity_gw_lag.gt(0)
        & frame.capacity_geography.ne("")
        & frame.capacity_geography.eq(frame.capacity_geography_lag)
        & frame.capacity_definition.isin(["year_end_annual_nameplate_modules","year_end_reported_module_manufacturing_capacity"])
        & frame.capacity_definition.eq(frame.capacity_definition_lag)
        & frame.capacity_scope_reviewed & frame.capacity_scope_reviewed_lag.astype('boolean').fillna(False).astype(bool)
    )
    frame["capacity_pair_comparable"] = valid_pair
    frame["mcg_pct"] = (100 * (frame.module_capacity_gw / frame.module_capacity_gw_lag - 1)).where(valid_pair)
    return frame.sort_values(["firm_id", "fiscal_year"]).reset_index(drop=True)

def clean_firms(root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    raw = pd.read_csv(root / "data/raw/manual/firm_observations.csv", dtype=str, keep_default_na=False)
    sources = pd.read_csv(root / "data/raw/source_manifest.csv", dtype=str, keep_default_na=False)
    allowed = set(VARIABLES + DIAGNOSTICS)
    if not set(raw.variable).issubset(allowed):
        raise ValueError("Unrecognized variable in extraction file")
    if raw.duplicated(["firm_id", "fiscal_year", "variable"]).any():
        raise ValueError("Duplicate cell; resolve competing vintages explicitly")
    if not set(raw.source_id).issubset(sources.source_id):
        raise ValueError("Unregistered source")
    for c in ["source_id", "page", "table", "original_label", "reported_value", "reported_unit", "retrieved_on"]:
        if raw[c].eq("").any():
            raise ValueError(f"Missing cell provenance: {c}")
    if not raw.validation_status.isin(["verified_primary_text", "verified_full_issuer_text"]).all():
        raise ValueError("Only verified primary-source observations enter curated data")
    raw["normalized_value"] = [normalize_value(r.reported_value, r.reported_unit, r.variable)
                               for r in raw.itertuples()]
    raw["fiscal_year"] = pd.to_numeric(raw.fiscal_year, errors="raise").astype(int)
    raw = raw.merge(sources[["source_id", "url", "access_status"]], on="source_id", validate="many_to_one")
    registry = pd.read_csv(root / "data/raw/firm_registry.csv", dtype=str, keep_default_na=False)
    if not set(raw.firm_id).issubset(registry.firm_id):
        raise ValueError("Unregistered firm")
    reviews = pd.read_csv(root / "data/raw/manual/scope_reviews.csv", dtype=str, keep_default_na=False)
    if reviews.duplicated(["firm_id", "fiscal_year"]).any():
        raise ValueError("Duplicate firm-year review")
    reviews["fiscal_year"] = reviews.fiscal_year.astype(int)
    for c in ["grant_scope_reviewed", "financial_scope_reviewed", "capacity_scope_reviewed"]:
        if not reviews[c].isin(["true", "false"]).all():
            raise ValueError(f"Invalid review flag: {c}")
        reviews[c] = reviews[c].eq("true")
    # Retain every source-backed issuer-year, including earlier histories. Never
    # fabricate pre-operation firm-years merely to match the industry grid.
    index = pd.MultiIndex.from_frame(raw[["firm_id", "fiscal_year"]].drop_duplicates())
    wide = raw.pivot(index=["firm_id", "fiscal_year"], columns="variable", values="normalized_value")
    wide = wide.reindex(index=index, columns=VARIABLES + DIAGNOSTICS).reset_index()
    wide.columns.name = None
    wide = wide.merge(registry[["firm_id", "firm_name"]], on="firm_id", validate="many_to_one")
    wide = wide.merge(reviews, on=["firm_id", "fiscal_year"], how="left", validate="one_to_one")
    for c in ["grant_scope_reviewed", "financial_scope_reviewed", "capacity_scope_reviewed"]:
        wide[c] = wide[c].astype('boolean').fillna(False).astype(bool)
    for c in ["capacity_geography", "capacity_definition", "review_notes"]:
        wide[c] = wide[c].fillna("")
    eligibility_path = root / "data/metadata/corporate_eligibility.csv"
    if eligibility_path.exists():
        eligibility = pd.read_csv(eligibility_path, keep_default_na=False)
        eligibility['preferred_sample_eligible'] = eligibility.preferred_sample_eligible.astype(str).str.lower().eq('true')
        wide = wide.merge(eligibility[['firm_id','preferred_sample_eligible','eligible_from_year']],on='firm_id',how='left',validate='many_to_one')
        wide['preferred_sample_eligible'] = wide.preferred_sample_eligible.astype('boolean').fillna(False).astype(bool) & wide.fiscal_year.ge(pd.to_numeric(wide.eligible_from_year,errors='coerce'))
    else:
        wide['preferred_sample_eligible'] = True
    wide['financial_basis'] = 'consolidated_issuer_basis'
    # Explicit restatement breaks: do not mix the old controls with a newer
    # accounting basis merely because the calendar years are consecutive.
    wide.loc[wide.firm_id.eq('002506.SZ'),'financial_basis'] = np.where(wide.loc[wide.firm_id.eq('002506.SZ'),'fiscal_year'].ge(2022),'cas_interpretation16_restated','before_interpretation16')
    wide.loc[wide.firm_id.eq('601012.SH'),'financial_basis'] = np.where(wide.loc[wide.firm_id.eq('601012.SH'),'fiscal_year'].ge(2024),'latest_2025_restated','earlier_report_basis')
    # Newly recovered2023 reports explicitly restate2022 under CAS Interpretation16.
    # Apply the same conservative cross-basis gate used for GCL, rather than
    # retaining these newly identified transitions merely to meet a sample target.
    for fid in ['300118.SZ','600537.SH','002459.SZ']:
        mask=wide.firm_id.eq(fid)
        wide.loc[mask,'financial_basis']=np.where(wide.loc[mask,'fiscal_year'].ge(2022),'cas_interpretation16_restated','before_interpretation16')
    # Negative equity is economically possible, especially among distressed or
    # exited manufacturers. Flag it for review rather than deleting such firms.
    wide["negative_equity_flag"] = wide.liabilities_rmb.gt(wide.assets_rmb) & wide.assets_rmb.notna()
    wide["has_any_observation"] = wide[VARIABLES].notna().any(axis=1)
    scope = json.loads((root / "data/metadata/research_scope.json").read_text())
    wide["is_outcome_window"] = wide.fiscal_year.le(scope["annual_last_complete_year"])
    refs = raw.groupby(["firm_id", "fiscal_year"]).source_id.agg(lambda s: ";".join(sorted(set(s))))
    wide = wide.merge(refs.rename("source_ids"), on=["firm_id", "fiscal_year"], how="left")
    wide["source_ids"] = wide.source_ids.fillna("")
    return derive(wide), raw

def historical_changes(data: pd.DataFrame) -> pd.DataFrame:
    """Compute changes only within a source-defined segment and a calendar-year pair."""
    key = ["series_id", "variable", "comparison_group"]
    previous = data[key + ["year", "point_value"]].copy()
    previous["year"] += 1
    previous = previous.rename(columns={"point_value": "previous_value"})
    data = data.merge(previous, on=key + ["year"], how="left", validate="one_to_one")
    valid = data.point_value.notna() & data.previous_value.gt(0)
    data["yoy_pct"] = (100 * (data.point_value / data.previous_value - 1)).where(valid)
    data["annual_net_change"] = (data.point_value - data.previous_value).where(valid)
    return data

def historical_cagr(data: pd.DataFrame, start: int, end: int) -> tuple[float | None, str]:
    selected = data.loc[data.year.isin([start, end])]
    if end <= start or len(selected) != 2:
        return None, "missing endpoint or invalid elapsed years"
    a, b = selected.sort_values("year").iloc[0], selected.sort_values("year").iloc[1]
    if a.comparison_group != b.comparison_group:
        return None, "incompatible source definitions or vintages"
    if pd.isna(a.point_value) or pd.isna(b.point_value) or min(a.point_value, b.point_value) <= 0:
        return None, "nonpositive endpoint or bound rather than point estimate"
    return float(100 * ((b.point_value / a.point_value) ** (1 / (end - start)) - 1)), "computed; endpoints may be reported estimates"

def load_history(root: Path) -> pd.DataFrame:
    data = pd.read_csv(root / "data/raw/manual/historical_observations.csv", keep_default_na=False)
    data = pd.concat([data, irena_observations(root)], ignore_index=True)
    manifest = pd.read_csv(root / "data/raw/source_manifest.csv", keep_default_na=False)
    if data.duplicated(["series_id", "variable", "year"]).any():
        raise ValueError("Duplicate source-series observation")
    if not set(data.source_id).issubset(manifest.source_id):
        raise ValueError("Unknown historical source")
    if not data.relation.isin(["eq", "approx", "gt"]).all():
        raise ValueError("Unsupported numerical qualifier")
    factors = {"MW": .001, "GW": 1., "CNY/W": 1., "USD/W": 1., "USD": 1.}
    if not set(data.reported_unit).issubset(factors):
        raise ValueError("Unknown historical unit")
    wrong_capacity_unit = data.variable.str.endswith("_gw") & ~data.reported_unit.isin(["MW", "GW"])
    if wrong_capacity_unit.any():
        raise ValueError("Historical power/production unit mismatch")
    for column in ["source_id", "locator", "comparison_group", "scope", "retrieved_on"]:
        if data[column].eq("").any():
            raise ValueError(f"Missing historical provenance: {column}")
    data["year"] = pd.to_numeric(data.year, errors="raise").astype(int)
    data["reported_value"] = pd.to_numeric(data.reported_value, errors="raise")
    if not np.isfinite(data.reported_value).all() or data.reported_value.lt(0).any():
        raise ValueError("Invalid historical numerical observation")
    data["value"] = data.reported_value * data.reported_unit.map(factors)
    # Approximate published point estimates remain usable with qualification;
    # an inequality threshold can never become a point estimate.
    data["point_value"] = data.value.where(data.relation.ne("gt"))
    data["lower_bound"] = data.value.where(data.relation.eq("gt"))
    data = data.merge(manifest[["source_id", "url"]], on="source_id", validate="many_to_one")
    return historical_changes(data)


def reviewed_mask(frame):
    """Unchanged issuer, accounting-basis and calendar-lag requirements."""
    return (frame.is_outcome_window & frame.grant_scope_reviewed_lag.astype('boolean').fillna(False).astype(bool)
        & frame.financial_scope_reviewed & frame.financial_scope_reviewed_lag.astype('boolean').fillna(False).astype(bool)
        & frame.preferred_sample_eligible & frame.preferred_sample_eligible_lag.astype('boolean').fillna(False).astype(bool)
        & frame.financial_basis.eq(frame.financial_basis_lag))


def irena_observations(root=ROOT):
    """Rebuild China and world PV stocks from the original IRENASTAT country extract."""
    path=Path(root)/'data/raw/irenastat_2026_h2_pv_capacity.csv'
    source='irenastat_2026_h2'
    manifest=pd.read_csv(Path(root)/'data/raw/source_manifest.csv',keep_default_na=False).set_index('source_id')
    if hashlib.sha256(path.read_bytes()).hexdigest() not in manifest.loc[source,'notes']:
        raise ValueError('IRENASTAT original CSV checksum mismatch')
    data=pd.read_csv(path,skiprows=2,encoding='cp1252',keep_default_na=False)
    if (len(data)!=224*26 or data['Country/area'].nunique()!=224 or data.duplicated(['Country/area','Year']).any()
            or set(data.Year)!=set(range(2000,2026)) or not data.groupby('Year')['Country/area'].size().eq(224).all()):
        raise ValueError('Incomplete IRENASTAT country/year extract')
    for col,expected in [('Technology','Solar photovoltaic'),('Data Type','Electrical Installed Capacity (MW)'),('Grid connection','All')]:
        if not data[col].eq(expected).all():raise ValueError(f'Unexpected IRENASTAT dimension: {col}')
    data['mw']=pd.to_numeric(data['Electricity statistics'].replace('..',np.nan),errors='raise')
    if data.mw.lt(0).any():raise ValueError('Negative installed capacity')
    china=data.loc[data['Country/area'].eq('China')].set_index('Year').mw
    if china.isna().any():raise ValueError('Missing China capacity')
    world=data.groupby('Year').mw.agg(['sum','count'])
    if (world['sum']<china).any():raise ValueError('World capacity smaller than China')
    rows=[]
    for region,values in [('china',china),('global',world['sum'])]:
        var=f'{region}_solar_installed_capacity_gw'
        for year,mw in values.items():
            note=('China country row; grid connection All' if region=='china' else
                f'Sum of {world.loc[year,"count"]} numeric country/area entries of 224; .. excluded, not imputed')
            rows.append(dict(observation_id=f'{source}_{region}_{year}',series_id=source,variable=var,year=year,
                reported_value=round(mw,2),reported_unit='MW',relation='eq',scope='Solar photovoltaic installed electrical capacity, all grid connections',
                source_id=source,locator=f'Original CSV, Year={year}; {note}',comparison_group=source,source_flag='',baseline_rank=-10,
                retrieved_on=manifest.loc[source,'retrieved_on'],notes=note))
    return pd.DataFrame(rows)


def history_baseline(history,root=ROOT):
    preferences=json.loads((Path(root)/'data/metadata/research_scope.json').read_text())['industry_baseline_observations']
    ids=[obs for by_year in preferences.values() for obs in by_year.values()]
    if len(ids)!=len(set(ids)) or not set(ids).issubset(history.observation_id):
        raise ValueError('Invalid explicit historical baseline selection')
    selected=history.loc[history.observation_id.isin(ids)|history.source_id.eq('irenastat_2026_h2')].copy()
    if selected.duplicated(['variable','year']).any():raise ValueError('More than one primary reading per indicator/year')
    return selected.sort_values(['variable','year']).reset_index(drop=True)


def industry_year(history,root=ROOT):
    baseline=history_baseline(history,root)
    grid=pd.DataFrame(index=pd.Index(range(2000,2026),name='year'))
    for var,group in baseline.groupby('variable'):
        g=group.set_index('year');grid[var]=g.point_value
        grid[var+'_source_id']=g.source_id
        grid[var+'_relation']=g.relation
        if g.lower_bound.notna().any():grid[var+'_lower_bound']=g.lower_bound
    for region in ['china','global']:
        stock=f'{region}_solar_installed_capacity_gw'
        grid[f'{region}_solar_net_additions_gw']=grid[stock].diff()
    return grid.reset_index()


def matched_production_shares(history, root=ROOT):
    """Use matched source-year module output, never a cross-vintage division."""
    scope=json.loads((Path(root)/'data/metadata/research_scope.json').read_text())
    preferences=scope.get('manufacturing_share_preferences',{})
    rows=[]
    for (year,source),g in history.groupby(['year','source_id']):
        if year in scope.get('manufacturing_share_excluded_years',[]):continue
        cn=g.loc[g.variable.eq('china_module_production_gw')&g.point_value.notna()]
        world=g.loc[g.variable.eq('global_module_production_gw')&g.point_value.gt(0)]
        if len(cn)>1:cn=cn.loc[cn.baseline_rank.eq(cn.baseline_rank.min())]
        if len(world)>1:world=world.loc[world.baseline_rank.eq(world.baseline_rank.min())]
        if len(cn)==len(world)==1:
            rows.append(dict(year=int(year),source_id=source,china_gw=cn.iloc[0].point_value,world_gw=world.iloc[0].point_value,
                share_pct=100*cn.iloc[0].point_value/world.iloc[0].point_value,
                locator=cn.iloc[0].locator+'; '+world.iloc[0].locator,url=cn.iloc[0].url))
    data=pd.DataFrame(rows);data['preferred']=False
    for year,g in data.groupby('year'):
        selected=g if len(g)==1 else g.loc[g.source_id.eq(preferences.get(str(year),'Not selected'))]
        if len(selected)==1:data.loc[selected.index,'preferred']=True
    return data.loc[data.preferred].drop(columns='preferred').sort_values('year').reset_index(drop=True)


def clean_operations(root=ROOT):
    data=pd.read_csv(Path(root)/'data/raw/manual/manufacturing_observations.csv',keep_default_na=False)
    if data.observation_id.duplicated().any():raise ValueError('Duplicate manufacturing observation')
    data['value_gw']=pd.to_numeric(data.reported_value)*data.reported_unit.map({'MW':.001,'GW':1})
    data['point_value']=data.value_gw.where(data.relation.eq('eq'))
    prior=data[['firm_id','year','variable','comparison_group','point_value']].copy();prior['year']+=1
    data=data.merge(prior.rename(columns={'point_value':'previous_value'}),on=['firm_id','year','variable','comparison_group'],how='left',validate='one_to_one')
    data['diagnostic_growth_pct']=(100*(data.point_value/data.previous_value-1)).where(data.previous_value.gt(0))
    return data


def model_input_audit(sample,root=ROOT):
    """Trace the six required financial cells per outcome case to retained readings."""
    from acquisition import read_source_text
    root=Path(root);raw=pd.read_csv(root/'data/raw/manual/firm_observations.csv',dtype=str,keep_default_na=False)
    reconciliation=pd.read_csv(root/'data/metadata/grant_component_reconciliation.csv',dtype=str,keep_default_na=False)
    taxes=pd.read_csv(root/'data/metadata/grant_tax_exclusions.csv',dtype=str,keep_default_na=False)
    pages=pd.read_csv(root/'data/metadata/original_pdf_pagination_reviews.csv',dtype=str,keep_default_na=False)
    urls=pd.read_csv(root/'data/raw/source_manifest.csv',keep_default_na=False).set_index('source_id').url.to_dict()
    text_cache={};output=[]
    def text(sid):
        if sid not in text_cache:text_cache[sid]=read_source_text(sid,root)
        return text_cache[sid]
    def present(value,content):
        n=Decimal(str(value));return any(v in content for v in [str(n),f'{n:.2f}',f'{n:,.2f}'])
    for row in sample.itertuples():
        for year,variables in [(row.fiscal_year,['rd_total_rmb','revenue_rmb']),
          (row.fiscal_year-1,['grant_income_rmb','revenue_rmb','assets_rmb','liabilities_rmb'])]:
            for variable in variables:
                selected=raw.loc[raw.firm_id.eq(row.firm_id)&raw.fiscal_year.eq(str(year))&raw.variable.eq(variable)]
                if len(selected)!=1:raise ValueError('No unique model input cell')
                cell=selected.iloc[0];verified=present(cell.reported_value,text(cell.source_id));calculation='Direct reported number'
                if variable=='grant_income_rmb':
                    rc=reconciliation.loc[reconciliation.firm_id.eq(row.firm_id)&reconciliation.year.eq(str(year))]
                    if len(rc)!=1:raise ValueError('Grant reconciliation absent')
                    rc=rc.iloc[0];parts=[rc[c] or '0' for c in ['component1_rmb','component2_rmb','component3_rmb']]
                    deduction=Decimal(rc.tax_exclusion_rmb or '0')
                    verified=(sum(map(Decimal,parts))-deduction==Decimal(cell.reported_value)
                        and rc.review_status=='RECONCILED' and all(Decimal(v)==0 or present(v,text(rc.source_id)) for v in parts))
                    if deduction:
                        tax=taxes.loc[taxes.firm_id.eq(row.firm_id)&taxes.year.eq(str(year))]
                        verified &= sum(Decimal(t.excluded_rmb) for t in tax.itertuples())==deduction
                        verified &= all(present(t.excluded_rmb,text(t.source_id)) for t in tax.itertuples())
                    calculation=' + '.join(parts)+' - '+str(deduction)+' = '+cell.reported_value
                page_verified=((pages.source_id==cell.source_id)&(pages.firm_id==row.firm_id)&(pages.year==str(year))&(pages.variable==variable)).any()
                output.append(dict(firm_id=row.firm_id,outcome_year=row.fiscal_year,source_year=year,variable=variable,
                    reported_value=cell.reported_value,reported_unit=cell.reported_unit,source_id=cell.source_id,url=urls[cell.source_id],
                    original_label=cell.original_label,locator=cell.page,calculation=calculation,
                    numeric_reading_verified=bool(verified),original_pdf_page_rechecked=bool(page_verified)))
    audit=pd.DataFrame(output)
    if not audit.numeric_reading_verified.all():raise ValueError('A model input failed the retained-source/reconciliation audit')
    return audit
