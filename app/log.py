import logging
import sys

from . import config

ROOT = "nishisama"

if config.DEBUG:
    # uvicorn は root logger を設定しないので、自前でコンソールに出す
    _root = logging.getLogger(ROOT)
    if not _root.handlers:
        _handler = logging.StreamHandler(sys.stderr)
        _handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)-5s [%(name)s] %(message)s", "%H:%M:%S")
        )
        _root.addHandler(_handler)
        _root.setLevel(logging.DEBUG)
        _root.propagate = False


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"{ROOT}.{name}")
