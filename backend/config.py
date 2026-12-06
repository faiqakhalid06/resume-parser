"""Loads settings from a .env file (if there is one) into the environment."""
import os
from pathlib import Path


def load_env():
    here = Path(__file__).resolve().parent
    for folder in (here, here.parent):
        f = folder / ".env"
        if not f.exists():
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()
