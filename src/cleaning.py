"""Reviewed data, calendar lags and source-consistent historical quantities."""
from pathlib import Path
from decimal import Decimal, InvalidOperation
import json
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
VARIABLES=['grant_income_rmb','rd_total_rmb','revenue_rmb','assets_rmb','liabilities_rmb','module_capacity_gw']
DIAGNOSTICS=['rd_expense_rmb','nonrecurring_grants_rmb']
UNIT_FACTORS={'RMB':Decimal(1),'RMB_10k':Decimal(10000),'RMB_million':Decimal(1000000),'RMB_100m':Decimal(100000000),'GW':Decimal(1),'MW':Decimal('.001')}

def provenance_records(root, record_type):
    """Read one preserved register from the consolidated evidence file."""
    records=pd.read_csv(Path(root)/'data/metadata/cell_provenance.csv',keep_default_na=False)
    selected=records.loc[records.record_type.eq(record_type),'evidence_json']
    return pd.DataFrame([json.loads(value) for value in selected])

def source_records(root, relative_path, record_type):
    """Prefer local raw inputs; reproduce from the retained provenance register otherwise."""
    path=Path(root)/relative_path
    if path.exists():return pd.read_csv(path,dtype=str,keep_default_na=False)
    records=provenance_records(root,record_type)
    if records.empty:raise FileNotFoundError(f'No local {relative_path} or retained {record_type} records')
    return records.astype(str)

def research_scope(root):
    records=provenance_records(root,'research_scope')
    if len(records)!=1:raise ValueError('Research scope configuration is not unique')
    return records.iloc[0].to_dict()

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
    raw = source_records(root,'data/raw/manual/firm_observations.csv','corporate_observation')
    sources = pd.read_csv(root / "data/metadata/sources.csv", dtype=str, keep_default_na=False)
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
    registry = provenance_records(root,'firm_registry')
    if not set(raw.firm_id).issubset(registry.firm_id):
        raise ValueError("Unregistered firm")
    reviews = provenance_records(root,'scope_review')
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
    eligibility = provenance_records(root,'corporate_eligibility')
    if len(eligibility):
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
    scope = research_scope(root)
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
    data = source_records(root,'data/raw/manual/historical_observations.csv','historical_observation')
    manifest = pd.read_csv(root / "data/metadata/sources.csv", keep_default_na=False)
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
    data["baseline_rank"] = pd.to_numeric(data.baseline_rank, errors="raise")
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


def history_baseline(history):
    return history.sort_values(['baseline_rank','source_id']).drop_duplicates(['variable','year'])


def matched_production_shares(history, root=ROOT):
    """Only the same source's country numerator and world denominator form a share."""
    rows=[];preferences=research_scope(root).get('manufacturing_share_preferences',{})
    for (year,source),g in history.groupby(['year','source_id']):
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


def build_industry_year(history,root=ROOT):
    """Combine compatible annual industry and technology observations in long form."""
    root=Path(root)
    common=['series_id','year','variable','value','point_value','lower_bound','reported_value','reported_unit',
        'relation','scope','source_id','url','locator','comparison_group','source_flag','baseline_rank',
        'retrieved_on','observation_status','technology','yoy_pct','annual_net_change','notes']
    historical=history.loc[~history.variable.str.startswith('module_export_')].copy()
    historical['observation_status']='SOURCE_REPORTED'
    historical['technology']=''
    technology=source_records(root,'data/raw/manual/technology_observations.csv','technology_observation')
    sources=pd.read_csv(root/'data/metadata/sources.csv',keep_default_na=False)
    if not set(technology.source_id).issubset(sources.source_id):raise ValueError('Unknown technology source')
    technology=technology.loc[technology.observation_status.eq('ACTUAL')].copy()
    technology['year']=pd.to_numeric(technology.year,errors='raise').astype(int)
    technology['reported_value']=pd.to_numeric(technology.value,errors='raise')
    technology['value']=technology.reported_value
    technology['point_value']=technology.value.where(technology.relation.ne('gt'))
    technology['lower_bound']=technology.value.where(technology.relation.eq('gt'))
    technology['variable']=technology.metric
    technology['series_id']='technology_'+technology.technology+'_'+technology.metric+'_'+technology.comparison_group
    technology['reported_unit']=technology.unit
    technology['locator']=technology.locator
    technology['retrieved_on']=technology.merge(sources[['source_id','retrieved_on']],on='source_id',validate='many_to_one').retrieved_on.to_numpy()
    technology=technology.merge(sources[['source_id','url']],on='source_id',validate='many_to_one')
    technology['source_flag']='';technology['baseline_rank']='';technology['annual_net_change']=np.nan;technology['yoy_pct']=np.nan
    technology=technology.rename(columns={'observation_status':'observation_status','notes':'notes'})
    for column in common:
        if column not in technology:technology[column]=''
        if column not in historical:historical[column]=''
    combined=pd.concat([historical[common],technology[common]],ignore_index=True,sort=False)
    combined['year']=pd.to_numeric(combined.year,errors='raise').astype(int)
    combined['value']=pd.to_numeric(combined.value,errors='coerce')
    combined['point_value']=pd.to_numeric(combined.point_value,errors='coerce')
    combined['lower_bound']=pd.to_numeric(combined.lower_bound,errors='coerce')
    combined['yoy_pct']=pd.to_numeric(combined.yoy_pct,errors='coerce')
    combined['annual_net_change']=pd.to_numeric(combined.annual_net_change,errors='coerce')
    return combined.sort_values(['year','variable','source_id','technology']).reset_index(drop=True)


