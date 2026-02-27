import logging
import sys
from pathlib import Path

# Singleton Pattern for Global Logger
# Ensures a single logger instance across the entire application to prevent duplicate logs.
class LoggerSetup:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(LoggerSetup, cls).__new__(cls)
            cls._instance._setup_logger()
        return cls._instance

    def _setup_logger(self):
        self.logger = logging.getLogger("ScraperLogger")
        self.logger.setLevel(logging.INFO)

        # Stream Handler for Console Output
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)

        # Log Format configuration
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)

def get_logger() -> logging.Logger:
    """Returns the globally shared logger instance."""
    return LoggerSetup().logger
