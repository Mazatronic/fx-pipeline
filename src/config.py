"""
config.py - Configuracion de parametros del pipeline.

Aqui van todas las constantes (monedas, fechas, rutas) y la
configuracion del logging. El resto de modulos importan de aqui.
"""

import os
import logging

# 1.PARAMETROS ---------
START_DATE = "2024-12-01"
CURRENCIES = ["NOK", "EUR", "SEK", "PLN", "RON", "DKK", "CZK"]

# 2.RUTAS ---------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

# 3.API BCE ---------
ECB_BASE_URL = "https://data-api.ecb.europa.eu/service/data"
REQUIRED_COLUMNS = {"TIME_PERIOD", "CURRENCY", "OBS_VALUE"}


# 4.LOG ---------
def setup_logging() -> logging.Logger:
    """
    Configura logging a consola y archivo.
    pipeline_last_run.log se sobreescribe en cada ejecucion.
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    log_format = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    last_run_handler = logging.FileHandler(
        os.path.join(OUTPUT_DIR, "pipeline_last_run.log"), mode="w"
    )
    console_handler = logging.StreamHandler()

    for handler in [last_run_handler, console_handler]:
        handler.setFormatter(log_format)

    logger = logging.getLogger("fx_pipeline")
    logger.setLevel(logging.INFO)
    logger.addHandler(last_run_handler)
    logger.addHandler(console_handler)

    return logger


logger = logging.getLogger("fx_pipeline")
