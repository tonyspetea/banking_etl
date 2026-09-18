import logging
import os

def setup_logger(name="banking_etl"):
    """
    Creates a logger that writes to logs/etl.log with timestamps,
    so pipeline runs are traceable after the fact — not just visible
    in a terminal that closes and loses everything.
    """
    os.makedirs("logs", exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    # avoid adding duplicate handlers if this gets called more than once
    if not logger.handlers:
        file_handler = logging.FileHandler("logs/etl.log")
        formatter = logging.Formatter(
            "%(asctime)s - %(levelname)s - %(message)s"
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        # also print to console, so you still see it live during development
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    return logger