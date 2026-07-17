# Forecast Engine Replication Guide

## How to Adapt the Forecasting Engine to a New Sales Campaign

**Audience:** Data Analysts, BI Developers, Analytics Engineers, future maintainers, and developers adapting the engine to another campaign.

**Purpose:** Provide a controlled, repeatable procedure for replicating the existing Forecast Engine while preserving its architecture and established business logic.

---

## 1. Scope

This guide applies when creating a separate Forecast Engine implementation for another sales campaign. The objective is adaptation, not redesign.

The replicated project should reuse:

- The modular separation of database access, extraction, calculation, and reporting.
- The rule that excludes the current day from actuals but projects it when operational.
- The business-calendar evaluation of each remaining date.
- Weighted current-month and historical productivity.
- Day-by-day projection rather than linear extrapolation.
- Independent product-level forecasting.
- TXT operational output.
- PNG product and global charts.
- The executive PDF report.

The central algorithm should not be rewritten unless the new campaign has materially different business behavior. Examples include a seven-day operation, intraday forecasting, non-sales units, strong seasonality requiring another model, or capacity explicitly determined by future staffing.

## 2. What Must Remain Unchanged

The following controls should normally remain intact:

| Control | Required behavior | Reason |
|---|---|---|
| Responsibility separation | Extraction, forecast calculation, and reporting remain separate | Limits unintended effects and makes validation traceable |
| Current-day rule | Today is excluded from actuals and included as projected when operational | Prevents partial-day bias without losing today's opportunity |
| Sunday rule | Sundays are excluded unless the new campaign explicitly operates on Sundays | Preserves the approved operating calendar |
| Holiday rule | Configured non-working holidays are excluded | Prevents production from being assigned to closed dates |
| Projection method | Remaining dates are forecast one by one | Preserves weekday-specific productivity and calendar effects |
| Product method | Products are forecast independently | Prevents one product's behavior from distorting another |
| Reporting boundary | `report.py` presents calculated results only | Avoids conflicting calculations across outputs |
| Entry point | `main.py` starts the end-to-end workflow | Maintains one predictable execution path |
| Output lineage | TXT, PNG, and PDF are generated from the forecast result | Ensures all artifacts report the same calculation |

Unnecessary changes increase implementation risk by widening the validation scope, breaking compatibility between modules, and making discrepancies harder to isolate. A replication should favor configuration and mapping changes over structural changes.

## 3. What Usually Changes

| Configurable element | Purpose | Typical file | Required validation |
|---|---|---|---|
| Database server | Identifies the data host | `.env`, read by `config.py` | Connection succeeds without exposing credentials |
| Database name | Selects the source database | `.env`, read by `config.py` | Expected database is returned by a connection test |
| Source table | Identifies campaign sales records | `config.py`, `extractor.py` | Approved object exists and row counts are plausible |
| Date field | Defines the business sales date | `extractor.py` | Converts to a valid date; null and range checks pass |
| Sales quantity field | Defines units sold | `extractor.py` | Totals reconcile with the source; values are nonnegative |
| Customer identifier | Supports traceability and quality checks | `extractor.py` | Null rate and expected uniqueness are understood |
| Advisor identifier | Attributes sales to an advisor | `extractor.py` | Values map to the campaign population |
| Campaign filter | Restricts data to the intended campaign | `config.py`, `extractor.py` | Filtered totals match an independently run SQL query |
| Product field | Classifies sales into forecast groups | `extractor.py` | Nulls and distinct values are reviewed |
| Product names | Define exact normalized forecast categories | `forecast.py` or campaign configuration | Every source value is mapped or explicitly excluded |
| Targets | Enable forecast-to-target comparisons | Prefer `config.py`; consumed by `forecast.py` | Approved values, target types, and percentages are verified |
| Working days | Define operational dates | Prefer `config.py`; consumed by `forecast.py` | Calendar matches the operating schedule |
| Saturday weight | Adjusts reduced Saturday capacity | Prefer `config.py`; consumed by `forecast.py` | Weight equals approved productive-hour ratio |
| Holiday calendar | Defines non-production dates | Prefer `config.py`; consumed by `forecast.py` | Dates are complete, year-specific, and approved |
| Output names | Prevent artifact confusion | Prefer `config.py`; consumed by `report.py` | All files are written to the intended output directory |
| Report titles | Identify the campaign and products | `report.py` | TXT, PNG, and PDF contain the correct names |

