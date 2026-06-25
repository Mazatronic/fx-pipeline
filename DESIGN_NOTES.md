# Design Notes. FX Rates Pipeline

Brief summary of the key decisions made during development and the reasoning behind them.

## 1. Data source: ECB

I went with the European Central Bank's REST API. It's official, free, requires no API key, and publishes daily reference rates for all 7 currencies in scope. Since B2 Impact operates across these European markets, ECB is the most natural and justifiable source.

The main limitation is that ECB only publishes rates against EUR, so cross pairs like NOK/SEK have to be derived (see section 3). I also considered Open Exchange Rates and Fixer.io, but both require API keys and have rate limits on free tiers.

## 2. Historical window: December 2024 onwards

The pipeline loads data from 2024-12-01 to present. The only reason to go back to December 2024 is to have the year-end reference rate needed for YTD calculations in 2025 and 2026. Technically only the last trading day of 2024 is needed, but loading the full month provides a safety margin in case of missing data on any specific day.

This gives roughly 6K rows in the output, lightweight enough that Power BI refreshes are instant and the CSV is easy to inspect manually.

## 3. Cross-pair calculation

All 42 permutations (7 x 6) are generated from the EUR-based rates: `BASE/QUOTE = EUR_to_QUOTE / EUR_to_BASE`. EUR/EUR = 1.0 is injected for every trading day so the formula works uniformly for all pairs, including EUR-based ones.

Permutations (not combinations) because EUR/NOK is not the same as NOK/EUR. The case asks for "all cross pairs" and both directions matter for analytics.

## 4. Output format: CSV

Plain CSV with comma separator and period decimal (international standard). Power BI supports it natively across Desktop, Service, and gateways. At ~6K rows there's no performance reason to use Parquet or a database.

The downside is no type enforcement at file level, since dates and numbers are stored as text. Power Query handles type conversion on import using locale specification (`en-US`) to ensure decimal points are parsed correctly regardless of the user's system locale.

## 5. Metrics in DAX, not in Python

The CSV only contains raw rates. All analytical metrics (Daily Change, MoM, YTD, Volatility, etc.) are DAX measures in Power BI.

The reason is simple: these metrics are context-dependent. When a user selects a different year or currency pair in a slicer, the YTD reference changes, the volatility window shifts, everything recalculates. Pre-computing this in Python would mean anticipating every possible filter combination, which doesn't scale. DAX handles it natively through filter context.

This also keeps the pipeline focused on data delivery and the Power BI model focused on analytics. Clean separation of concerns.

## 6. Incremental loading

The pipeline checks if `fact_fx_rates.csv` already exists. If it does, it only fetches data from the last available date onwards and appends. Deduplication on `[Date, CurrencyPair]` (keeping the most recent data) prevents corruption on overlapping loads. A `--full` flag forces a complete reload when needed.

## 7. Date dimension in Power Query

The date table (`AUX - Dates`) is generated inside Power BI using Power Query, not exported from the pipeline. It automatically extends to `TODAY()` on every refresh, can be marked as a proper Date Table for time intelligence, and requires no manual maintenance. This is standard practice in Power BI development.

## 8. Validation

A validation step runs between transform and load. Critical issues (empty data, nulls, negative rates) abort the pipeline. Non-critical issues (missing pairs, duplicates) log a warning and continue. This prevents corrupt data from reaching Power BI while avoiding unnecessary pipeline failures on edge cases.

## 9. Logging and monitoring

A single log file (`pipeline_last_run.log`) is overwritten on each run, plus console output. Each phase logs row counts and timing, which is enough for quick diagnostics after any execution.

In a production environment I would switch to structured logging (JSON lines with fields like `timestamp`, `step`, `status`, `rows_processed`, `duration_ms`) so that log entries can be ingested into a monitoring tool. That enables things like alerting on consecutive failures, tracking extraction latency over time, and spotting days when the ECB returns fewer currencies than expected.

## 10. Power BI portability

The report uses a Power Query parameter (`Project_output`) instead of hardcoded file paths. After cloning the repo, the reviewer only needs to update this parameter to their local path. This is the standard approach for Power BI reports in version-controlled environments, since Power BI does not support relative paths in `File.Contents`.


