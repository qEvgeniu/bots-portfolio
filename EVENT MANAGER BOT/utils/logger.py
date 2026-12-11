# utils/logger.py
from __future__ import annotations

import logging
import sys


def setup_logging(level: int = logging.INFO) -> None:
    """Настраивает логирование в консоль с единым форматом."""
    root = logging.getLogger()
    root.setLevel(level)

    for h in list(root.handlers):
        root.removeHandler(h)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(
        fmt="%(asctime)s [%(levelname)-7s] %(name)-18s | %(message)s",
        datefmt="%H:%M:%S",
    ))
    root.addHandler(handler)

    # Приглушаем спам discord.py
    for noisy in ("discord.gateway", "discord.client", "discord.http", "discord.state"):
        logging.getLogger(noisy).setLevel(logging.WARNING)