The current reference implementation may keep some items, such as targets, holidays, and output names, close to their consuming logic. During replication, move them into configuration only if that change is explicitly scoped and validated; do not combine a configuration refactor with unrelated algorithm changes.

## 4. Pre-Implementation Checklist

Do not modify the project until the following information has been supplied and approved:

- [ ] 1. Campaign name.
- [ ] 2. Source table or approved source view.
- [ ] 3. Business date column.
- [ ] 4. Unique sales or transaction identifier.
- [ ] 5. Product column, if applicable.
- [ ] 6. Exact product values and required normalization.
- [ ] 7. Operational target.
- [ ] 8. Contractual target.
- [ ] 9. Working schedule by weekday.
- [ ] 10. Productive Saturday hours and standard weekday hours.
- [ ] 11. Sunday operating rule.
- [ ] 12. Holiday and exceptional-date calendar.
- [ ] 13. Approved historical data range.
- [ ] 14. Required outputs: TXT, product PNG, global PNG, and/or PDF.
- [ ] 15. Required forecast level: product, global, or both.

Also confirm the owner who can resolve data-quality questions and approve target and calendar definitions.

## 5. Database Validation

Validate the source in SQL before development. Replace placeholders with approved identifiers through the normal database tooling. Do not place credentials in queries, source files, screenshots, or documentation.

### 5.1 Minimum and maximum date

```sql
SELECT
    MIN(<DATE_COLUMN>) AS minimum_date,
    MAX(<DATE_COLUMN>) AS maximum_date
FROM <SALES_TABLE>;
```

Confirm that the data covers the approved historical window and contains recent records.

### 5.2 Total sales

Use `COUNT(*)` when one row represents one sale. Use `SUM(<SALES_QUANTITY_COLUMN>)` when the source stores quantities.

```sql
SELECT
    COUNT(*) AS total_sales
FROM <SALES_TABLE>
WHERE <DATE_COLUMN> >= <START_DATE>
  AND <DATE_COLUMN> < <END_DATE_EXCLUSIVE>;
```

### 5.3 Sales by month

```sql
SELECT
    YEAR(<DATE_COLUMN>) AS sales_year,
    MONTH(<DATE_COLUMN>) AS sales_month,
    COUNT(*) AS total_sales
FROM <SALES_TABLE>
GROUP BY YEAR(<DATE_COLUMN>), MONTH(<DATE_COLUMN>)
ORDER BY sales_year, sales_month;
```

### 5.4 Sales by day

```sql
SELECT
    CAST(<DATE_COLUMN> AS date) AS sales_date,
    COUNT(*) AS total_sales
FROM <SALES_TABLE>
GROUP BY CAST(<DATE_COLUMN> AS date)
ORDER BY sales_date;
```

Review missing dates, unexpected weekend production, and abnormal spikes or zeros.

### 5.5 Distinct product values

```sql
SELECT DISTINCT
    <PRODUCT_COLUMN>
FROM <SALES_TABLE>
ORDER BY <PRODUCT_COLUMN>;
```

Review whitespace, case differences, nulls, spelling variants, and obsolete categories before defining mappings.

### 5.6 Sales by product

```sql
SELECT
    <PRODUCT_COLUMN> AS product,
    COUNT(*) AS total_sales
FROM <SALES_TABLE>
GROUP BY <PRODUCT_COLUMN>
ORDER BY total_sales DESC;
```

### 5.7 Null date records

```sql
SELECT
    COUNT(*) AS null_date_records
FROM <SALES_TABLE>
WHERE <DATE_COLUMN> IS NULL;
```

### 5.8 Duplicate transaction identifiers

```sql
SELECT
    <SALES_ID>,
    COUNT(*) AS occurrences
FROM <SALES_TABLE>
GROUP BY <SALES_ID>
HAVING COUNT(*) > 1
ORDER BY occurrences DESC;
```

Determine whether duplicates are data errors, legitimate line items, or status-history records before deciding how to count sales.

### 5.9 Missing customer identifiers

```sql
SELECT
    COUNT(*) AS missing_customer_identifiers
FROM <SALES_TABLE>
WHERE <CUSTOMER_ID> IS NULL
   OR LTRIM(RTRIM(CAST(<CUSTOMER_ID> AS varchar(255)))) = '';
```

