"""Focused preliminary analysis: one estimated model and one proposed model."""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json

import numpy as np
import pandas as pd
import statsmodels.api as sm

from cleaning import (ROOT, clean_firms, load_history, history_baseline,
    matched_production_shares, clean_operations, reviewed_mask, model_input_audit, industry_year)

COVARS=['sub_pct_lag','size_ln_rmb_lag','lev_pct_lag']


def model_sample(frame,outcome):
    return frame.loc[reviewed_mask(frame)&frame[[outcome,*COVARS]].notna().all(axis=1)].copy().reset_index(drop=True)


def design_matrix(sample,subsidy='sub_pct_lag'):
    """Least-squares dummy variables implement the existing two-way FE model."""
    return pd.concat([pd.Series(1.,index=sample.index,name='Intercept'),
        sample[[subsidy,'size_ln_rmb_lag','lev_pct_lag']],
        pd.get_dummies(sample.firm_id,prefix='firm',drop_first=True,dtype=float),
        pd.get_dummies(sample.fiscal_year,prefix='year',drop_first=True,dtype=float)],axis=1)


def sample_diagnostics(sample,outcome):
    if not len(sample):return dict(N=0,firms=0,years=[],rank=0,columns=0,residual_df=0,clusters=0,covariate_rank_after_FE=0)
    x=design_matrix(sample);rank=int(np.linalg.matrix_rank(x))
    fe=np.column_stack([np.ones(len(sample)),pd.get_dummies(sample.firm_id,drop_first=True,dtype=float),pd.get_dummies(sample.fiscal_year,drop_first=True,dtype=float)])
    covars=sample[COVARS].to_numpy(float)
    residualized=covars-fe@np.linalg.lstsq(fe,covars,rcond=None)[0]
    absorbed=[name for i,name in enumerate(COVARS) if np.linalg.norm(residualized[:,i])<1e-9*max(1,np.linalg.norm(covars[:,i]))]
    firms=[];variation=[]
    for fid,g in sample.groupby('firm_id'):
        firms.append(dict(firm_id=fid,firm_name=g.firm_name.iloc[0],N=len(g),years=sorted(map(int,g.fiscal_year)),
            consecutive_pairs=int(g.fiscal_year.sort_values().diff().eq(1).sum())))
        for v in [outcome,*COVARS]:variation.append(dict(firm_id=fid,variable=v,sd=float(g[v].std()),distinct=int(g[v].nunique())))
    return dict(N=len(sample),firms=int(sample.firm_id.nunique()),clusters=int(sample.firm_id.nunique()),
        years=sorted(map(int,sample.fiscal_year.unique())),rank=rank,columns=x.shape[1],residual_df=len(sample)-rank,
        consecutive_outcome_pairs=sum(g['consecutive_pairs'] for g in firms),observations_by_firm=firms,
        within_firm_variation=variation,absorbed_covariates=absorbed,
        covariate_rank_after_FE=int(np.linalg.matrix_rank(residualized)),
        fixed_effects_absorb='Issuer-invariant attributes and common year shocks; they do not absorb issuer-specific changing demand, grant targeting or reverse causality.')


def screening_failures(d):
    return [reason for failed,reason in [
        (d['N'] < 60, 'fewer than 60 complete firm-years'),
        (d['firms'] < 10, 'fewer than 10 firms'),
        (d['rank'] != d['columns'], 'rank-deficient design'),
        (d['residual_df'] <= 5, 'at most five residual degrees of freedom'),
        (d['covariate_rank_after_FE'] != 3, 'unidentified slopes after fixed effects')
    ] if failed]


def fit_twfe(sample, outcome, subsidy='sub_pct_lag'):
    x=design_matrix(sample,subsidy)
    if sample.duplicated(['firm_id','fiscal_year']).any():
        raise ValueError('Duplicate firm-year')
    if not np.isfinite(x.to_numpy()).all() or not np.isfinite(sample[outcome]).all():
        raise ValueError('Missing or nonfinite model input')
    if np.linalg.matrix_rank(x)!=x.shape[1] or len(sample)-x.shape[1]<=5:
        raise ValueError('Rank-deficient or saturated design')
    if sample.firm_id.nunique()<2:
        raise ValueError('Clustered inference requires more than one firm')
    return sm.OLS(sample[outcome],x).fit(cov_type='cluster',
        cov_kwds={'groups':sample.firm_id,'use_correction':True,'df_correction':True},use_t=True)


