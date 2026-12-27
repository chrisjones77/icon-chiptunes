"""Private inputs are supplied by the operator, never copied to the source tree."""

import os
from pathlib import Path


def private(key):
    return Path(os.environ[key]).expanduser().resolve(strict=True)


def recording():
    return private("WALL_AUDIO")


def party_root():
    return private("WALL_PARTY")
