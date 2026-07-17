# Business Logic Specification

## Forecast Engine for Telecommunications Sales

**Document purpose:** Define the functional business rules used to estimate month-end telecommunications sales.  
**Intended audience:** BI Developers, Data Analysts, Analytics Engineers, and future maintainers of the Forecast Engine.

This is a business logic specification, not source-code documentation. It describes what the engine calculates, the decisions embodied in those calculations, and the business reason for each decision.

---

## 1. Business Objective

The Forecast Engine estimates the sales volume expected by the end of the current calendar month. It combines sales from completed days with expected production for each remaining operational date.

The forecast answers a forward-looking question:

> Given the production observed so far and the current operating calendar, where is sales volume expected to close at month-end?

The engine is not intended to explain why performance is above or below expectations. Causal performance analysis takes place after the forecast and should use operational KPIs such as attendance, contactability, conversion, talk time, database quality, rejection rates, staffing, and individual productivity.

```text
Closed-day sales + Expected production on remaining operational dates
                              =
                    Expected month-end sales
```

## 2. Forecast Philosophy

The forecast represents expected future production under current operating conditions. It is a deterministic operational forecast, not a machine-learning model and not a simple extrapolation of the accumulated total.

The governing philosophy is:

1. Use only completed days as actual production.
2. Give recent, current-month behavior the greatest influence.
3. Retain historical behavior to reduce sensitivity to short-term volatility.
4. Respect differences in productivity by weekday.
5. apply the operating calendar one date at a time.
6. Keep product forecasts independent so that product mix does not conceal materially different behavior.

A linear calculation such as `current total / elapsed days × days in month` is intentionally avoided. Such a calculation treats Sundays, holidays, Saturdays, and weekdays as equally productive and can include an incomplete current day. The engine instead models the operational opportunity remaining in the month.

## 3. Business Calendar

The projection calendar runs from the current date through the last calendar date of the current month, inclusive. Each date is assessed independently.

| Rule | Date classification | Operational weight | Business treatment | Why |
|---:|---|---:|---|---|
| BR-CAL-01 | Sunday | 0.000 | Excluded from projection | The operation does not produce on Sundays. |
| BR-CAL-02 | Configured holiday | 0.000 | Excluded from projection | A configured holiday is treated as a non-production date. |
| BR-CAL-03 | Saturday | 0.625 | Included with reduced projected production | Saturday provides five productive hours compared with eight on a full day: `5 / 8 = 0.625`. |
| BR-CAL-04 | Monday through Friday | 1.000 | Included at full weekday-specific productivity | These are full operational days. |

The currently configured non-operational holidays are 23, 28, and 29 July 2026. This is a maintained business calendar, not an automatically derived national-holiday calendar.

The number of remaining days is the count of eligible projection dates, not the count of calendar dates remaining.

### Calendar treatment of actual sales

Accumulated current-month sales are the sales recorded before today. They are not removed merely because their date is a Sunday or configured holiday. However, Sundays and configured holidays are excluded when counting operated days for the displayed simple daily average. This distinction preserves recorded sales while preventing non-operational dates from being counted as standard operated days.

## 4. Current-Day Rule

**BR-DAY-01 — The current day is never historical actual data.**

Only dates strictly earlier than today are treated as closed-day production. Current-day sales are excluded even if records already exist, because the business day is incomplete. Comparing partial production with full-day observations would depress the calculated weekday productivity and bias the closing forecast downward.

**BR-DAY-02 — The current day is projected when it is operational.**

The projection range starts today. If today is a weekday or Saturday and is not a configured holiday, it receives a full-day projection. If it is Sunday or a configured holiday, it is excluded.

This pairing makes the forecast internally consistent: today appears exactly once—either as a projected full operational opportunity or not at all when non-operational. It is never counted simultaneously as partial actual production and future production.

```text
Is date before today?
├── Yes → closed-day actual
└── No
    └── Is date today through month-end?
        ├── Sunday or configured holiday → excluded
        └── Operational date → projected
```

## 5. Weighted Productivity

Productivity is calculated separately for Monday, Tuesday, Wednesday, Thursday, Friday, and Saturday.

**BR-PROD-01 — Weekday-specific averages are used.**

For each weekday, the engine calculates:

- the mean daily sales for that weekday across the available historical window; and
- the mean daily sales for that weekday in the current month, using completed dates only.

The available history begins on 1 April 2026 and ends before the current date. Therefore, “historical” behavior includes all completed observations in that extraction window, including completed days in the current month.

**BR-PROD-02 — Current-month and historical weekday productivity are blended 70/30.**

When the current month has at least one completed observation for a weekday:

```text
Final weekday productivity
    = (0.70 × current-month weekday average)
    + (0.30 × historical weekday average)
```

The current month receives 70% because it best reflects current staffing, campaign conditions, sales mix, and execution. Historical behavior retains 30% to stabilize the result when the current month contains few observations or short-lived variation.

**BR-PROD-03 — Missing current-month weekdays fall back to history.**

If the current month has no completed observation for a given weekday, the historical weekday average is used without applying the 70/30 blend.

**BR-PROD-04 — Missing weekday history falls back to the current-month simple average.**

