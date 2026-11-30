# CompanyScope 12- and 36-month ROI scenarios

**Status:** scenario model only. The manual-versus-CompanyScope benchmark is pending; no measured time saving, adoption, customer demand, revenue, or actual provider cost is available. Values below are explicit planning assumptions intended to make the workbook editable, not forecasts, customer quotes, or business results.

## Method

`Net annual labor value = annual research cases × net hours saved per case × €81.25/hour`.

The €81.25/hour is derived from the existing planning assumption of €650 per person-day divided by eight hours. It is an assumed delivery/labor proxy, not a verified lawyer salary or a billable-rate claim. “Net hours saved” means after CompanyScope human-review time and rework; measure it in the matched benchmark before using it as evidence.

`Net ROI = (labor value − implementation − recurring maintenance − platform/API estimate) / (implementation + recurring maintenance + platform/API estimate)`.

The one-off €32,500 implementation estimate comes from the existing 50-day cost proposal (POC closeout €3,250 + supervised pilot €9,750 + limited deployment €19,500). Recurring maintenance and platform figures use the existing low/medium/high annual planning estimates in [`cost_analysis.md`](cost_analysis.md). USD vendor amounts are converted using an **assumed editable rate of €0.90 per USD**, solely to combine scenario totals. The earlier cost file includes OpenRegister in its high scenario; this UK-only model excludes German OpenRegister usage. Actual quotes, invoices, procurement tiers, taxes, FX and contingency are not known.

## Scenario inputs and results

| Scenario | Cases/year (assumption) | Net hours saved/case (assumption) | Maintenance/year (assumption) | Platform/API/month (assumption, USD) | 12-month cost | 12-month labor value | 12-month net ROI | 36-month cost | 36-month labor value | 36-month net ROI |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Conservative | 120 | 0.25 | €1,300 | $98.64 | €34,865 | €2,438 | −93.0% | €39,596 | €7,313 | −81.5% |
| Base | 300 | 0.75 | €3,250 | $160.85 | €37,487 | €18,281 | −51.2% | €47,462 | €54,844 | 15.6% |
| Optimistic | 600 | 1.25 | €6,500 | $265.40 | €41,866 | €60,938 | 45.6% | €60,599 | €182,813 | 201.7% |

All rows include €32,500 one-time implementation. Platform/API is multiplied by 12 or 36 months and by the assumed EUR/USD rate; maintenance is multiplied by 1 or 3 years. Labor value assumes the same annual workload in each of the three years and constant savings/rates. There is no discounting, tax, working-capital timing, customer fee, pricing/revenue, price escalation, cost of capital, onboarding ramp, outage allowance or market-risk adjustment. Those omissions make this a simple sensitivity illustration only.

## Break-even interpretation

Under the base assumptions, break-even requires approximately **462 net saved hours in year one** (about **1.54 hours per each of 300 cases**) to cover the modeled year-one cost. Across three years and 900 assumed cases, it requires approximately **584 cumulative saved hours**, or **0.65 hours/case**, at the assumed €81.25/hour. This is arithmetic from assumptions, not a measured product threshold. If measured net savings are lower, the model should show the negative outcome rather than adjust the assumptions to force break-even.

## Replace assumptions after the benchmark

Update annual cases only from an explicitly stated workload scenario; replace the 0.25/0.75/1.25 hours with observed `manual duration − CompanyScope duration − incremental review/rework`; replace €81.25 with an agreed finance-approved labor-cost basis; replace deployment/platform/maintenance estimates with actual quotes or invoices; and reconcile research API charges with provider statements. Keep both the original scenario and revised inputs in the workbook/report for auditability.

## Interpretation boundary

Only two saved Tesco runs provide token usage. The cost figures for those runs are token-rate calculations, not provider-billed amounts, and no manual comparison is complete. This model does not show customer ROI, CompanyScope revenue, law-firm demand, willingness to pay, or a validated saving.
