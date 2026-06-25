"""
transform.py - Genera los 42 cross pairs y valida los datos antes de exportar.

El BCE solo da rates contra EUR (ej: 1 EUR = 11.50 NOK, 1 EUR = 11.20 SEK).
Para calcular un par como NOK/SEK se dividen los rates:
    NOK/SEK = EUR_SEK / EUR_NOK = 11.20 / 11.50 = 0.9739
Es decir, 1 NOK compra 0.97 SEK.
"""

import itertools
import pandas as pd
from src.config import CURRENCIES, logger


def generate_cross_pairs(rates: pd.DataFrame) -> pd.DataFrame:
    """
    Genera los 42 cross pairs (7 monedas, permutaciones de 2).
    Formula: rate = QuoteVsEUR / BaseVsEUR.
    Si algun dia le faltan monedas, se descarta con warning.
    """
    pivot = rates.pivot(index="Date", columns="Currency", values="RateVsEUR")

    dropped_days = pivot.isnull().any(axis=1).sum()
    if dropped_days > 0:
        logger.warning(
            f"{dropped_days} trading days dropped due to missing data."
        )

    pivot = pivot.dropna()

    if pivot.empty:
        raise ValueError("No complete trading days found after dropping rows with missing currencies.")

    pairs = list(itertools.permutations(CURRENCIES, 2))

    records = []
    for date, row in pivot.iterrows():
        for base, quote in pairs:
            rate = row[quote] / row[base]
            records.append({
                "Date": date,
                "BaseCurrency": base,
                "QuoteCurrency": quote,
                "CurrencyPair": f"{base}/{quote}",
                "Rate": round(rate, 6),
            })

    cross = pd.DataFrame(records)
    logger.info(
        f"Generated {len(pairs)} cross pairs x {pivot.shape[0]} days "
        f"= {len(cross)} records"
    )
    return cross


def validate(fact: pd.DataFrame) -> None:
    """
    Validaciones antes de exportar.
    Los errores criticos (datos vacios, nulls, rates negativos) paran el pipeline.
    Los warnings (pares faltantes, duplicados) se registran pero dejan continuar.
    """
    logger.info("Running validation checks...")

    if fact.empty:
        raise ValueError("Fact table is empty. Pipeline aborted.")

    nulls = fact[["Date", "CurrencyPair", "Rate"]].isnull().sum().sum()
    if nulls > 0:
        raise ValueError(f"Found {nulls} null values in key columns. Pipeline aborted.")
    logger.info("No null values in key columns")

    negative_rates = (fact["Rate"] <= 0).sum()
    if negative_rates > 0:
        raise ValueError(f"Found {negative_rates} non-positive rates. Pipeline aborted.")
    logger.info("All rates are positive")

    expected_pairs = len(list(itertools.permutations(CURRENCIES, 2)))
    actual_pairs = fact["CurrencyPair"].nunique()
    if actual_pairs != expected_pairs:
        missing = (
            set([f"{b}/{q}" for b, q in itertools.permutations(CURRENCIES, 2)])
            - set(fact["CurrencyPair"].unique())
        )
        logger.warning(
            f"Expected {expected_pairs} currency pairs, found {actual_pairs}. "
            f"Missing: {missing}."
        )
    else:
        logger.info(f"Currency pairs: {actual_pairs}/{expected_pairs}")

    duplicates = fact.duplicated(subset=["Date", "CurrencyPair"]).sum()
    if duplicates > 0:
        logger.warning(f"Found {duplicates} duplicate rows. Will be removed during export.")
    else:
        logger.info("No duplicate rows")

    logger.info("Validation completed")
