"""
extract.py - Descarga de rates diarios del Banco Central Europeo (BCE).

Fuente: BCE REST API:
        https://data-api.ecb.europa.eu

El BCE publica rates de referencia diarios contra EUR para todas las
monedas del scope. Es gratuito, no necesita API key, y es la fuente
oficial para mercados europeos como los de B2 Impact.
"""

import os
import requests
import pandas as pd
from io import StringIO
from src.config import (
    CURRENCIES, ECB_BASE_URL, REQUIRED_COLUMNS,
    START_DATE, OUTPUT_DIR, logger,
)


def get_start_date() -> str:
    """
    Si ya existe el CSV, devuelve la ultima fecha para hacer carga incremental.
    Si no existe, devuelve START_DATE para carga completa.
    """
    fact_path = os.path.join(OUTPUT_DIR, "fact_fx_rates.csv")
    if os.path.exists(fact_path):
        try:
            existing = pd.read_csv(fact_path, usecols=["Date"])
            last_date = pd.to_datetime(existing["Date"]).max()
            logger.info(f"Existing data found. Last date: {last_date.date()}. Running incremental load.")
            return last_date.strftime("%Y-%m-%d")
        except Exception as e:
            logger.warning(f"Could not read existing CSV, falling back to full load: {e}")
            return START_DATE
    logger.info("No existing data found. Running full load from START_DATE.")
    return START_DATE


def extract(start_date: str) -> pd.DataFrame:
    """
    Descarga rates diarios del BCE. Todos vienen expresados contra EUR
    (ej: 1 EUR = 11.14 NOK). Se añade EUR/EUR = 1.0 para cada dia
    de trading para que luego la formula de cross pairs funcione igual para todos los pares.
    """
    fetch_currencies = [c for c in CURRENCIES if c != "EUR"]

    invalid = [c for c in fetch_currencies if not c.isalpha() or len(c) != 3]
    if invalid:
        raise ValueError(f"Invalid currency codes in config: {invalid}")

    currency_list = "+".join(fetch_currencies)
    url = f"{ECB_BASE_URL}/EXR/D.{currency_list}.EUR.SP00.A"
    params = {"startPeriod": start_date, "format": "csvdata"}

    logger.info(f"Requesting ECB API: {url}")
    logger.info(f"Period: {start_date} -> today")

    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        logger.error(f"HTTP error fetching ECB data: {e}")
        raise
    except requests.exceptions.ConnectionError as e:
        logger.error(f"Connection error - check your internet connection: {e}")
        raise
    except requests.exceptions.Timeout:
        logger.error("Request timed out after 30 seconds")
        raise

    try:
        df = pd.read_csv(StringIO(response.text))
    except Exception as e:
        logger.error(f"Failed to parse CSV response from ECB: {e}")
        raise

    missing_cols = REQUIRED_COLUMNS - set(df.columns)
    if missing_cols:
        raise ValueError(
            f"ECB response missing expected columns: {missing_cols}. "
            f"API schema may have changed. Got: {list(df.columns)}"
        )

    if df.empty:
        raise ValueError("ECB returned an empty dataset for the requested period.")

    rates = df[["TIME_PERIOD", "CURRENCY", "OBS_VALUE"]].copy()
    rates.columns = ["Date", "Currency", "RateVsEUR"]
    rates["Date"] = pd.to_datetime(rates["Date"])
    rates["RateVsEUR"] = rates["RateVsEUR"].astype(float)

    missing_currencies = set(fetch_currencies) - set(rates["Currency"].unique())
    if missing_currencies:
        logger.warning(
            f"Currencies requested but not returned by ECB: {missing_currencies}."
        )

    all_dates = rates["Date"].unique()
    eur_rows = pd.DataFrame({
        "Date": all_dates,
        "Currency": "EUR",
        "RateVsEUR": 1.0,
    })

    rates = pd.concat([rates, eur_rows], ignore_index=True)
    rates = rates.sort_values(["Date", "Currency"]).reset_index(drop=True)

    logger.info(
        f"Extracted {len(rates)} records "
        f"({rates['Date'].nunique()} trading days, "
        f"{rates['Currency'].nunique()} currencies)"
    )
    return rates