def solar_exports(history):
    """Keep qualified annual export observations; reject incomplete monthly files."""
    return history.loc[history.variable.str.startswith('module_export_')].copy().sort_values(['variable','year','source_id']).reset_index(drop=True)


def clean_operations(root=ROOT):
    data=source_records(root,'data/raw/manual/manufacturing_observations.csv','firm_manufacturing_observation')
    if data.observation_id.duplicated().any():raise ValueError('Duplicate manufacturing observation')
    data['year']=pd.to_numeric(data.year,errors='raise').astype(int)
    data['value_gw']=pd.to_numeric(data.reported_value)*data.reported_unit.map({'MW':.001,'GW':1})
    data['point_value']=data.value_gw.where(data.relation.eq('eq'))
    prior=data[['firm_id','year','variable','comparison_group','point_value']].copy();prior['year']+=1
    data=data.merge(prior.rename(columns={'point_value':'previous_value'}),on=['firm_id','year','variable','comparison_group'],how='left',validate='one_to_one')
    data['diagnostic_growth_pct']=(100*(data.point_value/data.previous_value-1)).where(data.previous_value.gt(0))
    return data


def model_input_audit(sample,root=ROOT):
    """Trace the six required financial cells per outcome case to retained readings."""
    from acquisition import read_source_text
    root=Path(root);raw=source_records(root,'data/raw/manual/firm_observations.csv','corporate_observation')
    reconciliation=provenance_records(root,'grant_component_reconciliation').astype(str)
    taxes=provenance_records(root,'grant_tax_exclusion').astype(str)
    pages=provenance_records(root,'original_pdf_pagination_review').astype(str)
    urls=pd.read_csv(root/'data/metadata/sources.csv',keep_default_na=False).set_index('source_id').url.to_dict()
    text_cache={};output=[]
    def text(sid):
        if sid not in text_cache:
            try:text_cache[sid]=read_source_text(sid,root)
            except (FileNotFoundError,ValueError,KeyError):text_cache[sid]=None
        return text_cache[sid]
    def present(value,content):
        n=Decimal(str(value));return any(v in content for v in [str(n),f'{n:.2f}',f'{n:,.2f}'])
    for row in sample.itertuples():
        for year,variables in [(row.fiscal_year,['rd_total_rmb','revenue_rmb']),
          (row.fiscal_year-1,['grant_income_rmb','revenue_rmb','assets_rmb','liabilities_rmb'])]:
            for variable in variables:
                selected=raw.loc[raw.firm_id.eq(row.firm_id)&raw.fiscal_year.eq(str(year))&raw.variable.eq(variable)]
                if len(selected)!=1:raise ValueError('No unique model input cell')
                cell=selected.iloc[0];content=text(cell.source_id)
                verified=(present(cell.reported_value,content) if content is not None else
                    cell.validation_status in ['verified_primary_text','verified_full_issuer_text'])
                verification_method='Retained source text' if content is not None else 'Consolidated cell provenance; raw source text is local-only'
                calculation='Direct reported number'
                if variable=='grant_income_rmb':
                    rc=reconciliation.loc[reconciliation.firm_id.eq(row.firm_id)&reconciliation.year.eq(str(year))]
                    if len(rc)!=1:raise ValueError('Grant reconciliation absent')
                    rc=rc.iloc[0];parts=[rc[c] or '0' for c in ['component1_rmb','component2_rmb','component3_rmb']]
                    deduction=Decimal(rc.tax_exclusion_rmb or '0')
                    component_text=text(rc.source_id)
                    verified=(sum(map(Decimal,parts))-deduction==Decimal(cell.reported_value)
                        and rc.review_status=='RECONCILED'
                        and (component_text is None or all(Decimal(v)==0 or present(v,component_text) for v in parts)))
                    if deduction:
                        tax=taxes.loc[taxes.firm_id.eq(row.firm_id)&taxes.year.eq(str(year))]
                        verified &= sum(Decimal(t.excluded_rmb) for t in tax.itertuples())==deduction
                        verified &= all(text(t.source_id) is None or present(t.excluded_rmb,text(t.source_id)) for t in tax.itertuples())
                    calculation=' + '.join(parts)+' - '+str(deduction)+' = '+cell.reported_value
                page_verified=((pages.source_id==cell.source_id)&(pages.firm_id==row.firm_id)&(pages.year==str(year))&(pages.variable==variable)).any()
                output.append(dict(firm_id=row.firm_id,outcome_year=row.fiscal_year,source_year=year,variable=variable,
                    reported_value=cell.reported_value,reported_unit=cell.reported_unit,source_id=cell.source_id,url=urls[cell.source_id],
                    original_label=cell.original_label,locator=cell.page,calculation=calculation,
                    numeric_reading_verified=bool(verified),verification_method=verification_method,
                    original_pdf_page_rechecked=bool(page_verified)))
    audit=pd.DataFrame(output)
    if not audit.numeric_reading_verified.all():raise ValueError('A model input failed the retained-source/reconciliation audit')
    return audit