def fit_model1(sample,subsidy='sub_pct_lag'):
    return fit_twfe(sample,'rdi_pct',subsidy)


def fit_model2(sample):
    failures=screening_failures(sample_diagnostics(sample,'mcg_pct'))
    if failures:
        raise ValueError('Capacity model unavailable. ' + '. '.join(failures))
    growth=100*(sample.module_capacity_gw/sample.module_capacity_gw_lag-1)
    if not (reviewed_mask(sample) & sample.capacity_pair_comparable).all() or not np.allclose(
            sample.mcg_pct,growth,rtol=1e-10,atol=1e-10):
        raise ValueError('Unreviewed or inconsistent capacity growth')
    return fit_twfe(sample,'mcg_pct')


def within_r2(result):
    """Compare full-model RSS with RSS after projecting onto both sets of effects."""
    x=result.model.exog
    effects=np.column_stack((x[:,0],x[:,4:]))
    y=result.model.endog
    residual=y-effects@np.linalg.lstsq(effects,y,rcond=None)[0]
    total=residual@residual
    if total<=0:
        raise ValueError('No outcome variation after absorbing fixed effects')
    return float(1-result.ssr/total)


def coefficient_table(result,sample,subsidy,specification):
    ci=result.conf_int();rows=[];r2=within_r2(result)
    for term in [subsidy,'size_ln_rmb_lag','lev_pct_lag']:
        rows.append(dict(specification=specification,term=term,coefficient=float(result.params[term]),
            cluster_se=float(result.bse[term]),ci95_low=float(ci.loc[term,0]),ci95_high=float(ci.loc[term,1]),
            p_value=float(result.pvalues[term]),N=int(result.nobs),firms=int(sample.firm_id.nunique()),
            actual_years=','.join(map(str,sorted(sample.fiscal_year.unique()))),
            design_rank=int(np.linalg.matrix_rank(result.model.exog)),residual_df=int(result.df_resid),
            inference_df=int(result.df_resid_inference),within_r2=r2,firm_FE=True,year_FE=True,
            inference='Firm-clustered CR1; t(G-1); ten-cluster inference is fragile; association, not causation'))
    return pd.DataFrame(rows)


def essential_robustness(sample):
    alternate=fit_model1(sample,'sub_assets_pct_lag')
    table=coefficient_table(alternate,sample,'sub_assets_pct_lag','grants/assets scaling')
    sensitivity=[]
    for fid,g in sample.groupby('firm_id'):
        reduced=sample.loc[sample.firm_id.ne(fid)].copy()
        fit=fit_model1(reduced);ci=fit.conf_int().loc['sub_pct_lag']
        sensitivity.append(dict(omitted_firm_id=fid,omitted_firm=g.firm_name.iloc[0],N=len(reduced),
            firms=int(reduced.firm_id.nunique()),coefficient=float(fit.params['sub_pct_lag']),
            cluster_se=float(fit.bse['sub_pct_lag']),ci95_low=float(ci.iloc[0]),ci95_high=float(ci.iloc[1]),
            p_value=float(fit.pvalues['sub_pct_lag']),residual_df=int(fit.df_resid),inference_df=int(fit.df_resid_inference),
            role='Leave-one-firm-out influence diagnostic; not a replacement preferred sample'))
    return table,pd.DataFrame(sensitivity)


def corporate_descriptives(sample):
    definitions=[('rdi_pct','Total R&D / revenue, current year','%'),
        ('sub_pct_lag','Recognized grants / revenue, prior year','%'),
        ('size_ln_rmb_lag','Log total assets, prior year','ln RMB'),
        ('lev_pct_lag','Liabilities / assets, prior year','%'),
        ('rd_total_rmb','Total R&D investment, current year','RMB billion'),
        ('revenue_rmb','Operating revenue, current year','RMB billion'),
        ('assets_rmb_lag','Total assets, prior year','RMB billion')]
    rows=[]
    for v,label,unit in definitions:
        series=sample[v]/(1e9 if unit=='RMB billion' else 1)
        rows.append(dict(variable=v,definition=label,unit=unit,N=int(series.notna().sum()),firms=int(sample.firm_id.nunique()),
            mean=series.mean(),sd=series.std(),median=series.median(),minimum=series.min(),maximum=series.max()))
    return pd.DataFrame(rows)


