# FX Rates Pipeline. B2 Impact Technical Case

End-to-end solution for ingesting daily foreign exchange rates across 7 European currencies, generating all cross-pair combinations, and visualising them in a Power BI dashboard.

## Currencies

NOK, EUR, SEK, PLN, RON, DKK, CZK. All 42 cross pairs (7 x 6 permutations).

## Project structure

```
b2-impact-fx-pipeline/
├── main.py                  # Pipeline orchestrator
├── src/
│   ├── __init__.py          # Package marker
│   ├── config.py            # Constants, paths, logging setup
│   ├── extract.py           # Fetch rates from ECB API
│   ├── transform.py         # Cross-pair generation + validation
│   └── load.py              # CSV export (full / incremental)
├── output/
│   ├── fact_fx_rates.csv    # Pipeline output (generated)
│   └── pipeline_last_run.log
├── report/
│   └── fx_dashboard.pbix    # Power BI report
├── requirements.txt
├── DESIGN_NOTES.md
└── README.md
```

## Quick start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the pipeline
python main.py
```

The pipeline automatically detects whether to run a full or incremental load. If `output/fact_fx_rates.csv` already exists, it fetches only new data and appends. To force a full reload:

```bash
python main.py --full
```

## Output

`output/fact_fx_rates.csv` contains one row per currency pair per trading day.

| Column | Description |
|--------|-------------|
| Date | Trading date |
| BaseCurrency | Base currency (e.g. EUR) |
| QuoteCurrency | Quote currency (e.g. NOK) |
| CurrencyPair | Formatted pair (e.g. EUR/NOK) |
| Rate | 1 unit of Base = Rate units of Quote |

Example rows:

```
Date,BaseCurrency,QuoteCurrency,CurrencyPair,Rate
2025-06-20,EUR,NOK,EUR/NOK,11.139650
2025-06-20,NOK,EUR,NOK/EUR,0.089772
2025-06-20,NOK,SEK,NOK/SEK,0.992788
2025-06-20,EUR,CZK,EUR/CZK,24.948000
```

## Validating outputs

The pipeline runs automatic quality checks before export:
- No null values in key columns (Date, CurrencyPair, Rate)
- All rates are positive
- All 42 expected cross pairs are present
- No duplicate rows

For manual verification, any rate can be cross-checked against the ECB's published reference rates at [https://data.ecb.europa.eu](https://data.ecb.europa.eu). Cross pairs can be verified by dividing: for example, NOK/SEK = (EUR/SEK) / (EUR/NOK).

Logs are written to `output/pipeline_last_run.log` (overwritten each run).

## Power BI report

The report (`report/fx_dashboard.pbix`) connects to `output/fact_fx_rates.csv`.

**Setup after cloning:** open the report in Power BI and update the `Project_output` parameter in Power Query to match your local `report/` folder path (e.g. `C:\Users\YourName\Desktop\b2-fx\report`).

**Data model:**
- `FACT_FX_RATES`, imported from the pipeline CSV
- `AUX - Dates`, date dimension generated in Power Query (M), with Year, Quarter, Month, DayOfWeek
- `AUX - MainCurrency`, distinct list of base currencies for slicer use
- Relationship: `AUX - Dates[Date]` to `FACT_FX_RATES[Date]` (1:many)

**DAX measures:**
- `Current Rate`, rate on the last available trading day
- `Daily Change %`, percentage change vs previous trading day
- `MoM Change %`, percentage change vs same day one month prior
- `YTD Change %`, percentage change from first trading day of the year
- `YTD Min Rate` / `YTD Max Rate`, year-to-date extremes
- `Position in YTD Range %`, where current rate sits within the YTD range (0% = at min, 100% = at max)
- `Volatility 30D`, annualised volatility (std dev of daily returns over last 30 calendar days x sqrt(252))

**Visuals:**
- KPI cards for all measures above
- Line chart showing rate evolution over time
- Horizontal bar chart comparing YTD performance across pairs
- Cross-rate matrix (7x7) with latest rates

**Slicers:** BaseCurrency, QuoteCurrency, Year, YearMonth

## Requirements

- Python 3.9+
- pandas >= 2.0
- requests >= 2.28
- Power BI Desktop (for the .pbix report)
