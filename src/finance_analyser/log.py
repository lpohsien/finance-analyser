import logging
import sys

DEFAULT_FORMATTER = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
VERBOSE_FORMATTER = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)


def set_verbose_logging() -> None:
    """Switch the package logger to DEBUG and use the verbose formatter."""
    logger = logging.getLogger("finance_analyser")
    logger.setLevel(logging.DEBUG)
    for handler in logger.handlers:
        handler.setFormatter(VERBOSE_FORMATTER)


def get_logger(name: str | None = "finance_analyser") -> logging.Logger:
    base_logger = logging.getLogger(name)

    if not base_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(DEFAULT_FORMATTER)
        base_logger.addHandler(handler)
        base_logger.setLevel(logging.INFO)

        logging.getLogger("pdf2john").setLevel(logging.ERROR)
        logging.getLogger("pyhanko").setLevel(logging.ERROR)
        logging.getLogger("tzlocal").setLevel(logging.ERROR)
        logging.getLogger("pikepdf").setLevel(logging.ERROR)

    return base_logger