def historical_corporate_cohort(frame):
    """Hold issuers fixed for nominal historical funding totals, 2016–2025."""
    data=frame.loc[frame.fiscal_year.between(2016,2025)&frame.preferred_sample_eligible&frame.financial_scope_reviewed&frame.grant_scope_reviewed]
    data=data.dropna(subset=['grant_income_rmb','rd_total_rmb','revenue_rmb'])
    ids=data.groupby('firm_id').fiscal_year.nunique();ids=ids.loc[ids.eq(10)].index
    data=data.loc[data.firm_id.isin(ids)]
    if len(ids)<2:raise ValueError('No useful fixed-issuer historical cohort')
    result=data.groupby('fiscal_year').agg(grants_rmb=('grant_income_rmb','sum'),rd_rmb=('rd_total_rmb','sum'),
        median_sub_pct=('sub_pct','median'),median_rdi_pct=('rdi_pct','median'),firms=('firm_id','nunique')).reset_index()
    result['firm_names']='; '.join(sorted(data.firm_name.unique()))
    return result


def table_markdown(data,decimals=3):
    data=data.copy()
    for col in data.select_dtypes('number'):
        if not pd.api.types.is_integer_dtype(data[col]):data[col]=data[col].map(lambda x:f'{x:.{decimals}f}' if pd.notna(x) else '—')
    clean=lambda value:str(value).replace('|','/').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(data.columns)+' |','| '+' | '.join(['---']*len(data.columns))+' |']+
        ['| '+' | '.join(map(clean,row))+' |' for row in data.itertuples(index=False,name=None)])


