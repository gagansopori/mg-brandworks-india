import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path


class LoggerConfig:
    """Owns the app's one logger: its format, level and log file.

    Created once below and initialized once in create_app(), like mail and csrf.
    """

    def __init__(self):
        self.log = logging.getLogger('mgbrandworks')
        self._handlers = []

    def init_app(self, app):
        log_file = app.config['LOG_FILE']
        # Timestamp | Level | File.function:line | Message
        formatter = logging.Formatter(
            '[%(asctime)s] %(levelname)-8s [%(module)s.%(funcName)s:%(lineno)d] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
        )
        handlers = [logging.StreamHandler(sys.stdout)]
        file_error = None
        try:
            Path(log_file).parent.mkdir(parents=True, exist_ok=True)
            # At 1 MB a new file starts. Five old ones are kept, so logs can't fill the Pi's card.
            handlers.append(RotatingFileHandler(log_file, maxBytes=1_000_000, backupCount=5, encoding='utf-8'))
        except OSError as e:
            file_error = e

        # Handlers sit on the root logger, so Flask's own errors reach the file too
        root = logging.getLogger()
        for old in self._handlers:
            root.removeHandler(old)
            old.close()
        for handler in handlers:
            handler.setFormatter(formatter)
            root.addHandler(handler)
        self._handlers = handlers
        root.setLevel(app.config['LOG_LEVEL'].upper())

        # Quiet noisy libraries. flask-limiter would also write visitor IP addresses.
        for name in ('werkzeug', 'urllib3', 'flask-limiter'):
            logging.getLogger(name).setLevel(logging.WARNING)

        if file_error:
            self.log.warning(f"Can't write to {log_file} ({file_error}). Logging to the console only.")


logger_config = LoggerConfig()

# Every other file takes the logger from here:
#     from app.configs.logging_config import log
# Never log what a visitor typed, or their email or IP address.
log = logger_config.log
