# Bitel Sales Forecast Engine

> Business-oriented forecasting engine for telecommunications sales operations.

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Pandas](https://img.shields.io/badge/Pandas-Data%20Processing-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![SQL Server](https://img.shields.io/badge/SQL%20Server-Data%20Source-CC2927?logo=microsoftsqlserver&logoColor=white)](https://www.microsoft.com/sql-server)
[![Forecasting](https://img.shields.io/badge/Forecasting-Business%20Rules-2563EB)](#-forecast-methodology)

## 📌 Introduction

Bitel Sales Forecast Engine is a Python application designed to estimate
month-end sales for a telecommunications sales operation.

It predicts sales using historical operational behavior instead of simple linear
extrapolation. The engine evaluates weekday productivity, applies business
calendar rules, and projects every remaining operational date.

Its objective is to support operational management with:

- Reliable daily projections.
- A clear month-end sales estimate.
- Product-level visibility.
- Progress tracking against commercial targets.
- Executive reports for management review.

This repository is **not a Machine Learning model**.

The forecast is produced by a deterministic business algorithm based on
historical averages, current-month performance, operational weights, and
calendar constraints.

## 🧩 Project Workflow

```mermaid
flowchart TD
    A["Business Challenge<br/><br/>How many sales will we close?"]
    B["SQL Server Database<br/><br/>Historical sales data"]
    C["Python Forecast Engine<br/><br/>Historical Analysis<br/>Weekday Productivity<br/>Business Calendar<br/>Operational Rules"]
    D["Executive Forecast<br/><br/>Forecast<br/>Charts<br/>PDF Report<br/>TXT Summary"]
    E["Business Decisions<br/><br/>Operational Planning<br/>Target Tracking<br/>Resource Allocation"]

    A --> B
    B --> C
    C --> D
    D --> E
```

## 🎯 Business Problem

Operational managers need forward-looking answers:

- What sales volume is expected by month-end?
- How much production remains to be generated?
- How is the operation progressing against its targets?
- Which products contribute to the main campaign objective?
- Which operational dates remain available?

Traditional reporting shows what has already happened. It provides accumulated
sales, daily production, historical comparisons, and current target attainment.

Those indicators are necessary, but they do not estimate the likely closing
position before the month ends.

This engine closes that gap by combining closed-day actual sales with a
date-by-date projection of the remaining operational calendar.

## 💡 Solution

The engine provides an end-to-end forecasting and reporting workflow.

It:

- Extracts historical telecommunications sales from SQL Server.
- Normalizes product classifications.
- Aggregates production by date and sales type.
- Excludes incomplete sales from the current date.
- Calculates historical and current-month weekday productivity.
- Applies a weighted productivity formula.
- Projects every remaining operational day.
- Excludes configured holidays and Sundays.
- Applies a dedicated operational weight to Saturdays.
- Calculates consolidated and product-level forecasts.
- Compares core-product forecasts against business targets.
- Produces TXT, PNG, and PDF executive reports.

Every projected value can be traced to a weekday average and an operational
date, making the process transparent and auditable.

## ✨ Main Features

- **SQL Server integration** through pyodbc.
- **Weighted forecasting algorithm** using historical and current-month data.
- **Product-level forecasting** for defined sales categories.
- **Business calendar** evaluated date by date.
- **Holiday exclusion** using configured non-working dates.
- **Sunday exclusion** from future production.
- **Saturday operational weighting** with reduced productivity.
- **Current-day projection** without partial actual sales.
- **Consolidated month-end forecast** for the full operation.
- **Core-product target tracking**.
- **Executive PDF report** focused on MIGRA PRE A POS.
- **TXT report** with product and consolidated summaries.
- **PNG charts** for core-product and global forecasts.
- **Daily monthly panorama** combining actual and projected values.
- **Modular architecture** separating extraction, forecast, and reporting.
- **Reusable forecasting engine** exposed through Python functions.
- **No Machine Learning training pipeline**.
- **Deterministic and testable business rules**.

## 🧭 Product Scope

| Product | Business role | Target |
|---|---|---:|
| MIGRA PRE A POS | Core campaign product | 600 operational / 900 contractual |
| PORTABILIDAD | Independent product | 90 |
| MIGRA POS A POS | Informational production | No target |

Only MIGRA PRE A POS contributes to the main campaign objective.

PORTABILIDAD is evaluated independently and is not included in MIGRA PRE A POS
target compliance.

MIGRA POS A POS is reported as production and forecast information without a
target-attainment percentage.

## 📐 Forecast Methodology

~~~text
Historical Sales
       ↓
Business Calendar
       ↓
Weighted Daily Productivity
       ↓
Daily Projection
       ↓
Month-End Forecast
       ↓
Executive Reports
~~~

### 1. Historical sales

Sales are extracted from SQL Server and aggregated by date, product type, and
quantity sold.

Product names are normalized with uppercase conversion and whitespace cleanup
before exact matching.

### 2. Closed-day actuals

Only dates earlier than the current date are treated as actual closed days.

Partial sales from the current date are excluded because the business day is
still in progress.

The current date remains eligible for projection when operational.

### 3. Weighted weekday productivity

The engine calculates productivity for Monday through Saturday.

~~~text
Weighted Average =
    70% × Current-Month Weekday Average
  + 30% × Historical Weekday Average
~~~

If the current month has no observations for a weekday, the historical average
is used as the fallback.

### 4. Operational calendar

Each date from today through month-end is evaluated independently.

- Sundays are excluded.
- Configured holidays are excluded.
- Valid operational dates are retained.
- Saturdays use a 0.625 productivity factor.

No blanket remaining-day multiplier is used.

### 5. Daily projection

Every eligible date receives the weighted average associated with its weekday.

| Column | Description |
|---|---|
| FECHA | Operational projection date |
| DIA | Weekday name |
| PROYECCION | Expected sales for the date |

### 6. Month-end forecast

~~~text
Month-End Forecast =
    Accumulated Closed-Day Sales
  + Remaining Daily Projection
~~~

This identity is preserved for the consolidated result and each product.

## 🗓️ Business Calendar Rules

- Actual sales include only dates earlier than today.
- Today is never included as incomplete actual production.
- Today is projected when operational.
- Sundays are excluded.
- Configured holidays are excluded.
- Saturdays use reduced operational productivity.
- Remaining days come from generated projection rows.

The holiday list should be reviewed whenever the operational calendar changes.

## 🧰 Tech Stack

| Technology | Purpose |
|---|---|
| Python | Application and forecasting logic |
| Pandas | Data transformation and aggregation |
| Matplotlib | Forecast charts |
| ReportLab | Executive PDF generation |
| SQL Server | Operational sales data source |
| ODBC Driver 18 | SQL Server connectivity |
| python-dotenv | Environment configuration |
| pyodbc | Database access |

## 🏗️ Architecture

~~~text
SQL Server
    │
    ▼
src/database.py
    │
    ▼
src/extractor.py
    │
    ▼
src/forecast.py
    │
    ▼
src/report.py
    │
    ▼
TXT / PNG / PDF outputs
~~~

Database access, forecast rules, and presentation logic remain independent.

## 📁 Project Structure

~~~text
bitel_sales_forecast/
├── main.py
├── README.md
├── requirements.txt
├── .env.example
├── data/
├── notebooks/
├── outputs/
│   ├── forecast_bitel_migra_pre_a_pos.pdf
│   ├── forecast_bitel_migra_pre_a_pos.png
│   ├── forecast_bitel_global.png
│   └── bitel_forecast_YYYYMMDD_HHMM.txt
├── src/
│   ├── __init__.py
│   ├── check_sales_history.py
│   ├── config.py
│   ├── database.py
│   ├── extract_data.py
│   ├── extractor.py
│   ├── forecast.py
│   └── report.py
└── tests/
~~~

### Module responsibilities

| Module | Responsibility |
|---|---|
| main.py | Application entry point |
| src/config.py | Environment and runtime configuration |
| src/database.py | SQL Server connection handling |
| src/extractor.py | Historical sales extraction |
| src/forecast.py | Consolidated and product forecasting |
| src/report.py | TXT, PNG, and PDF generation |
| src/check_sales_history.py | Historical-data checks |
| src/extract_data.py | Supporting extraction workflow |

## 📊 Outputs

All reports are written to the outputs directory.

### forecast_bitel_migra_pre_a_pos.pdf

Executive A4 report focused on the core product. It includes executive KPIs,
targets, automatic interpretation, charts, and daily panoramas.

### forecast_bitel_migra_pre_a_pos.png

Daily chart for MIGRA PRE A POS. Actual sales use a continuous blue line and
projected sales use a dashed orange line.

### forecast_bitel_global.png

Consolidated chart providing a global view of actual and projected production
through month-end.

### forecast_report.txt

Human-readable report with product summaries, target attainment, consolidated
metrics, and monthly panoramas.

The implementation writes the timestamped equivalent:

~~~text
bitel_forecast_YYYYMMDD_HHMM.txt
~~~

## ⚙️ Configuration

Copy .env.example to .env and configure SQL Server:

~~~env
SQL_SERVER=
SQL_DATABASE=
SQL_USERNAME=
SQL_PASSWORD=
SQL_DRIVER=ODBC Driver 18 for SQL Server

BITEL_TABLE_NAME=dbo.ZRP_PRODUCCION_GESTOR_BITEL
BITEL_CAMPAIGN_FILTER=BITEL VENTAS
~~~

The runtime user requires network access, database permission, source-table read
access, and ODBC Driver 18 for SQL Server.

Secrets must remain in .env and must not be committed.

## 🚀 How to Run

### 1. Clone the repository

~~~bash
git clone <repository-url>
cd bitel_sales_forecast
~~~

### 2. Create a virtual environment

Windows:

~~~powershell
python -m venv .venv
.venv\Scripts\activate
~~~

Linux or macOS:

~~~bash
python -m venv .venv
source .venv/bin/activate
~~~

### 3. Install dependencies

~~~bash
pip install -r requirements.txt
~~~

### 4. Configure the environment

Create .env from .env.example and provide valid SQL Server values.

### 5. Run the application

~~~bash
python main.py
~~~

The application extracts sales, calculates consolidated and product forecasts,
generates both charts, creates the PDF, writes the TXT report, and prints paths.

## 🛣️ Future Improvements

- Confidence intervals.
- Multiple forecasting models.
- Automatic holiday detection.
- Power BI integration.
- Telegram notifications.
- Forecast accuracy monitoring.

## ⚠️ Disclaimer

The engine forecasts expected sales; it does not explain the causes behind
performance. Performance analysis should be performed after forecasting with
operational KPIs such as conversion, contactability, attendance, productivity,
database quality, and rejection rates.

## 👤 Author

**Repository owner:** _Add name_

**Role or team:** _Add role or team_

**Organization:** _Add organization_

**Contact:** _Add professional profile_