def write_findings(root,results,sensitivity,metadata,history,shares,cohort,industry):
    main=results.loc[(results.specification=='preferred')&results.term.eq('sub_pct_lag')].iloc[0]
    alt=results.loc[results.term.eq('sub_assets_pct_lag')].iloc[0]
    aiko=sensitivity.loc[sensitivity.omitted_firm_id.eq('600732.SH')].iloc[0]
    input_refs=metadata['source_input_references'];page_rechecked=metadata['independent_pdf_page_input_references']
    baseline=history_baseline(history,root)
    output=baseline.loc[baseline.variable.eq('china_module_production_gw')].sort_values('year')
    a,b=output.loc[output.year.isin([2024,2025])].itertuples(index=False);change=100*(b.value/a.value-1)
    last=industry.iloc[-1];start_price=industry.loc[industry.year.eq(2010),'module_price_cny_per_watt'].iloc[0]
    share=shares.loc[shares.year.eq(2024)].iloc[0]
    m2=metadata['model2']
    if m2['estimated']:
        row=m2['coefficients'][0]
        capacity_note=(f"Model 2 uses {m2['N']} cases in {m2['firms']} firms. The estimated grant slope is "
                       f"{row['coefficient']:.3f} (firm-clustered SE {row['cluster_se']:.3f}).")
    else:
        capacity_note=(f"Model 2 has {m2['N']} usable growth observations in {m2['firms']} firms. "
                       f"The design has rank {m2['rank']} and {m2['residual_df']} residual degrees of freedom. "
                       f"Of {m2['complete_control_rows']} otherwise eligible rows, {m2['missing_capacity_pairs']} lack comparable capacity pairs. "
                       "H2 remains untested. No capacity coefficient or substitute outcome is reported.")
    text=f'''# Preliminary findings and proposal evidence

Source review updated 18 December 2026; annual outcomes through 2025. Corporate data cutoff remains 12 December 2026.

## Historical evidence

China's reported module output fell from {a.value:g} GW in 2024 to {b.value:g} GW in 2025 ({change:.2f}%), using the compatible national-survey series. The national survey also reports manufacturing capability declining from 1,156.5 to 1,089.4 GW/year. These are industry annual capacity figures, not corporate year-end capacity. The comparable 2024–25 contraction describes industrial adjustment, not an identified rebate or standards effect. The policy figure uses one preferred published module-output observation per year from 2001–2025; 2000 remains missing. New national-survey readings replace the older 2014 and 2023 lower bounds without deleting them from provenance. Early report revisions are not treated as exact growth across publication boundaries.

IRENASTAT's September 2026 release covers 2000–2025 for China and the world (aggregated from country/area data in the same download). China's year-end photovoltaic capacity reached {last.china_solar_installed_capacity_gw:,.1f} GW in 2025, out of {last.global_solar_installed_capacity_gw:,.1f} GW globally. Net annual additions were {last.china_solar_net_additions_gw:,.1f} GW in China and {last.global_solar_net_additions_gw:,.1f} GW worldwide. The world numbers sum reported country/area entries; missing entries make the sum potentially incomplete, and changes may also reflect reporting coverage. These differences are net changes in the reported stocks, not gross installations.

The PVPS surveys report the typical standard crystalline-silicon module price falling from RMB {start_price:.2f}/W in 2010 to RMB {last.module_price_cny_per_watt:.2f}/W in 2025, with a temporary increase in 2021. The 2022 and 2023 survey readings (RMB 1.90 and 1.00/W) fill the prior gap. The common table heading supports a nominal typical-price series, but tax basis, quote timing and changes in module technology are not controlled. These are not volume-weighted transaction averages or causal cost estimates.

The matched 2024 global share is {share.share_pct:.2f}% ({share.china_gw:g}/{share.world_gw:g} GW), from the same PVPS source. Its 627 GW numerator differs from the later national survey's 627.5 GW; these vintages are retained and never combined to form a share. Earlier matched shares are plotted at actual years, not equally spaced categories. Updated Trends pairs retain 2019–2022 coverage; earlier matched annual report pairs add 2011–2013 and 2015. No defensible same-source 2025 pair was verified. The separate matched 2024 estimate uses the rounded numerator only for the share.

The fiscal-support/R&D figure holds four issuers fixed over 2016–2025: {cohort.firm_names.iloc[0]}. It shows nominal recognized grants and R&D inputs, alongside median intensities. These are issuer totals, not Chinese industry totals, and consolidation changes remain a qualification. Commercial TOPCon share (23.0% in 2023; 71.1% in 2024) and mass-production cell efficiency (25.4% in 2024) remain verified supplementary technology evidence, distinct from R&D expenditure.

## Model 1: actual preliminary estimate

The unchanged reviewed sample contains 60 observations from ten firms, fiscal years 2016–2025, with design rank 22 and 38 residual degrees of freedom. The within R² after removing firm and year effects is {main.within_r2:.3f}. All {input_refs} required input references pass the retained-text/reconciliation check; only {page_rechecked} of those references have an independent original-PDF page recheck. This is preliminary source verification, not a financial audit.

A one-percentage-point increase in prior-year grant intensity is associated with a {main.coefficient:+.3f} percentage point change in current R&D intensity, conditional on firm/year effects, lagged size and leverage (95% CI [{main.ci95_low:.3f}, {main.ci95_high:.3f}], p={main.p_value:.4f}). The coefficient is negative and does not support the positive H1 association in this sample. It is not evidence that subsidies cause R&D to fall.

{table_markdown(results[['specification','term','coefficient','cluster_se','ci95_low','ci95_high','p_value','N','firms']])}

Inference uses firm-clustered CR1 covariance with a finite-sample correction and Student t reference with 9 degrees of freedom (ten clusters minus one). Conventional clustered inference remains fragile with so few clusters.

## Essential robustness

Scaling grants by lagged assets gives beta={alt.coefficient:.3f}, 95% CI [{alt.ci95_low:.3f}, {alt.ci95_high:.3f}], p={alt.p_value:.4f}, on the same 60 cases. Leave-one-firm-out coefficients range from {sensitivity.coefficient.min():.3f} to {sensitivity.coefficient.max():.3f}; all remain negative. Omitting Aiko gives beta={aiko.coefficient:.3f}, CI [{aiko.ci95_low:.3f}, {aiko.ci95_high:.3f}], p={aiko.p_value:.4f}, N={aiko.N} and nine clusters. Thus the sign persists, while 5% significance does not. The original subsidy specification and the influential firm remain in the preferred sample; the sensitivity exercise is not a reason to select a convenient result.

## Model 2 and Section 5 expectations

{capacity_note}

The anticipated positive financing/technology mechanism in H1 competes with grant targeting toward weaker firms, recognition timing, revenue denominators and misallocation. Historical expansion also reflects global demand, scale and technology. Section 5 should present these expectations and implications separately from the negative preliminary Model 1 association. See METHODOLOGY.md for Sections 3–5.

## Data and inference limitations

The sample is unbalanced and selected from available listed module manufacturers. Recognized accounting grants omit other industrial-policy instruments; reported R&D is an input, sometimes including industrial pilot costs, rather than innovation productivity. Corporate records are globally consolidated; national manufacturing follows encapsulation geography. Accounting restatement breaks remain excluded. Grant targeting, reverse causality, changing consolidation and omitted firm-specific demand prevent causal interpretation. The small-cluster inference and scaling/influence sensitivity prevent a strong general conclusion.

Independent printed-page verification remains incomplete; exact labels, calculations, locators, rejected cells, source text and checksums are retained. Capacity histories are sparse and average/planned/bounded measures remain excluded from year-end growth. Historical manufacturing sources can disagree in scope and vintage; selected levels are recorded in the existing research-scope register, with alternatives preserved. Only the single IRENASTAT release is used for deployment (all grid connections; world sum excludes .. entries). Published early values and manufacturing capacity are descriptive; arbitrary cross-report growth rates are not calculated. The full monthly export release is unavailable; truncated downloads are excluded and are not a prerequisite for this proposal. Historical annual trade observations remain preserved. No new data-collection phase is required for usable preliminary evidence.

## Traceability

Every Model 1 case is identified in data/processed/model1_sample.csv and its six input cells in outputs/diagnostics/model1_source_audit.csv. External numerical findings resolve through data/metadata/finding_sources.csv, the source manifest and original raw locators. Figures and tables are regenerated by src/analysis.py and the importing notebook; full reconciliation and superseded-cell records remain under data/metadata/.
'''
    (root/'docs/FINDINGS.md').write_text(text)
    claims=[]
    for row in baseline.itertuples():claims.append(dict(finding=f'{row.variable} {row.year}',value=row.value,unit='RMB/W' if row.variable=='module_price_cny_per_watt' else 'GW/year' if 'module_capacity' in row.variable else 'GW',source_id=row.source_id,locator=row.locator,url=row.url,calculation='Published reading' if row.source_id!='irenastat_2026_h2' else row.notes))
    for row in shares.itertuples():claims.append(dict(finding=f'China world manufacturing share {row.year}',value=row.share_pct,unit='%',source_id=row.source_id,locator=row.locator,url=row.url,calculation=f'100*{row.china_gw}/{row.world_gw}; matched-source pair'))
    tech=pd.read_csv(root/'data/raw/manual/technology_observations.csv')
    sources=pd.read_csv(root/'data/raw/source_manifest.csv').set_index('source_id').url.to_dict()
    for row in tech.loc[((tech.technology=='TOPCon')&tech.year.isin([2023,2024]))].itertuples():
        claims.append(dict(finding=f'{row.technology} {row.metric} {row.year}',value=row.value,unit=row.unit,source_id=row.source_id,locator=row.locator,url=sources[row.source_id],calculation='Actual-year roadmap observation; not forecast'))
    pd.DataFrame(claims).to_csv(root/'data/metadata/finding_sources.csv',index=False)


