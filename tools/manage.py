#!/usr/bin/python3
"""Root maintenance from a retained checkout, including restore after removal."""
import argparse
import json
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'src'))
from addon import hestia
from maintenance import backup, restore, uninstall, remove_parallel_esi, root_only
from operations import exclusive

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('operation', choices=['backup', 'restore', 'uninstall', 'remove-parallel-esi', 'prepare-parallel-esi'])
parser.add_argument('file', nargs='?', help='Absolute archive path in a root-owned mode-700 directory')
parser.add_argument('--site', help='Qualify this UltraCache site\'s custom VCL/aggressive semantics instead of central defaults')
parser.add_argument('--json', action='store_true', help='Machine-readable result for optional preparation')
args = parser.parse_args()
optional = args.operation in ('remove-parallel-esi', 'prepare-parallel-esi')
if optional and args.file is not None:
    parser.error(args.operation+' takes no archive argument')
if not optional and args.file is None:
    parser.error(args.operation+' requires an archive path')
if args.operation != 'prepare-parallel-esi' and (args.site or args.json):
    parser.error('--site and --json apply only to prepare-parallel-esi')
if args.operation == 'prepare-parallel-esi':
    import progress
    from parallel_esi_install import prepare
    def operation():
        root_only()
        with exclusive():
            return prepare(SOURCE, args.site)
    meta = json.loads((SOURCE/'addon.json').read_text())
    raise SystemExit(progress.execute(operation, title=meta['title'], version=meta['version'],
        json_output=args.json, action='Optional ESI preparation'))
try:
    root_only()
    with exclusive():
        if args.operation == 'remove-parallel-esi':
            result = remove_parallel_esi()
        elif args.operation == 'restore':
            result = restore(args.file, hestia, SOURCE)
        elif args.operation == 'uninstall':
            result = uninstall(args.file, hestia)
        else:
            result = backup(args.file)
    print(json.dumps(result))
    if result.get('ok') is False:
        raise SystemExit(1)
except Exception as error:
    print(json.dumps({'ok': False, 'error_type': type(error).__name__,
                      'error': str(error) if isinstance(error, (ValueError, RuntimeError))
                      else 'Maintenance failed; recovery archive is retained'}))
    raise SystemExit(1)