If no historical average exists for a weekday, the fallback is accumulated current-month sales divided by the number of operated dates. If current-month weekday data exists, that fallback participates as the 30% historical component.

Only dates present in the sales data contribute to weekday means. A date with no extracted sales row is not automatically inserted as a zero-production day.

## 6. Daily Forecast

**BR-FCST-01 — Remaining operational dates are forecast individually.**

The engine does not calculate `remaining days × one overall average`. Instead, every eligible date receives the final productivity associated with its weekday.

**BR-FCST-02 — Saturday receives an additional operating-hours adjustment.**

After Saturday's weekday-specific final productivity is selected, it is multiplied by `0.625`. This adjustment represents five productive hours rather than eight.

**BR-FCST-03 — Each daily projection is rounded to a whole sale before aggregation.**

Expected sales for each date are rounded individually. The remaining projection is the sum of those rounded daily values; therefore, it can differ slightly from rounding only once after summing unrounded expectations.

**BR-FCST-04 — The closing forecast is additive.**

```text
Remaining projection = Σ rounded projection for each eligible date

Month-end forecast = accumulated closed-day sales + remaining projection
```

The monthly panorama labels completed-date observations as `REAL` and future eligible dates as `PROYECTADO`.

## 7. Product Forecasting

The following products are explicitly forecast:

| Product | Forecast treatment | Business role |
|---|---|---|
| MIGRA PRE A POS | Independent forecast | Core campaign product |
| PORTABILIDAD | Independent forecast | Product with its own commercial target |
| MIGRA POS A POS | Independent forecast | Informational production |

**BR-PRD-01 — Product names are normalized before classification.** Leading and trailing spaces are removed and names are converted to uppercase. Classification then uses an exact match against the three defined product names.

**BR-PRD-02 — Each product is forecast independently.** Each product has its own accumulated sales, weekday averages, daily projections, and expected month-end close. This prevents the volume or weekday pattern of one product from distorting another.

**BR-PRD-03 — A consolidated forecast is calculated independently from all extracted sales.** It is not produced by adding the three product forecasts. This preserves a global view of the source data.

**BR-PRD-04 — Accumulated-product reconciliation is mandatory.** The accumulated sales for the three defined products must equal consolidated accumulated sales. If they do not reconcile—for example, because the source contains an unrecognized product category—the forecast process stops rather than publishing inconsistent results.

If no historical rows exist for a product, its accumulated sales and forecast are zero and no remaining daily projection is generated.

## 8. Targets

Targets are used for forecast-to-target reporting. They do not alter projected sales.

| Product | Target type | Target | Compliance calculation |
|---|---|---:|---|
| MIGRA PRE A POS | Operational | 600 | `forecast / 600 × 100` |
| MIGRA PRE A POS | Contractual | 900 | `forecast / 900 × 100` |
| PORTABILIDAD | Product | 90 | `forecast / 90 × 100` |
| MIGRA POS A POS | Informational only | None | Not calculated |

**BR-TGT-01 — Compliance is forward-looking.** Percentages compare the expected month-end forecast, not only accumulated actual sales, with the applicable target.

**BR-TGT-02 — Targets remain product-specific.** PORTABILIDAD does not contribute to MIGRA PRE A POS target compliance. MIGRA POS A POS has no target and does not contribute to the contractual target.

**BR-TGT-03 — Compliance percentages are rounded to two decimal places.** Values may exceed 100% when the forecast exceeds the target.

## 9. Reporting

All outputs present the same forecast result and are written to the `outputs` directory. Reporting formats do not recalculate business metrics.

| Output | Purpose | Principal content |
|---|---|---|
| Timestamped TXT | Auditable, portable operational record | Update time, product summaries, targets and compliance, consolidated metrics, and actual/projected monthly panoramas |
| Product PNG | Visual review of the core product | MIGRA PRE A POS actual and projected daily production, expected close, operational target, and contractual target |
| Global PNG | Consolidated visual review | Global actual and projected daily production and expected close |
| Executive PDF | Management-ready report | Core-product KPIs, target interpretation, product/global charts, and daily panorama tables |
| Global chart | Cross-product operational outlook | Consolidated actual-versus-projected trajectory through month-end |
| Product chart | Product-specific operational outlook | MIGRA PRE A POS actual-versus-projected trajectory through month-end |

Actual values are visually distinguished from projected values. The reports expose accumulated sales, remaining projection, forecast close, operated days, remaining operational days, and average daily production where applicable.

## 10. Architectural Principles

The business design separates data access, extraction, forecasting, and presentation so that changes in one responsibility do not silently alter another.

```text
SQL Server
    │
    ▼
database.py ── connection responsibility only
    │
    ▼
extractor.py ── source selection and extraction only
    │
    ▼
forecast.py ── business calculations and reconciliation
    │
    ▼
report.py ── presentation and file generation only
    │
    ├── TXT
    ├── Product PNG
    ├── Global PNG
    └── Executive PDF
```