def run_analysis(root=ROOT):
    root=Path(root);processed=root/'data/processed';tables=root/'outputs/tables';diagnostics=root/'outputs/diagnostics'
    for p in [processed,tables,diagnostics,root/'outputs/figures',root/'docs']:p.mkdir(parents=True,exist_ok=True)
    frame,provenance=clean_firms(root);history=load_history(root);operations=clean_operations(root)
    industry=industry_year(history,root)
    sample=model_sample(frame,'rdi_pct');capacity=model_sample(frame,'mcg_pct')
    m1=sample_diagnostics(sample,'rdi_pct');m2=sample_diagnostics(capacity,'mcg_pct')
    if screening_failures(m1):
        raise ValueError('Preferred Model 1 sample/design screen fails; no regression table produced')
    m1.update(status='ESTIMATED',estimated=True)
    failures=screening_failures(m2)
    pool=frame.loc[reviewed_mask(frame)&frame[COVARS].notna().all(axis=1)]
    m2.update(status='PROPOSED_ONLY' if failures else 'ESTIMATED',estimated=not failures,
              blocking_reasons=failures,complete_control_rows=len(pool),
              missing_capacity_pairs=int((~pool.capacity_pair_comparable).sum()))
    if not failures:
        second=fit_model2(capacity)
        m2['coefficients']=coefficient_table(second,capacity,'sub_pct_lag','capacity').to_dict('records')
    audit=model_input_audit(sample,root)
    fit=fit_model1(sample);results=coefficient_table(fit,sample,'sub_pct_lag','preferred')
    alternate,sensitivity=essential_robustness(sample);results=pd.concat([results,alternate],ignore_index=True)
    descriptives=corporate_descriptives(sample);cohort=historical_corporate_cohort(frame);shares=matched_production_shares(history,root)
    def unchanged(old,new):
        if not old.exists():return False
        try:pd.testing.assert_frame_equal(pd.read_csv(old).fillna(''),new.fillna(''),check_dtype=False,check_exact=False);return True
        except AssertionError:return False
    refresh_corporate=not all(unchanged(processed/name,new) for name,new in [('corporate_cohort.csv',cohort),('firm_year.csv',frame),('model1_sample.csv',sample)])
    industry.to_csv(processed/'industry_year.csv',index=False)
    frame.to_csv(processed/'firm_year.csv',index=False);sample.to_csv(processed/'model1_sample.csv',index=False)
    capacity.to_csv(processed/'model2_proposed_sample.csv',index=False);cohort.to_csv(processed/'corporate_cohort.csv',index=False)
    shares.to_csv(processed/'matched_manufacturing_shares.csv',index=False)
    results.to_csv(tables/'model1_results.csv',index=False);descriptives.to_csv(tables/'corporate_descriptives.csv',index=False)
    audit.to_csv(diagnostics/'model1_source_audit.csv',index=False);sensitivity.to_csv(diagnostics/'influential_firms.csv',index=False)
    from visualization import make_figures
    make_figures(history,cohort,shares,root,frame,sample,refresh_corporate=refresh_corporate)
    versions={name:importlib.metadata.version(name) for name in ['pandas','numpy','statsmodels','scipy','matplotlib','nbclient','nbformat','ipykernel']}
    inputs=sorted((root/'data/raw').rglob('*'))+sorted((root/'src').glob('*.py'))
    import nbformat
    nb=nbformat.read(root/'src/preliminary_analysis.ipynb',4)
    inputs+=[root/'data/metadata'/name for name in ['research_scope.json','corporate_eligibility.csv','grant_component_reconciliation.csv','grant_tax_exclusions.csv','original_pdf_pagination_reviews.csv','source_cache_index.csv']]
    hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs if p.is_file()}
    hashes['notebook_cell_sources']=hashlib.sha256(json.dumps([(c.cell_type,c.source) for c in nb.cells]).encode()).hexdigest()
    prior_path=diagnostics/'validation.json'
    prior=json.loads(prior_path.read_text()) if prior_path.exists() else {}
    kernel_record=prior.get('notebook',{'status':'PENDING_NEW_KERNEL'})
    if prior.get('input_sha256')!=hashes:
        kernel_record={'status':'PENDING_NEW_KERNEL','reason':'Inputs or source changed since the last successful kernel execution'}
    metadata=dict(model1=m1,model2=m2,versions=versions,input_sha256=hashes,
        source_input_references=len(audit),independent_pdf_page_input_references=int(audit.original_pdf_page_rechecked.sum()),numeric_source_checks_passed=bool(audit.numeric_reading_verified.all()),
        inference_method='Statsmodels OLS with firm/year dummies, CR1 firm clustering, use_correction=True, df_correction=True, use_t=True; inference df=G-1',
        notebook=kernel_record,data_cutoff='2026-12-12',analysis_updated='2026-12-18')
    (diagnostics/'validation.json').write_text(json.dumps(metadata,indent=2)+'\n')
    write_findings(root,results,sensitivity,metadata,history,shares,cohort,industry)
    return dict(model1=m1,model2=m2,results=results,descriptives=descriptives,sensitivity=sensitivity,cohort=cohort,shares=shares,history=history,firm_year=frame,industry=industry)


