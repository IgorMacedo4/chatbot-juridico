import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional


class AppLogger:
    _instance: Optional['AppLogger'] = None
    _logger: Optional[logging.Logger] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._logger is None:
            self._setup_logger()

    def _setup_logger(self):
        logs_dir = Path('logs')
        logs_dir.mkdir(exist_ok=True)

        log_filename = f"app_{datetime.now().strftime('%Y%m%d')}.log"
        log_filepath = logs_dir / log_filename

        self._logger = logging.getLogger('AutomacaoDocsJuridicos')
        self._logger.setLevel(logging.DEBUG)

        if self._logger.handlers:
            self._logger.handlers.clear()

        file_formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        console_formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(message)s',
            datefmt='%H:%M:%S'
        )

        file_handler = logging.FileHandler(log_filepath, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)

        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(console_formatter)

        self._logger.addHandler(file_handler)
        self._logger.addHandler(console_handler)

    def debug(self, message: str, **kwargs):
        self._logger.debug(message, extra=kwargs)

    def info(self, message: str, **kwargs):
        self._logger.info(message, extra=kwargs)

    def warning(self, message: str, **kwargs):
        self._logger.warning(message, extra=kwargs)

    def error(self, message: str, exc_info: bool = False, **kwargs):
        self._logger.error(message, exc_info=exc_info, extra=kwargs)

    def critical(self, message: str, exc_info: bool = False, **kwargs):
        self._logger.critical(message, exc_info=exc_info, extra=kwargs)

    def log_section(self, section_name: str):
        separator = "=" * 80
        self._logger.info(f"\n{separator}\n{section_name.center(80)}\n{separator}")


logger = AppLogger()