Record the result of every query and obtain business approval for any counting assumptions.

## 6. Project Copy Strategy

1. Copy the current stable project to a separate location.
2. Rename the root folder for the new campaign.
3. Create a new virtual environment inside the copied project.
4. Retain the existing `requirements.txt` as the initial dependency baseline.
5. Create a new `.env` from `.env.example`; never copy production secrets.
6. Remove copied report artifacts from `outputs` in the new project only.
7. Preserve the `src` architecture and `main.py` entry point.
8. Change one file at a time in the recommended sequence.
9. Run the relevant validation after every change.

Generic environment setup:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

The original project must remain unchanged and available as the stable reference implementation. Never experiment directly in the reference copy.

## 7. File-by-File Adaptation

### `src/config.py`

Expected campaign-specific settings include environment-variable names, source-table configuration, campaign filters, targets, holidays, calendar parameters, output names, and report labels. If configuration is moved here from another module, preserve the existing defaults and validate each consumer.

Do not store passwords, tokens, or private connection strings in this file.

### `src/database.py`

This file should normally remain unchanged. Connection values should continue to come from configuration. Modify the connection implementation only when the new data platform, driver, authentication method, or security requirements differ.

### `src/extractor.py`

Adapt the source table, selected columns, campaign filters, counting rule, and source-to-standard-schema mappings. Normalize source values here so downstream forecasting receives a stable contract.

Validation must prove that extracted row counts, date ranges, and sales totals match the independent SQL checks.

### `src/forecast.py`

Adapt product configuration, campaign targets, and the working calendar only when campaign rules differ. Preserve the shared product calculation, current-day treatment, weighted weekday productivity, daily projection, rounding, reconciliation, and result structure.

Avoid copying calculation logic into separate product branches. A single shared calculation path prevents product-specific drift.

### `src/report.py`

Update campaign titles, output file names, KPI labels, PDF headings, target text, and product-specific sections. Keep this module presentation-only: it should read values from the forecast result rather than derive new targets or forecasts.

### `main.py`

This should normally remain unchanged. It must continue to invoke the complete reporting workflow through one entry point.

### `requirements.txt`

Keep the dependency set unchanged unless a newly approved output or integration requires another package. Any new dependency must be version-compatible, documented, and validated in a clean virtual environment.

## 8. Standardized Data Contract

`extractor.py` should transform campaign-specific source data into the following normalized columns:

| Column | Meaning | Recommended type | Requirement |
|---|---|---|---|
| `FECHA` | Business sales date | Date/datetime | Required; valid and normalized |
| `FECMES` | Source or derived year-month period | String/date | Retain when supplied or required for auditing |
| `Q_VENTA` | Sales quantity | Numeric | Required; nonnegative |
| `DNI_CLIENTE` | Customer identifier | String | Recommended for traceability and quality checks |
| `CODIGO_USUARIO` | Advisor identifier | String | Recommended for operational traceability |
| `tipo_venta` | Normalized product category | String | Required for the reusable product forecast path |

A campaign without product categories should assign one normalized value to every valid sale:

```text
GENERAL
```

The extraction layer owns source-specific renaming, casting, trimming, case normalization, and default product assignment. The forecast layer should not need to know the source table's original column names.

## 9. Product Configuration

### 9.1 Single-product campaign

Use one product such as `GENERAL`. Assign the applicable operational and/or contractual targets to it. It contributes fully to the main campaign target and normally appears in the executive PDF.

### 9.2 Multiple products with independent targets

Define each product separately with its own target and independent compliance calculation. The global forecast may show total production, but no product should be evaluated against another product's target.

### 9.3 Core product plus informational products

Mark one product as the core target-bearing product. Informational products are forecast and reported but do not contribute to the core target. The executive PDF may emphasize the core product while retaining a global view.

Generic conceptual configuration:

```text
PRODUCTS = {
    "CORE PRODUCT": {
        "operational_target": <VALUE>,
        "contractual_target": <VALUE>,
        "contributes_to_main_target": true,
        "include_in_executive_pdf": true
    },
    "SECONDARY PRODUCT": {
        "target": <VALUE>,
        "contributes_to_main_target": false,
        "include_in_executive_pdf": false
    },
    "INFORMATIONAL PRODUCT": {
        "target": null,
        "contributes_to_main_target": false,
        "include_in_executive_pdf": false
    }
}
```

