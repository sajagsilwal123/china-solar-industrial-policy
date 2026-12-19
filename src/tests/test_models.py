"""Numerical and eligibility checks for both approved specifications."""
from pathlib import Path
import sys
import unittest
import numpy as np
import pandas as pd
from scipy.stats import t

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cleaning import ROOT,clean_firms,derive,reviewed_mask
from analysis import model_sample,design_matrix,fit_model1,fit_model2,sample_diagnostics,within_r2,COVARS


class Estimation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frame,_=clean_firms(ROOT);cls.sample=model_sample(cls.frame,'rdi_pct');cls.result=fit_model1(cls.sample)

    def test_twfe_equals_partialled_out_ols(self):
        sample=self.sample;x=design_matrix(sample).to_numpy();y=sample.rdi_pct.to_numpy()
        fe=x[:,[0,*range(4,x.shape[1])]];z=x[:,1:4]
        residual=lambda a:a-fe@np.linalg.lstsq(fe,a,rcond=None)[0]
        independent=np.linalg.lstsq(residual(z),residual(y),rcond=None)[0]
        self.assertTrue(np.allclose(independent,self.result.params.iloc[1:4],atol=1e-9))
        self.assertEqual((len(sample),np.linalg.matrix_rank(x),self.result.df_resid,self.result.df_resid_inference),(60,22,38,9))

    def test_cluster_covariance_and_t_reference(self):
        x=design_matrix(self.sample).to_numpy();e=self.result.resid.to_numpy();n,k=x.shape;groups=self.sample.firm_id.to_numpy();g=len(set(groups))
        bread=np.linalg.inv(x.T@x);meat=np.zeros((k,k))
        for firm in set(groups):
            score=x[groups==firm].T@e[groups==firm];meat+=np.outer(score,score)
        independent=(g/(g-1))*((n-1)/(n-k))*bread@meat@bread
        self.assertTrue(np.allclose(independent,self.result.cov_params(),atol=1e-8,rtol=1e-7))
        beta=self.result.params['sub_pct_lag'];se=self.result.bse['sub_pct_lag']
        self.assertAlmostEqual(self.result.pvalues['sub_pct_lag'],2*t.sf(abs(beta/se),g-1),places=10)

    def test_within_r2_uses_both_effects(self):
        x=design_matrix(self.sample).to_numpy()
        effects=np.delete(x,[1,2,3],axis=1)
        y=self.sample.rdi_pct.to_numpy()
        centered=(np.eye(len(y))-effects@np.linalg.pinv(effects))@y
        fitted=(np.eye(len(y))-effects@np.linalg.pinv(effects))@self.result.fittedvalues
        self.assertAlmostEqual(within_r2(self.result),1-np.sum((centered-fitted)**2)/(centered@centered),places=10)

    def test_capacity_screen_rejects_actual_sample(self):
        m2=model_sample(self.frame,'mcg_pct');diagnostic=sample_diagnostics(m2,'mcg_pct')
        self.assertEqual((diagnostic['N'],diagnostic['firms'],diagnostic['residual_df']),(13,2,0))
        pool=self.frame.loc[reviewed_mask(self.frame)&self.frame[COVARS].notna().all(axis=1)]
        self.assertEqual((len(pool),sum(~pool.capacity_pair_comparable)),(60,47))
        with self.assertRaisesRegex(ValueError,'residual degrees'):
            fit_model2(m2)
        self.assertFalse((ROOT/'outputs/tables/model2_results.csv').exists())

    def test_capacity_solver_on_synthetic_panel_only(self):
        # Isolated numerical fixture. No observations are written to the research data.
        rng=np.random.default_rng(719)
        n=10*8
        f=pd.DataFrame(dict(firm_id=np.repeat(np.arange(10),8),
            fiscal_year=np.tile(np.arange(2018,2026),10),firm_name='test',
            assets_rmb=rng.uniform(100,200,n),liabilities_rmb=rng.uniform(30,60,n),
            grant_income_rmb=rng.uniform(0,4,n),revenue_rmb=100.,rd_total_rmb=4.,
            module_capacity_gw=rng.uniform(9,12,n),capacity_geography='global',
            capacity_definition='year_end_annual_nameplate_modules',
            grant_scope_reviewed=True,financial_scope_reviewed=True,capacity_scope_reviewed=True,
            preferred_sample_eligible=True,is_outcome_window=True,financial_basis='same'))
        sample=model_sample(derive(f),'mcg_pct')
        fit=fit_model2(sample)
        demean=lambda v: v-v.groupby(sample.firm_id).transform('mean')-v.groupby(sample.fiscal_year).transform('mean')+v.mean()
        slopes=np.linalg.lstsq(demean(sample[COVARS]),demean(sample.mcg_pct),rcond=None)[0]
        np.testing.assert_allclose(fit.params[COVARS],slopes,rtol=1e-9)
        self.assertEqual((fit.nobs,fit.df_resid_inference),(70,9))
        self.assertTrue(np.isfinite(fit.bse[COVARS]).all())
        with self.assertRaisesRegex(ValueError,'inconsistent capacity'):
            fit_model2(sample.assign(mcg_pct=sample.mcg_pct+1))
        with self.assertRaisesRegex(ValueError,'unidentified|rank-deficient'):
            fit_model2(sample.assign(sub_pct_lag=1.))


if __name__=='__main__':unittest.main()
