"""Focused preliminary analysis: one estimated model and one proposed model."""
from pathlib import Path
import argparse

import numpy as np
import pandas as pd
import statsmodels.api as sm

from cleaning import (ROOT, clean_firms, load_history,
    matched_production_shares, reviewed_mask, model_input_audit,
    build_industry_year, solar_exports, clean_operations, source_records)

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
    if not len(sample):return dict(N=0,firms=0,years=[],rank=0,residual_df=0,clusters=0)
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
        years=sorted(map(int,sample.fiscal_year.unique())),rank=rank,residual_df=len(sample)-rank,
        consecutive_outcome_pairs=sum(g['consecutive_pairs'] for g in firms),observations_by_firm=firms,
        within_firm_variation=variation,absorbed_covariates=absorbed,
        covariate_rank_after_FE=int(np.linalg.matrix_rank(residualized)),
        fixed_effects_absorb='Issuer-invariant attributes and common year shocks; they do not absorb issuer-specific changing demand, grant targeting or reverse causality.')


def fit_model1(sample,subsidy='sub_pct_lag'):
    x=design_matrix(sample,subsidy)
    if np.linalg.matrix_rank(x)!=x.shape[1] or len(sample)-x.shape[1]<=5:
        raise ValueError('Rank-deficient or saturated R&D design')
    if sample.firm_id.nunique()<2:raise ValueError('Clustered inference requires more than one firm')
    # CR1 covariance correction; Student-t reference uses G-1, not residual df.
    result=sm.OLS(sample.rdi_pct,x).fit(cov_type='cluster',
        cov_kwds={'groups':sample.firm_id,'use_correction':True,'df_correction':True},use_t=True)
    return result


def coefficient_table(result,sample,subsidy,specification):
    ci=result.conf_int();rows=[]
    for term in [subsidy,'size_ln_rmb_lag','lev_pct_lag']:
        rows.append(dict(specification=specification,term=term,coefficient=float(result.params[term]),
            cluster_se=float(result.bse[term]),ci95_low=float(ci.loc[term,0]),ci95_high=float(ci.loc[term,1]),
            p_value=float(result.pvalues[term]),N=int(result.nobs),firms=int(sample.firm_id.nunique()),
            actual_years=','.join(map(str,sorted(sample.fiscal_year.unique()))),
            design_rank=int(np.linalg.matrix_rank(result.model.exog)),residual_df=int(result.df_resid),
            inference_df=int(result.df_resid_inference),firm_FE=True,year_FE=True,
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


def run_analysis(root=ROOT):
    root=Path(root)
    processed=root/'data/processed';tables=root/'outputs/tables';figures=root/'outputs/figures'
    for folder in [processed,tables,figures]:folder.mkdir(parents=True,exist_ok=True)

    frame,_=clean_firms(root)
    history=load_history(root)
    industry=build_industry_year(history,root)
    exports=solar_exports(history)
    operations=clean_operations(root)
    sample=model_sample(frame,'rdi_pct')
    capacity=model_sample(frame,'mcg_pct')
    model1=sample_diagnostics(sample,'rdi_pct')
    model2=sample_diagnostics(capacity,'mcg_pct')
    if model1['N']<60 or model1['firms']<10 or model1['residual_df']<=5 or model1['covariate_rank_after_FE']!=3:
        raise ValueError('Preferred Model 1 sample/design screen fails; no regression table produced')

    audit=model_input_audit(sample,root)
    fit=fit_model1(sample)
    results=coefficient_table(fit,sample,'sub_pct_lag','Model 1: R&D investment')
    alternate,sensitivity=essential_robustness(sample)
    alternate['specification']='Model 1: R&D investment; grants/assets sensitivity'
    results=pd.concat([results,alternate],ignore_index=True)
    descriptives=corporate_descriptives(sample)
    cohort=historical_corporate_cohort(frame)
    shares=matched_production_shares(history,root)
    if results.empty or results.coefficient.isna().any():
        raise ValueError('Regression estimates are unavailable; no placeholder table will be written')

    # Only principal, reviewed datasets and analytical outputs are persistent.
    for path in processed.glob('*.csv'):path.unlink()
    frame.to_csv(processed/'firm_year.csv',index=False)
    industry.to_csv(processed/'industry_year.csv',index=False)
    source_records(root,'data/raw/manual/policy_events.csv','policy_event').to_csv(processed/'policy_events.csv',index=False)
    if not exports.empty:
        exports.to_csv(processed/'solar_exports.csv',index=False)
    for path in tables.glob('*.csv'):path.unlink()
    results.to_csv(tables/'regression_results.csv',index=False)
    descriptives.to_csv(tables/'descriptive_statistics.csv',index=False)

    # Regenerate only the figures affected by the historical-source cleanup.
    diagnostics=root/'outputs/diagnostics'
    if diagnostics.exists():
        import shutil
        shutil.rmtree(diagnostics)
    from visualization import policy_manufacturing,solar_deployment,technology_prices
    policy_manufacturing(history,root)
    solar_deployment(history,root)
    technology_prices(industry,root)
    return dict(model1=model1,model2=model2,results=results,descriptives=descriptives,
        sensitivity=sensitivity,cohort=cohort,shares=shares,history=history,
        industry_year=industry,solar_exports=exports,firm_year=frame,operations=operations,
        source_audit=audit,model1_sample=sample,model2_sample=capacity,
        source_input_references=len(audit),
        independently_page_checked=int(audit.original_pdf_page_rechecked.sum()))


def execute_notebook(root=ROOT):
    """Execute the main notebook in a new Jupyter kernel and save its outputs."""
    import nbformat
    from nbclient import NotebookClient
    root=Path(root);path=root/'src/preliminary_analysis.ipynb'
    notebook=nbformat.read(path,4)
    for cell in notebook.cells:
        if cell.cell_type=='code':
            cell.outputs=[]
            cell.execution_count=None
    NotebookClient(notebook,timeout=240,startup_timeout=30,kernel_name='python3',
        resources={'metadata':{'path':str(root)}}).execute()
    notebook.metadata['execution_method']={
        'engine':'Jupyter via nbclient','kernel':'fresh python3 kernel'}
    nbformat.validate(notebook)
    nbformat.write(notebook,path)
    return {'status':'PASSED','engine':'Jupyter via nbclient',
        'code_cells':sum(cell.cell_type=='code' for cell in notebook.cells)}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute-notebook',action='store_true')
    args=parser.parse_args()
    if args.execute_notebook:
        print(execute_notebook())
    else:
        result=run_analysis()
        print(result['results'].to_string(index=False))
