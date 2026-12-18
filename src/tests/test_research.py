"""Integrity and econometric checks for the preliminary solar research."""
from decimal import Decimal
import json
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd
from scipy.stats import t

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from acquisition import statement, read_source_text
from analysis import model_sample, design_matrix, fit_model1, sample_diagnostics
from cleaning import (
    ROOT, normalize_value, calendar_lag, derive, clean_firms, load_history,
    historical_changes, historical_cagr, clean_operations,
    matched_production_shares, model_input_audit, provenance_records,
    build_industry_year, solar_exports,
)
from visualization import policy_positions


class ResearchIntegrity(unittest.TestCase):
    def test_missing_values_units_and_calendar_lags(self):
        self.assertEqual(normalize_value('501,445.07', 'RMB_10k', 'rd_total_rmb'), 5014450700.0)
        self.assertEqual(normalize_value('500', 'MW', 'module_capacity_gw'), .5)
        for value, unit, variable in [
            ('NaN', 'RMB', 'revenue_rmb'), ('inf', 'RMB', 'revenue_rmb'),
            ('-1', 'GW', 'module_capacity_gw'), ('1', 'GW', 'revenue_rmb'),
        ]:
            with self.assertRaises(ValueError):
                normalize_value(value, unit, variable)
        frame = pd.DataFrame(dict(firm_id=['A'] * 3, fiscal_year=[2020, 2022, 2023], x=[1, 2, 3]))
        result = calendar_lag(frame, ['x']).set_index('fiscal_year')
        self.assertTrue(pd.isna(result.loc[2022, 'x_lag']))
        self.assertEqual(result.loc[2023, 'x_lag'], 2)

    def test_capacity_growth_and_missing_denominators(self):
        frame = pd.DataFrame(dict(
            firm_id=['A'] * 2, fiscal_year=[2022, 2023], revenue_rmb=[100., 0.], assets_rmb=[200., 200.],
            liabilities_rmb=[100., 100.], grant_income_rmb=[1., 1.], rd_total_rmb=[5., 5.],
            module_capacity_gw=[10., 20.], capacity_geography=['global'] * 2,
            capacity_definition=['year_end_reported_module_manufacturing_capacity'] * 2,
            grant_scope_reviewed=[True] * 2, financial_scope_reviewed=[True] * 2,
            capacity_scope_reviewed=[True] * 2, preferred_sample_eligible=[True] * 2,
            financial_basis=['same'] * 2,
        ))
        clean = derive(frame)
        self.assertEqual(clean.loc[1, 'mcg_pct'], 100.)
        self.assertTrue(pd.isna(clean.loc[1, 'rdi_pct']))
        frame.loc[1, 'capacity_definition'] = 'annual_average'
        self.assertTrue(pd.isna(derive(frame).loc[1, 'mcg_pct']))

    def test_consolidated_statement_and_historical_comparability(self):
        lines = ['合并资产负债表', '| 资产总计 | 100.00 | 90.00 |', '母公司资产负债表', '| 资产总计 | 40.00 | 30.00 |']
        result = statement(lines, '合并资产负债表', '母公司资产负债表', {'assets': {'资产总计'}})
        self.assertEqual(result['assets']['values'], ['100.00', '90.00'])
        data = pd.DataFrame(dict(series_id=['A'] * 4, variable=['output'] * 4,
            comparison_group=['old', 'old', 'old', 'new'], year=[2000, 2002, 2003, 2004],
            point_value=[1., 2., 4., 10.]))
        changed = historical_changes(data).set_index('year')
        self.assertTrue(pd.isna(changed.loc[2002, 'yoy_pct']))
        self.assertEqual(changed.loc[2003, 'yoy_pct'], 100.)
        self.assertTrue(pd.isna(changed.loc[2004, 'yoy_pct']))
        endpoints = pd.DataFrame(dict(year=[2000, 2005], point_value=[1., 32.], comparison_group=['same', 'same']))
        self.assertAlmostEqual(historical_cagr(endpoints, 2000, 2005)[0], 100.)
        endpoints.loc[1, 'comparison_group'] = 'different'
        self.assertIsNone(historical_cagr(endpoints, 2000, 2005)[0])
        history = load_history(ROOT)
        self.assertEqual(len(history), 223)
        self.assertTrue(history.loc[history.relation.eq('gt'), 'yoy_pct'].isna().all())

    def test_grant_reconciliation_and_source_revisions(self):
        reconciliation = provenance_records(ROOT, 'grant_component_reconciliation').astype(str)
        self.assertEqual(len(reconciliation), 82)
        for row in reconciliation.itertuples():
            if row.review_status != 'RECONCILED':
                continue
            total = sum(Decimal(getattr(row, c) or '0') for c in
                ['component1_rmb', 'component2_rmb', 'component3_rmb']) - Decimal(row.tax_exclusion_rmb or '0')
            self.assertEqual(total, Decimal(row.recognized_total_rmb))
        raw = pd.read_csv(ROOT / 'data/raw/manual/firm_observations.csv', dtype=str)
        def amount(fid, year, variable='grant_income_rmb'):
            row = raw.loc[raw.firm_id.eq(fid) & raw.fiscal_year.eq(str(year)) & raw.variable.eq(variable)].iloc[0]
            return normalize_value(row.reported_value, row.reported_unit, variable)
        self.assertEqual(amount('600732.SH', 2023), 463276979.91)
        self.assertEqual(amount('688223.SH', 2023), 1957701994.75)
        self.assertEqual(amount('688223.SH', 2020), 250970187.70)
        self.assertEqual(amount('688599.SH', 2019), 91230709.22)
        self.assertEqual(amount('688599.SH', 2020), 138179407.78)
        self.assertEqual(amount('002506.SZ', 2020), 18068428.56)
        self.assertEqual(amount('002506.SZ', 2021), 22255250.11)
        self.assertEqual(amount('300118.SZ', 2021), 109781590.41)
        self.assertEqual(amount('600537.SH', 2020, 'rd_total_rmb'), 119489300.)

    def test_447_cells_sample_eligibility_and_audit(self):
        sources = pd.read_csv(ROOT / 'data/metadata/sources.csv', keep_default_na=False)
        self.assertEqual(len(sources), 126)
        self.assertEqual(sources.source_id.nunique(), 126)
        cells = provenance_records(ROOT, 'corporate_observation')
        self.assertEqual(len(cells), 447)
        frame, raw = clean_firms(ROOT)
        sample = model_sample(frame, 'rdi_pct')
        self.assertEqual((len(raw), len(frame), len(sample), sample.firm_id.nunique()), (447, 87, 60, 10))
        for fid, year in [('002506.SZ', 2022), ('300118.SZ', 2022), ('600537.SH', 2022),
                          ('002459.SZ', 2022), ('601012.SH', 2024), ('600732.SH', 2023)]:
            self.assertFalse((sample.firm_id.eq(fid) & sample.fiscal_year.eq(year)).any())
        audit = model_input_audit(sample, ROOT)
        self.assertEqual(len(audit), 360)
        self.assertTrue(audit.numeric_reading_verified.all())
        self.assertEqual(int(audit.original_pdf_page_rechecked.sum()), 21)
        self.assertIn('计入当期损益', read_source_text('jinko_ipo_audit_2021'))

    def test_manufacturing_operations_and_matched_shares(self):
        operations = clean_operations(ROOT)
        risen = operations.loc[operations.firm_id.eq('300118.SZ') & operations.variable.eq('module_production_gw')].set_index('year')
        self.assertTrue(pd.isna(risen.loc[2023, 'diagnostic_growth_pct']))
        jinko = operations.loc[operations.firm_id.eq('688223.SH') & operations.variable.eq('module_own_production_gw')].set_index('year')
        self.assertAlmostEqual(jinko.loc[2022, 'value_gw'], 43.862)
        shares = matched_production_shares(load_history(ROOT), ROOT)
        self.assertEqual(shares.year.tolist(), [2018, 2020, 2021, 2022, 2024])
        self.assertTrue(np.allclose(shares.share_pct, 100 * shares.china_gw / shares.world_gw))

    def test_policy_lower_bounds_technology_and_exports(self):
        policies = policy_positions(ROOT).set_index('policy_id')
        self.assertEqual(len(policies), 11)
        self.assertEqual(policies.loc['module_rebate_cut_2024', 'marker_date'], pd.Timestamp('2024-12-01'))
        self.assertEqual(policies.loc['feed_in_tariff_2011', 'marker_date'], pd.Timestamp('2011-07-24'))
        history = load_history(ROOT)
        production = history.loc[history.variable.eq('china_module_production_gw') & history.relation.eq('gt')]
        self.assertEqual(sorted(production.year.tolist()), [2014, 2023])
        self.assertTrue(production.point_value.isna().all())
        industry = build_industry_year(history, ROOT)
        exports = solar_exports(history)
        self.assertEqual(len(exports), 8)
        self.assertTrue(industry.loc[industry.observation_status.eq('ACTUAL')].shape[0] == 19)
        self.assertFalse(list((ROOT / 'data/raw').rglob('*_partial.csv')))
        payloads = [json.loads(value) for value in pd.read_csv(ROOT / 'data/metadata/cell_provenance.csv', keep_default_na=False)
                    .loc[lambda x: x.record_type.eq('access_failures'), 'evidence_json']]
        rejected = [item for item in payloads if isinstance(item, dict) and 'complete' in item]
        self.assertEqual(len(rejected), 2)
        self.assertTrue(all(not item['complete'] and len(item['sha256']) == 64 for item in rejected))

    def test_final_principal_outputs_and_notebook_sections(self):
        self.assertEqual(sorted(p.name for p in (ROOT / 'data/processed').glob('*.csv')),
            ['firm_year.csv', 'industry_year.csv', 'policy_events.csv', 'solar_exports.csv'])
        self.assertEqual(sorted(p.name for p in (ROOT / 'outputs/figures').glob('*.png')),
            ['01_policy_and_manufacturing.png', '02_subsidies_and_rd.png',
             '03_manufacturing_globalization.png', '04_solar_deployment.png',
             '05_technology_and_prices.png'])
        self.assertEqual(sorted(p.name for p in (ROOT / 'outputs/tables').glob('*.csv')),
            ['descriptive_statistics.csv', 'regression_results.csv'])
        notebook = json.loads((ROOT / 'src/preliminary_analysis.ipynb').read_text())
        section_headings = []
        for cell in notebook['cells']:
            if cell['cell_type'] != 'markdown':
                continue
            source = ''.join(cell['source']) if isinstance(cell['source'], list) else cell['source']
            section_headings.extend(line for line in source.splitlines() if line.startswith('## '))
        self.assertEqual(len(section_headings), 8)


class EconometricIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frame, _ = clean_firms(ROOT)
        cls.sample = model_sample(cls.frame, 'rdi_pct')
        cls.result = fit_model1(cls.sample)

    def test_twfe_equals_partialled_out_ols(self):
        x = design_matrix(self.sample).to_numpy()
        y = self.sample.rdi_pct.to_numpy()
        fixed_effects = x[:, [0, *range(4, x.shape[1])]]
        covariates = x[:, 1:4]
        residual = lambda values: values - fixed_effects @ np.linalg.lstsq(fixed_effects, values, rcond=None)[0]
        independent = np.linalg.lstsq(residual(covariates), residual(y), rcond=None)[0]
        self.assertTrue(np.allclose(independent, self.result.params.iloc[1:4], atol=1e-9))
        self.assertEqual((len(self.sample), np.linalg.matrix_rank(x), self.result.df_resid,
                          self.result.df_resid_inference), (60, 22, 38, 9))

    def test_cluster_covariance_and_t_reference(self):
        x = design_matrix(self.sample).to_numpy()
        errors = self.result.resid.to_numpy()
        n, k = x.shape
        groups = self.sample.firm_id.to_numpy()
        firms = len(set(groups))
        bread = np.linalg.inv(x.T @ x)
        meat = np.zeros((k, k))
        for firm in set(groups):
            score = x[groups == firm].T @ errors[groups == firm]
            meat += np.outer(score, score)
        independent = (firms / (firms - 1)) * ((n - 1) / (n - k)) * bread @ meat @ bread
        self.assertTrue(np.allclose(independent, self.result.cov_params(), atol=1e-8, rtol=1e-7))
        beta = self.result.params['sub_pct_lag']
        se = self.result.bse['sub_pct_lag']
        self.assertAlmostEqual(self.result.pvalues['sub_pct_lag'], 2 * t.sf(abs(beta / se), firms - 1), places=10)

    def test_model_feasibility_and_no_model2_estimate(self):
        capacity = model_sample(self.frame, 'mcg_pct')
        diagnostic = sample_diagnostics(capacity, 'mcg_pct')
        self.assertEqual((diagnostic['N'], diagnostic['firms'], diagnostic['residual_df']), (13, 2, 0))
        self.assertFalse((ROOT / 'outputs/tables/model2_results.csv').exists())


if __name__ == '__main__':
    unittest.main()
