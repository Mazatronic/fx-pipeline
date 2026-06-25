"""
main.py - Orquestador del pipeline de FX rates.

Ejecuta el flujo completo: Extract > Transform > Validate > Load.
Primero descarga rates del BCE, luego genera los 42 cross pairs,
valida calidad de datos y exporta el CSV para Power BI.

Uso:
    python main.py              # incremental si ya hay datos, full si no
    python main.py --full       # fuerza recarga completa desde START_DATE
"""
import argparse
import sys
from src.config import setup_logging, START_DATE, logger
from src.extract import extract, get_start_date
from src.transform import generate_cross_pairs, validate
from src.load import export_to_csv


def main(force_full: bool = False):
    setup_logging()

    logger.info("-" * 55)
    logger.info("FX Rates Pipeline - B2 Impact Technical Case")
    logger.info("-" * 55)

    # 1.EXTRACCION ---------
    logger.info("EXTRACT: Determining load strategy...")
    if force_full:
        start_date = START_DATE
        logger.info(f"Full reload forced. Loading from {START_DATE}.")
    else:
        start_date = get_start_date()

    is_incremental = start_date != START_DATE

    logger.info("EXTRACT: Fetching rates from ECB...")
    try:
        raw_rates = extract(start_date)
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        sys.exit(1)

    # 2.TRANSFORMACION ---------
    logger.info("TRANSFORM: Generating cross pairs...")
    fact_table = generate_cross_pairs(raw_rates)

    # 3.VALIDACION  ---------
    logger.info("VALIDATE: Running output checks...")
    validate(fact_table)

    # 4.CARGA  ---------
    logger.info("LOAD: Exporting to CSV...")
    export_to_csv(fact_table, is_incremental)

    # 5.LOG RESUMEN  ---------
    logger.info("-" * 55)
    logger.info("Pipeline completed successfully")
    logger.info(f"Date range : {fact_table['Date'].min().date()} -> {fact_table['Date'].max().date()}")
    logger.info(f"Currencies : {fact_table['BaseCurrency'].nunique()}")
    logger.info(f"Cross pairs: {fact_table['CurrencyPair'].nunique()}")
    logger.info(f"Total rows : {len(fact_table):,}")
    logger.info("-" * 55)

    logger.info("Sample output (EUR/NOK, last 5 days)")
    sample = (
        fact_table[fact_table["CurrencyPair"] == "EUR/NOK"]
        .tail(5)[["Date", "CurrencyPair", "Rate"]]
    )
    logger.info("\n" + sample.to_string(index=False))

# 5.EJECUCION  ---------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="FX Rates Pipeline - B2 Impact")
    parser.add_argument(
        "--full",
        action="store_true",
        help="Force full reload instead of incremental.",
    )
    args = parser.parse_args()
    main(force_full=args.full)