Every extracted product value must map to exactly one configured category or be explicitly rejected. Product accumulated totals must reconcile with the global accumulated total.

## 10. Business Calendar Configuration

Confirm the operating calendar with the campaign owner before changing forecast logic.

1. Define full working weekdays.
2. Confirm whether Sundays are non-operational.
3. Confirm whether Saturdays operate and for how many productive hours.
4. Calculate the Saturday weight.
5. Enter campaign-specific holidays.
6. Define exceptional working days, including working Sundays or holidays.

```text
Saturday weight = productive Saturday hours / standard weekday hours
```

The reference campaign uses:

```text
5 / 8 = 0.625
```

This is an example, not a universal setting. Recalculate and approve the weight for every campaign. If the historical Saturday average already represents reduced hours, assess whether an additional weight would double-count the reduction.

Exceptional working days require an explicit precedence rule. For example, a configured working Sunday must override the normal Sunday exclusion. Document and test that precedence rather than relying on an implicit ordering of conditions.

## 11. Forecast Validation

The adapted forecast is not acceptable until all mandatory checks pass.

- [ ] Accumulated sales equal independently validated source sales before the current date.
- [ ] The current date never appears as `REAL`.
- [ ] The current date appears as `PROYECTADO` when operational.
- [ ] Sundays do not appear unless explicitly configured as exceptional working days.
- [ ] Non-working holidays do not appear.
- [ ] Projected dates are chronological.
- [ ] Product accumulated totals reconcile with global accumulated sales.
- [ ] Forecast equals accumulated sales plus remaining projection.
- [ ] Sales and projections contain no negative values.
- [ ] No product panorama contains duplicate date/type records.
- [ ] Every forecast product is configured and every source product is mapped.
- [ ] Daily rounding and monthly aggregation follow the approved rule.

Conceptual assertions:

```text
assert accumulated_sales == validated_source_sales_before_today
assert today not in real_dates
assert forecast == accumulated_sales + remaining_projection
assert sum(product_accumulated_sales) == global_accumulated_sales
assert projected_dates == sorted(unique(projected_dates))
assert all(values >= 0)
```

Test at least one normal weekday, one Saturday, one Sunday, one holiday, the first day of a month, and the last day of a month.

## 12. Report Validation

### TXT

- [ ] Campaign title is correct.
- [ ] Required product sections are present.
- [ ] Real and projected dates are labeled correctly.
- [ ] Targets and target types are correct.
- [ ] Accumulated, remaining, and forecast values match the forecast result.
- [ ] The timestamp and output name follow the approved convention.

### PNG

- [ ] The full available month panorama is visible.
- [ ] All eligible operational dates are visible.
- [ ] Real and projected series are clearly differentiated.
- [ ] Values are displayed and readable.
- [ ] Titles, subtitles, campaign names, and product names are correct.
- [ ] X-axis labels are not silently skipped or clipped.

### PDF

- [ ] KPI page is present and values reconcile.
- [ ] Product chart is present.
- [ ] Product daily table is complete.
- [ ] Global chart is present.
- [ ] Global daily table is complete.
- [ ] Page numbering is correct.
- [ ] No text, table, chart, or footer is clipped.
- [ ] Generated PNG files exist before the PDF attempts to embed them.

Perform visual inspection of every PDF page and both PNG files; successful file creation alone is not sufficient acceptance evidence.

## 13. Recommended Implementation Sequence

Use this exact order:

1. Validate the SQL source.
2. Update `config.py`.
3. Update `extractor.py`.
4. Validate the extracted DataFrame.
5. Update `forecast.py`.
6. Validate the forecast dictionary.
7. Update `report.py`.
8. Run `main.py`.
9. Validate the TXT output.
10. Validate the product chart.
11. Validate the global chart.
12. Validate the PDF.
13. Update documentation.
14. Commit only after the full flow is validated.

Changing several files before validation makes it difficult to identify whether an error originates in source mapping, business calculation, result compatibility, or presentation. Each step should produce recorded evidence before the next begins.

## 14. Controlled Codex Prompts

Use narrowly scoped prompts when adapting the project with Codex:

