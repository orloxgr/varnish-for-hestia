"""Confirm native Nginx worker turnover within its own service reload budget."""
import math
import re
from pathlib import Path
import subprocess
import time

PROC = Path('/proc')
BINARY = Path('/usr/sbin/nginx')
PROPERTIES = ('ActiveState', 'MainPID', 'PIDFile', 'TimeoutStartUSec')


def unit(timeout=None):
    result = subprocess.run(['systemctl', 'show', 'nginx', '--no-pager',
        *[arg for name in PROPERTIES for arg in ('-p', name)]],
        capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError('Cannot inspect the native Nginx service')
    return dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)


def budget(value):
    # systemctl prints normalized systemd time spans, not bare microseconds.
    units = {'us': .000001, 'µs': .000001, 'ms': .001, 's': 1,
             'min': 60, 'h': 3600, 'd': 86400, 'w': 604800,
             'month': 2629800, 'y': 31557600}
    text = re.sub(r'\s+', '', value)
    parts = list(re.finditer(r'([0-9]+(?:\.[0-9]+)?)(month|min|ms|us|µs|s|h|d|w|y)', text))
    if not parts or ''.join(p[0] for p in parts) != text:
        raise RuntimeError('Nginx reload confirmation requires a finite native TimeoutStartSec')
    seconds = sum(float(p[1]) * units[p[2]] for p in parts)
    if not math.isfinite(seconds) or seconds <= 0:
        raise RuntimeError('Nginx reload confirmation requires a positive native TimeoutStartSec')
    return seconds


def started(pid):
    fields = (PROC / pid / 'stat').read_text().rsplit(') ', 1)[1].split()
    if fields[0] in ('Z', 'X'):
        raise RuntimeError('The native Nginx process is not alive')
    return fields[19]


def process(pid):
    path = PROC / pid
    birth = started(pid)
    executable = (path / 'exe').stat()
    command = (path / 'cmdline').read_bytes()
    return (pid, birth, executable.st_dev, executable.st_ino), command


def workers(pid):
    result = set()
    children = (PROC / pid / 'task' / pid / 'children').read_text().split()
    for child in children:
        try:
            identity = (child, started(child))
            command = (PROC / child / 'cmdline').read_bytes()
        except (FileNotFoundError, ProcessLookupError, RuntimeError):
            continue
        if command.startswith(b'nginx: worker process') and b'shutting down' not in command:
            result.add(identity)
    return result


def listeners(pid):
    # Inspect only this master's socket descriptors and network namespace.
    # No application HTTP request, cache fill or assumed frontend port.
    owned = set()
    for descriptor in (PROC / pid / 'fd').iterdir():
        try:
            match = re.fullmatch(r'socket:\[(\d+)\]', str(descriptor.readlink()))
        except (FileNotFoundError, ProcessLookupError):
            continue
        if match:
            owned.add(match[1])
    result = set()
    for family in ('tcp', 'tcp6'):
        path = PROC / pid / 'net' / family
        try:
            lines = path.read_text().splitlines()[1:]
        except FileNotFoundError:
            continue
        for line in lines:
            fields = line.split()
            if len(fields) > 9 and fields[3] == '0A' and fields[9] in owned:
                result.add((family, fields[1]))
    return result


def observe(info, previous_workers=None):
    if info.get('ActiveState') not in ('active', 'reloading'):
        raise RuntimeError('The native Nginx service is not active')
    pid = info.get('MainPID', '')
    if not pid.isdecimal() or int(pid) <= 0:
        raise RuntimeError('The native Nginx service has no tracked master')
    try:
        identity, command = process(pid)
        # A package upgrade may replace the on-disk binary while the valid
        # master still runs the previous inode. Verify its kernel path, then
        # pin the actual running inode/start identity across this operation.
        executable = str((PROC / pid / 'exe').readlink()).removesuffix(' (deleted)')
        if (Path(executable) != BINARY.resolve() or
                not command.startswith(b'nginx: master process ')):
            raise RuntimeError('The native Nginx MainPID is not the expected master')
        pidfile = info.get('PIDFile')
        if pidfile and (not Path(pidfile).is_absolute() or Path(pidfile).read_text().strip() != pid):
            raise RuntimeError('The native Nginx PID file disagrees with its service')
        active = workers(pid)
        # The network namespace can contain many unrelated connections. Scan
        # its TCP table only initially or when worker turnover could complete.
        inspect_listeners = previous_workers is None or (active and not active.intersection(previous_workers))
        current = dict(identity=identity, workers=active,
                       listeners=listeners(pid) if inspect_listeners else set())
        if process(pid)[0] != identity:
            raise RuntimeError('The native Nginx master changed during inspection')
        return current
    except (OSError, IndexError, ValueError):
        raise RuntimeError('Cannot verify the live native Nginx master') from None


def reload():
    info = unit()
    allowance = budget(info.get('TimeoutStartUSec', ''))
    deadline = time.monotonic() + allowance

    def remaining():
        value = deadline - time.monotonic()
        if value <= 0:
            raise RuntimeError('Nginx reload was not confirmed within its native TimeoutStartSec')
        return value

    before = observe(info)
    if not before['workers'] or not before['listeners']:
        raise RuntimeError('The native Nginx master has no live workers or TCP listeners')
    try:
        result = subprocess.run(['systemctl', 'reload', 'nginx'],
            capture_output=True, timeout=remaining())
        if result.returncode:
            raise RuntimeError('The native Nginx reload command failed')
        while True:
            current = observe(unit(timeout=remaining()), previous_workers=before['workers'])
            if current['identity'] != before['identity']:
                raise RuntimeError('Nginx master changed during reload; completion was not confirmed')
            remaining()
            if (current['workers'] and not current['workers'].intersection(before['workers'])
                    and current['listeners']):
                return
            time.sleep(min(.025, remaining()))
    except subprocess.TimeoutExpired:
        raise RuntimeError('Nginx reload was not confirmed within its native TimeoutStartSec') from None
