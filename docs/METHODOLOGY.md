# Hypotheses, variables and empirical strategy

## Research question and hypotheses

**H1:** Greater government support is associated with greater subsequent R&D investment intensity among eligible solar-module manufacturers. Grants may relax financing constraints and share process-development risk; targeted support or relabeling can produce a different observed association.

**H2:** Greater government support is associated with subsequent expansion of module manufacturing capacity. Support may lower investment costs and enable scale economies, while misallocation can produce excess capacity.

The mechanism is policy support → financing, risk and demand incentives → R&D inputs and productive-capacity investment → technological upgrading and market outcomes. Recognized grants capture one support channel. R&D is an input; manufacturing capacity, output, shipments, exports and installed solar capacity are distinct measures.

## Historical analysis

The annual search horizon is 2000–2025. Figure 1 shows selected annual China module output, policy milestones and installed PV capacity. Selected values and alternatives are recorded in `data/metadata/research_scope.json` and the local source evidence. Policy timing is descriptive and supplies no counterfactual.

The IRENASTAT country extract supplies China PV capacity and a sum of reported country/area observations for 2000–2025. Missing entries are excluded from the sum, so it may be incomplete and should not be treated as an official world total. Differences between years can reflect changes in reporting coverage. Annual net additions are stock differences, not gross installations.

Figure 3 uses matched source-year China/world output pairs and one typical standard crystalline-silicon module price per year for 2010–2025. Prices are nominal RMB/W; tax basis and quote timing are not established.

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
