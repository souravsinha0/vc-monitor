import logging
from logging.handlers import TimedRotatingFileHandler


def get_logger():
    """Logging settings"""

    logger = logging.getLogger("My Logger")
    logger.setLevel(logging.DEBUG)

    if not logger.handlers:  #  Prevent adding multiple handlers
        log_formatter = logging.Formatter(
            "%(asctime)s - %(levelname)s - %(filename)s - %(message)s"
        )

        file_handler = TimedRotatingFileHandler(
            "logs/error_log.log", when="midnight", interval=1, backupCount=7, encoding='utf-8'
        )
        file_handler.setFormatter(log_formatter)
        logger.addHandler(file_handler)

    return logger

