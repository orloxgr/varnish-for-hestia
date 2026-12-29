#!/usr/bin/python3
"""ExecCondition: a failed preparation skips startup without a restart loop."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'shared'), str(ROOT/'src')]
from native_build import build

if __name__=='__main__':
    build()
    from parallel_esi_state import prepare_boot
    prepare_boot(Path('/var/lib/varnish-for-hestia'), Path('/etc/varnish-for-hestia'))