| Responsibility | Business boundary |
|---|---|
| `database.py` | Establishes and closes the SQL Server connection; it does not select sales or calculate forecasts. |
| `extractor.py` | Retrieves source records and converts date fields; it does not decide forecast values. |
| `forecast.py` | Owns calendar rules, productivity calculations, product forecasts, targets, and reconciliation. |
| `report.py` | Formats previously calculated results as TXT, PNG, and PDF; it must not introduce business calculations. |

## 11. Design Decisions

| Decision | Rationale | Business consequence |
|---|---|---|
| Project the current day; do not use it as actual | Partial-day data is not comparable with closed days | Today is represented once as a full expected opportunity when operational |
| Blend current-month and historical productivity | Balances responsiveness with stability | The forecast reacts to current conditions without relying entirely on a small recent sample |
| Forecast by weekday and date | Operational opportunity varies across the calendar | Sundays and holidays contribute zero; Saturdays contribute less; weekdays retain distinct patterns |
| Forecast products independently | Products can have different volumes and behavior | Product mix cannot conceal product-specific trends or target risk |
| Calculate a separate consolidated view | Management also requires the total operating outlook | The global result remains traceable to all extracted sales and is reconciled to defined products |
| Separate reporting from calculation | Presentation changes should not change the forecast | All output formats share one calculation result |
| Round at daily level | Sales are reported as whole units | Published remaining production equals the visible daily projection rows |
| Produce an executive PDF | Decision-makers require a portable management artifact | KPIs, charts, interpretation, and daily detail are available in one report |
| Stop on product reconciliation failure | Silent category omissions would produce misleading reports | Source taxonomy issues must be resolved before publication |

## 12. Reusability

The forecasting approach can be reused for another telecommunications campaign or comparable short-cycle sales operation. The following business inputs normally change:

1. Database connection and credentials.
2. CRM sales source table and extraction fields.
3. Product taxonomy and exact product names.
4. Product targets and target roles.
5. Holiday and non-operational calendar.
6. Historical window, if a different period is required.

The underlying algorithm should normally remain unchanged: exclude incomplete actuals, calculate weekday productivity, blend recent and historical behavior, project operational dates individually, and add remaining projection to accumulated closed-day sales.

Before reuse, stakeholders must confirm that the same weekday structure, Saturday hours, operating-day definitions, and 70/30 weighting reflect the new operation.

## 13. Known Limitations

1. **Stable-condition assumption.** The engine assumes current operating conditions will remain broadly stable through month-end.
2. **No unexpected-event prediction.** Campaign changes, outages, staffing shocks, promotions, database exhaustion, regulatory events, and other exceptional conditions are not predicted unless reflected in observed productivity or the configured calendar.
3. **Short-term scope.** The method is designed for current-month operational forecasting, not long-range strategic planning.
4. **Manually maintained holidays.** Holidays are explicitly configured and can become incomplete or obsolete if not maintained.
5. **Fixed historical start date.** Available forecasting history begins on 1 April 2026 rather than using a configurable rolling window.
6. **Calendar-month selection.** Current-month records are selected by month number; the historical window should therefore not span the same month number in multiple years without revisiting this rule.
7. **Observed-row averages.** Missing source dates are not automatically treated as zero-production days, which can overstate productivity if missing rows actually represent operational zero-sales dates.
8. **Saturday adjustment.** Saturday's 0.625 factor is applied in addition to using a Saturday-specific observed average. If historical Saturday averages already fully reflect reduced hours, this may reduce the projection twice and should be reviewed with the business owner.
9. **No uncertainty range.** The result is a single-point estimate without confidence intervals or scenario bounds.
10. **Cold-start behavior.** A product with no history receives a zero forecast and no future projection.
11. **Exact product taxonomy.** New or misspelled product categories cause reconciliation failure rather than automatic mapping.
12. **Forecast, not diagnosis.** The engine does not attribute performance to operational drivers.

## 14. Future Improvements

| Improvement | Expected business value |
|---|---|
| Forecast confidence intervals | Communicate uncertainty rather than presenting only a point estimate |
| Automatic holiday detection with business overrides | Reduce calendar-maintenance risk while preserving operational exceptions |
| Forecast accuracy tracking | Measure bias and error by run date, horizon, weekday, and product |
| Alternative forecasting models | Benchmark the deterministic method against time-series, regression, and scenario models |
| Configurable historical window and weights | Adapt the engine to seasonality and changing campaign maturity |
| Explicit zero-production calendar | Distinguish true zero-sales days from missing data |
| Power BI integration | Publish governed forecasts alongside operational KPI analysis |
| Telegram automation | Distribute scheduled forecast summaries and threshold alerts |
| Event and staffing inputs | Reflect known future changes in capacity or commercial conditions |
| Data-quality monitoring | Detect missing dates, unknown products, late-arriving sales, and source anomalies before publication |

---

## Business Rule Summary

The engine's governing equation is:

```text
Expected month-end sales
    = sales recorded on dates before today
    + Σ expected sales for each eligible date from today to month-end
```

An eligible date is a non-holiday Monday through Saturday. Its expected sales are based on product-specific or consolidated weekday behavior, weighted toward the current month, with the Saturday operating-hours adjustment applied where relevant. Targets evaluate the resulting forecast but never influence it.