def execute_notebook(root=ROOT):
    import nbformat
    from nbclient import NotebookClient
    root=Path(root);path=root/'src/preliminary_analysis.ipynb';notebook=nbformat.read(path,4)
    for cell in notebook.cells:
        if cell.cell_type=='code':cell.outputs=[];cell.execution_count=None
    try:
        NotebookClient(notebook,timeout=240,startup_timeout=30,kernel_name='python3',resources={'metadata':{'path':str(root)}}).execute()
    except Exception as exc:
        validation_path=root/'outputs/diagnostics/validation.json'
        validation=json.loads(validation_path.read_text()) if validation_path.exists() else {}
        validation['notebook']=dict(status='BLOCKED',engine='Jupyter kernel via nbclient',error=f'{type(exc).__name__}: {exc}',separate_jupyter_kernel=False)
        validation_path.write_text(json.dumps(validation,indent=2)+'\n')
        raise
    notebook.metadata['execution_method']={'engine':'Fresh Jupyter kernel via nbclient','separate_jupyter_kernel':True}
    nbformat.write(notebook,path)
    validation_path=root/'outputs/diagnostics/validation.json';validation=json.loads(validation_path.read_text())
    validation['notebook']=dict(status='PASSED',engine='Fresh Jupyter kernel via nbclient',separate_jupyter_kernel=True,code_cells=sum(c.cell_type=='code' for c in notebook.cells),error_outputs=0)
    validation_path.write_text(json.dumps(validation,indent=2)+'\n')
    return validation['notebook']


