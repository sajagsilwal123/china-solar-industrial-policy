# Hypotheses, variables and empirical strategy

## Research question and hypotheses

**H1:** Greater government support is associated with greater subsequent R&D investment intensity among eligible solar-module manufacturers. Grants may relax financing constraints and share process-development risk; targeted support or relabeling can produce a different observed association.

**H2:** Greater government support is associated with subsequent expansion of module manufacturing capacity. Support may lower investment costs and enable scale economies, while misallocation can produce excess capacity.

The mechanism is policy support → financing, risk and demand incentives → R&D inputs and productive-capacity investment → technological upgrading and market outcomes. Recognized grants capture one support channel. R&D is an input; manufacturing capacity, output, shipments, exports and installed solar capacity are distinct measures.

## Historical analysis

The annual search horizon is 2000–2025; missing years are not filled. Figure 1 plots one preferred annual China module-output observation alongside the policy registry. It distinguishes reported values, approximate values and lower bounds. A lower bound is plotted at its threshold and labelled with “>”; it is not an exact observation. Dagger markers identify unresolved source/vintage differences in 2024–2025; a double dagger identifies a 2018 table/prose conflict. Policy markers use a verified effective date where available and an issue date otherwise. Chronology is descriptive and supplies no counterfactual.

Figure 4 uses IRENA PV capacity only. China uses the IRENASTAT country series for 2000–2025; global PV uses IRENA's 2016 edition through 2015 and its 2026 edition from 2016 through 2025. The global series therefore begins in 2006, the earliest retained IRENA global PV observation. IRENA's regional “Solar energy” aggregate combines PV and solar thermal, and missing country records are not treated as zero. Annual net additions are differences between consecutive annual installed-capacity observations, not gross installations.

Figure 5 uses one preferred typical-price observation per year for standard crystalline-silicon modules, 2010–2025. Prices are nominal RMB/W. The source tables do not state a consistent tax basis; no inflation adjustment or currency conversion is applied.

## Corporate variables and sample

Let (G_{it}) be government grants recognized in profit or loss, including reviewed recognized cost/finance offsets and asset-cost releases. Exclude cash receipts, unamortized balances, statutory tax credits/refunds and withholding fees. Use issuer-reported total R&D investment rather than substituting the narrower statement R&D expense.

- (SUB_{it}=100G_{it}/Revenue_{it})
- (RDI_{it}=100R&D_{it}/Revenue_{it})
- (SIZE_{it}=ln(Assets_{it})), with RMB-denominated assets
- (LEV_{it}=100Liabilities_{it}/Assets_{it})
- (MCG_{it}=100(C_{it}/C_{i,t-1}-1)), where (C) is achieved year-end annual module-manufacturing capacity

Use calendar-year lags. Missing years never become adjacent lags. Capacity growth requires the same issuer, geography, year-end definition and reviewed scope in both years. Average, planned and lower-bound capacity are not treated as year-end capacity. Listed-company financials are globally consolidated; national production follows the source’s geographic definition. Accounting-basis breaks are screened out.

## Model 1 — estimated preliminary association

[
RDI_{it}=\alpha_i+\lambda_t+\beta SUB_{i,t-1}+\gamma SIZE_{i,t-1}+\theta LEV_{i,t-1}+\varepsilon_{it}.
]

The preferred complete-case sample has 60 observations from ten firms in 2016–2025. Estimate by OLS with firm and year indicators, firm-clustered CR1 covariance and a Student-(t) reference with (G-1=9) degrees of freedom. The design rank is 22 and residual degrees of freedom are 38. Ten-cluster inference is fragile; fixed effects and a lag do not establish causality.

The two specified sensitivity checks are grants scaled by prior-year assets on the same cases and leave-one-firm-out fits. They are diagnostics, not alternative preferred samples.

## Model 2 — proposed, not estimated

[
MCG_{it}=\mu_i+\tau_t+\phi SUB_{i,t-1}+\eta SIZE_{i,t-1}+\kappa LEV_{i,t-1}+u_{it}.
]

The available sample has 13 observations across two firms, design rank 13 and zero residual degrees of freedom. Retain this as a proposed specification; do not report coefficients or replace capacity with output or shipments.

## Reproducible outputs

The notebook computes model-specific complete cases, within-firm variation, design rank, residual degrees of freedom and sample eligibility in memory. The persistent analytical outputs are descriptive statistics and the valid Model 1 regression table. Figures use source-qualified annual observations and do not interpolate unsupported years or definitions.
