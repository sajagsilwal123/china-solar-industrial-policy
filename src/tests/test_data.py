"""Protect source integrity, accounting boundaries and actual calendar lags."""
from pathlib import Path
from decimal import Decimal
import json
import sys
import unittest
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from acquisition import statement,read_source_text
from cleaning import (ROOT,normalize_value,calendar_lag,derive,clean_firms,load_history,
    historical_changes,historical_cagr,clean_operations,matched_production_shares,model_input_audit,history_baseline,industry_year)
from analysis import model_sample
from visualization import policy_positions


class DataIntegrity(unittest.TestCase):
    def test_units_and_invalid_values(self):
        self.assertEqual(normalize_value('501,445.07','RMB_10k','rd_total_rmb'),5014450700.)
        self.assertEqual(normalize_value('500','MW','module_capacity_gw'),.5)
        for value,unit,var in [('NaN','RMB','revenue_rmb'),('inf','RMB','revenue_rmb'),('-1','GW','module_capacity_gw'),('1','GW','revenue_rmb')]:
            with self.assertRaises(ValueError):normalize_value(value,unit,var)

    def test_calendar_lag_and_capacity_conventions(self):
        f=pd.DataFrame(dict(firm_id=['A']*3,fiscal_year=[2020,2022,2023],x=[1,2,3]))
        result=calendar_lag(f,['x']).set_index('fiscal_year')
        self.assertTrue(pd.isna(result.loc[2022,'x_lag']));self.assertEqual(result.loc[2023,'x_lag'],2)
        f=pd.DataFrame(dict(firm_id=['A']*2,fiscal_year=[2022,2023],revenue_rmb=[100.,0.],assets_rmb=[200.,200.],
            liabilities_rmb=[100.,100.],grant_income_rmb=[1.,1.],rd_total_rmb=[5.,5.],module_capacity_gw=[10.,20.],
            capacity_geography=['global']*2,capacity_definition=['year_end_reported_module_manufacturing_capacity']*2,
            grant_scope_reviewed=[True]*2,financial_scope_reviewed=[True]*2,capacity_scope_reviewed=[True]*2,
            preferred_sample_eligible=[True]*2,financial_basis=['same']*2))
        self.assertEqual(derive(f).loc[1,'mcg_pct'],100.)
        self.assertTrue(pd.isna(derive(f).loc[1,'rdi_pct']))
        f.loc[1,'capacity_definition']='annual_average'
        self.assertTrue(pd.isna(derive(f).loc[1,'mcg_pct']))

    def test_consolidated_not_parent(self):
        lines=['合并资产负债表','| 资产总计 | 100.00 | 90.00 |','母公司资产负债表','| 资产总计 | 40.00 | 30.00 |']
        result=statement(lines,'合并资产负债表','母公司资产负债表',{'assets':{'资产总计'}})
        self.assertEqual(result['assets']['values'],['100.00','90.00'])

    def test_source_breaks_bounds_and_cagr(self):
        d=pd.DataFrame(dict(series_id=['A']*4,variable=['output']*4,comparison_group=['old','old','old','new'],year=[2000,2002,2003,2004],point_value=[1.,2.,4.,10.]))
        result=historical_changes(d).set_index('year')
        self.assertTrue(pd.isna(result.loc[2002,'yoy_pct']));self.assertEqual(result.loc[2003,'yoy_pct'],100.)
        self.assertTrue(pd.isna(result.loc[2004,'yoy_pct']))
        fixture=pd.DataFrame(dict(year=[2000,2005],point_value=[1.,32.],comparison_group=['same','same']))
        self.assertAlmostEqual(historical_cagr(fixture,2000,2005)[0],100.)
        fixture.loc[1,'comparison_group']='different';self.assertIsNone(historical_cagr(fixture,2000,2005)[0])
        history=load_history(ROOT)
        self.assertGreaterEqual(len(history),223+52);self.assertTrue(history.loc[history.relation.eq('gt'),'yoy_pct'].isna().all())

    def test_accounting_totals_and_corrections(self):
        reconciliation=pd.read_csv(ROOT/'data/metadata/grant_component_reconciliation.csv',dtype=str,keep_default_na=False)
        for row in reconciliation.itertuples():
            if row.review_status!='RECONCILED':continue
            total=sum(Decimal(getattr(row,c) or '0') for c in ['component1_rmb','component2_rmb','component3_rmb'])-Decimal(row.tax_exclusion_rmb or '0')
            self.assertEqual(total,Decimal(row.recognized_total_rmb))
        raw=pd.read_csv(ROOT/'data/raw/manual/firm_observations.csv',dtype=str)
        def amount(fid,year,var='grant_income_rmb'):
            r=raw.loc[raw.firm_id.eq(fid)&raw.fiscal_year.eq(str(year))&raw.variable.eq(var)].iloc[0]
            return normalize_value(r.reported_value,r.reported_unit,var)
        self.assertEqual(amount('600732.SH',2023),463276979.91)
        self.assertEqual(amount('688223.SH',2023),1957701994.75)
        self.assertEqual(amount('688223.SH',2020),250970187.70)
        self.assertEqual(amount('688599.SH',2019),91230709.22)
        self.assertEqual(amount('688599.SH',2020),138179407.78)
        self.assertEqual(amount('002506.SZ',2020),18068428.56)
        self.assertEqual(amount('002506.SZ',2021),22255250.11)
        self.assertEqual(amount('300118.SZ',2021),109781590.41)
        self.assertEqual(amount('600537.SH',2020,'rd_total_rmb'),119489300.)

    def test_sample_scope_and_source_readings(self):
        frame,raw=clean_firms(ROOT);sample=model_sample(frame,'rdi_pct')
        self.assertEqual((len(raw),len(frame),len(sample),sample.firm_id.nunique()),(447,87,60,10))
        for fid,year in [('002506.SZ',2022),('300118.SZ',2022),('600537.SH',2022),('002459.SZ',2022),('601012.SH',2024),('600732.SH',2023)]:
            self.assertFalse((sample.firm_id.eq(fid)&sample.fiscal_year.eq(year)).any())
        audit=model_input_audit(sample,ROOT)
        self.assertEqual(len(audit),360);self.assertTrue(audit.numeric_reading_verified.all())
        self.assertLess(audit.original_pdf_page_rechecked.sum(),len(audit))
        self.assertIn('计入当期损益',read_source_text('jinko_ipo_audit_2021'))

    def test_manufacturing_ownership_and_self_use(self):
        op=clean_operations(ROOT)
        risen=op.loc[op.firm_id.eq('300118.SZ')&op.variable.eq('module_production_gw')].set_index('year')
        self.assertTrue(pd.isna(risen.loc[2023,'diagnostic_growth_pct']))
        jinko=op.loc[op.firm_id.eq('688223.SH')&op.variable.eq('module_own_production_gw')].set_index('year')
        self.assertAlmostEqual(jinko.loc[2022,'value_gw'],43.862)

    def test_matched_share_policy_dates_and_excluded_exports(self):
        shares=matched_production_shares(load_history(ROOT),ROOT)
        self.assertEqual(shares.year.tolist(),[2011,2012,2013,2015,2018,2019,2020,2021,2022,2024])
        self.assertTrue(np.allclose(shares.share_pct,100*shares.china_gw/shares.world_gw))
        p=policy_positions(ROOT).set_index('policy_id')
        self.assertEqual(len(p),11);self.assertEqual(p.loc['module_rebate_cut_2024','marker_date'],pd.Timestamp('2024-12-01'))
        self.assertEqual(p.loc['feed_in_tariff_2011','marker_date'],pd.Timestamp('2011-07-24'))
        failures=json.loads((ROOT/'data/metadata/access_failures.json').read_text())
        self.assertEqual(len(failures['rejected_downloads']),2)
        self.assertTrue(all(not r['complete'] and len(r['sha256'])==64 for r in failures['rejected_downloads']))
        self.assertFalse(list((ROOT/'data/raw').rglob('*_partial.csv')))

    def test_single_source_annual_baseline(self):
        history=load_history(ROOT);baseline=history_baseline(history,ROOT)
        self.assertFalse(baseline.duplicated(['variable','year']).any())
        grid=industry_year(history,ROOT).set_index('year')
        self.assertEqual(list(grid.index),list(range(2000,2026)))
        for region in ['china','global']:
            stock=f'{region}_solar_installed_capacity_gw';net=f'{region}_solar_net_additions_gw'
            self.assertTrue(grid[stock].notna().all())
            self.assertTrue(grid[stock+'_source_id'].eq('irenastat_2026_h2').all())
            self.assertTrue(pd.isna(grid.loc[2000,net]))
            np.testing.assert_allclose(grid[net],grid[stock].diff(),equal_nan=True)
        self.assertAlmostEqual(grid.loc[2025,'china_solar_installed_capacity_gw'],1200.3588)
        self.assertAlmostEqual(grid.loc[2025,'global_solar_installed_capacity_gw'],2388.37524)
        self.assertTrue(pd.isna(grid.loc[2000,'china_module_production_gw']))
        self.assertEqual(grid.china_module_production_gw.count(),25)
        self.assertEqual(grid.china_module_capacity_gw.count(),12)
        self.assertEqual(grid.module_price_cny_per_watt.count(),16)
        self.assertEqual(grid.loc[2022,'module_price_cny_per_watt'],1.9)
        self.assertEqual(grid.loc[2023,'module_price_cny_per_watt'],1.0)
        self.assertEqual(grid.loc[2023,'china_module_production_gw'],518.1)
        self.assertTrue(((history.source_id=='miit_2023')&(history.relation=='gt')).any())

    def test_commercial_actuals_preserved(self):
        f=pd.read_csv(ROOT/'data/raw/manual/technology_observations.csv')
        self.assertEqual(len(f),19);self.assertTrue(f.observation_status.eq('ACTUAL').all())
        for total in f.loc[f.metric.eq('commercial_cell_technology_share_pct')].groupby('year').value.sum():self.assertAlmostEqual(total,100.)


if __name__=='__main__':unittest.main()
