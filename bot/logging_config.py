import logging

import colorlog

# Create a colored formatter for terminal output
formatter = colorlog.ColoredFormatter(
    "%(log_color)s%(levelname)s: %(message)s",
    log_colors={
        "DEBUG": "cyan",
        "INFO": "green",
        "WARNING": "yellow",
        "ERROR": "red",
        "CRITICAL": "bold_red",
    },
)

# Create a stream handler (sends logs to the console)
handler = colorlog.StreamHandler()
handler.setFormatter(formatter)

# Create a logger instance
logger = logging.getLogger("my_logger")

# Attach the colored handler to the logger
logger.addHandler(handler)

# Set the logging level (DEBUG shows all messages)
logger.setLevel(logging.DEBUG)

# Prevent duplicate logs if root logger is also configured
logger.propagate = False