def _execute_memory_kernel(root):
    """Run a real IPython kernel in the worker using its in-memory Jupyter channels."""
    import nbformat
    from ipykernel.inprocess.manager import InProcessKernelManager
    path=Path(root)/'src/preliminary_analysis.ipynb'
    notebook=nbformat.read(path,4)
    manager=InProcessKernelManager()
    manager.start_kernel()
    client=manager.client()
    client.start_channels()
    count=0
    try:
        for cell in notebook.cells:
            if cell.cell_type!='code':
                continue
            count+=1
            cell.outputs=[]
            cell.metadata.pop('execution',None)
            mid=client.execute(cell.source,allow_stdin=False,store_history=True)
            reply=client.get_shell_msg(timeout=240)
            content=reply['content']
            if reply['parent_header'].get('msg_id')!=mid or content['status']!='ok':
                raise RuntimeError(f'Notebook cell {count} failed: {content}')
            cell.execution_count=content['execution_count']
            while True:
                message=client.get_iopub_msg(timeout=30)
                if message['parent_header'].get('msg_id')!=mid:
                    continue
                kind=message['msg_type']
                if kind=='status' and message['content']['execution_state']=='idle':
                    break
                if kind in ('stream','display_data','execute_result','error'):
                    cell.outputs.append(nbformat.v4.output_from_msg(message))
            if cell.execution_count!=count or any(o.output_type=='error' for o in cell.outputs):
                raise RuntimeError(f'Unexpected execution state in cell {count}')
    finally:
        client.stop_channels()
        manager.shutdown_kernel()
    notebook.metadata['execution_method']=dict(engine='Jupyter InProcessKernel in a fresh Python worker',
        separate_worker=True,separate_jupyter_kernel=False,transport='in-memory',code_cells=count)
    nbformat.validate(notebook)
    nbformat.write(notebook,path)


def execute_fresh_process(root=ROOT):
    """Use a clean worker where the standard nbclient socket transport is unavailable."""
    from multiprocessing import get_context
    import nbformat
    worker=get_context('spawn').Process(target=_execute_memory_kernel,args=(root,))
    worker.start()
    worker.join()
    if worker.exitcode:
        raise RuntimeError('Jupyter in-memory worker failed')
    path=Path(root)/'outputs/diagnostics/validation.json'
    validation=json.loads(path.read_text())
    method=nbformat.read(Path(root)/'src/preliminary_analysis.ipynb',4).metadata.execution_method
    validation['fresh_process_execution']=dict(method,status='PASSED',error_outputs=0)
    path.write_text(json.dumps(validation,indent=2)+'\n')
    return validation['fresh_process_execution']


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);group=parser.add_mutually_exclusive_group()
    group.add_argument('--execute-notebook',action='store_true');group.add_argument('--execute-fresh-process',action='store_true')
    args=parser.parse_args()
    if args.execute_notebook:print(execute_notebook())
    elif args.execute_fresh_process:print(execute_fresh_process())
    else:
        result=run_analysis();print(result['results'].to_string(index=False))
