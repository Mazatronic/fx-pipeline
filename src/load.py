"""
load.py - Exporta la fact table a CSV para PBI.

El CSV tiene 5 columnas: Date, BaseCurrency, QuoteCurrency, CurrencyPair, Rate.
Se usa CSV porque con 6K filas no hay motivo para usar Parquet o una base de datos,
y es compatible con Power BI Desktop, Service y gateways sin configuracion extra.
"""

import os
import pandas as pd
from src.config import OUTPUT_DIR, logger


def export_to_csv(fact: pd.DataFrame, is_incremental: bool) -> None:
    """
    Exporta la fact table a CSV.
    En carga full sobreescribe el archivo. En incremental añade las filas
    nuevas y elimina repetidos por Date + CurrencyPair quedandose con el dato mas reciente.
    """
    try:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        fact_path = os.path.join(OUTPUT_DIR, "fact_fx_rates.csv")

        if is_incremental and os.path.exists(fact_path):
            existing = pd.read_csv(fact_path)
            combined = pd.concat([existing, fact], ignore_index=True)
            combined["Date"] = pd.to_datetime(combined["Date"])
            combined = combined.drop_duplicates(subset=["Date", "CurrencyPair"], keep='last')
            combined = combined.sort_values(["Date", "CurrencyPair"]).reset_index(drop=True)
            combined.to_csv(fact_path, index=False)
            logger.info(
                f"Incremental update: appended to {fact_path} "
                f"({len(combined):,} total rows, {os.path.getsize(fact_path) / 1024:.0f} KB)"
            )
        else:
            fact.to_csv(fact_path, index=False)
            logger.info(
                f"Full load: exported {fact_path} "
                f"({len(fact):,} rows, {os.path.getsize(fact_path) / 1024:.0f} KB)"
            )

    except PermissionError:
        logger.error(
            f"Permission denied writing to {fact_path}. "
            f"The file may be open in Power BI or another application."
        )
        raise
    except Exception as e:
        logger.error(f"Unexpected error during export: {e}")
        raise