1. Request changes to one file per prompt.
2. Name the file explicitly.
3. List files that must not change.
4. State exact business rules and approved values.
5. State required output keys or column names.
6. Provide a validation command and expected result.
7. State backward-compatibility requirements.
8. Prohibit architectural changes unless they are intentionally requested.

Generic prompt template:

```text
Modify only:
<FILE>

Do not modify:
<LIST>

Objective:
<OBJECTIVE>

Business rules:
<RULES>

Expected output contract:
<KEYS_OR_COLUMNS>

Compatibility:
<REQUIREMENTS>

Validation:
<COMMAND>

Do not change the architecture unless explicitly requested.
```

After each prompt, inspect the diff and run the specified validation before issuing the next prompt.

## 15. Common Failure Modes

| Failure | Likely cause | Corrective action |
|---|---|---|
| Report remains unchanged after forecast changes | Only `forecast.py` was modified; labels or sections remain campaign-specific | Update `report.py` after validating the forecast contract |
| Product field is extracted but not displayed | Product result is not propagated into report sections | Verify product configuration, forecast dictionary, and report consumption |
| Current day is completely removed | Extraction exclusion was not paired with projection starting today | Keep today out of actuals and include it in projection when operational |
| Current day is treated as `REAL` | Current-date records were not filtered before aggregation | Require actual dates to be strictly earlier than today |
| Product chart shows only projected dates | Actual product panorama was omitted or overwritten | Combine product `REAL` and `PROYECTADO` records before charting |
| X-axis labels are automatically skipped | Default chart tick behavior was retained | Set and inspect a label for every panorama date |
| Global sales are compared with the core target | Global and product business roles were conflated | Calculate target compliance from the configured target-bearing product only |
| PDF fails or lacks charts | PDF was generated before required PNG files | Generate and validate charts before building the PDF |
| Product totals do not reconcile | Unknown product values, inconsistent filters, or duplicate counting | Inspect distinct products and counting rules; reject unmapped categories |
| Output is written to the wrong path | Relative path or configuration is incorrect | Resolve the output directory and verify every returned artifact path |
| Old results appear in review | Stale files remain in `outputs` | Clear artifacts in the copied project before a controlled end-to-end run |

## 16. Final Acceptance Checklist

### Source and environment

- [ ] SQL date range, totals, daily counts, products, nulls, and duplicates were validated.
- [ ] DataFrame columns follow the standardized contract.
- [ ] Data types, null handling, and product normalization were validated.
- [ ] `.env.example` contains every required variable and no secrets.
- [ ] `.gitignore` excludes `.env`, virtual environments, caches, and generated artifacts as approved.
- [ ] Dependencies install successfully from `requirements.txt` in a clean environment.

### Business logic

- [ ] Current-day treatment is correct.
- [ ] Weekday, Sunday, Saturday, holiday, and exception rules are correct.
- [ ] Saturday weight is campaign-approved.
- [ ] Products, target roles, and target values are approved.
- [ ] Product and global forecasts reconcile.
- [ ] Forecast identities and nonnegative-value checks pass.

### Outputs

- [ ] TXT content and file name are correct.
- [ ] Product PNG passes data and visual validation.
- [ ] Global PNG passes data and visual validation.
- [ ] PDF contains all required pages and has no visual defects.
- [ ] Output paths are correct and contain no stale reference-campaign files.

### Documentation and repository

- [ ] `README.md` describes the new campaign, setup, execution, and outputs.
- [ ] `docs/BUSINESS_LOGIC.md` reflects the approved campaign rules.
- [ ] `docs/REPLICATION_GUIDE.md` remains applicable or documents campaign exceptions.
- [ ] `requirements.txt` is current and minimal.
- [ ] `.env.example` is complete and sanitized.
- [ ] `.gitignore` protects secrets and local artifacts.
- [ ] The GitHub repository contains no credentials, tokens, private connection strings, or unintended outputs.
- [ ] The full flow was validated before commit.
- [ ] The committed repository can be reproduced in a clean environment.

## 17. Replication Summary

A new campaign should normally require changes only to:

- Configuration.
- Extraction mapping.
- Products and targets.
- Business calendar.
- Report labels and output names.

The central forecast algorithm and modular architecture should remain stable. Successful replication is demonstrated by source reconciliation, calendar-correct daily projections, product/global consistency, and TXT, PNG, and PDF outputs that all present the same validated forecast.
