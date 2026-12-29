#!/usr/bin/python3
"""Systemd start completion requires the real child and managed HTTP listener."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'shared'), str(ROOT/'src')]
import service

if __name__ == '__main__':
    # Do not call settings(): an initial install is intentionally not committed
    # yet, and recovery must never recurse from the service's own start job.
    config = json.loads((service.CONFIG/'settings.json').read_text())
    service.wait_healthy(config)
