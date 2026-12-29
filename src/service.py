"""Manage a single native Varnish instance, scoped VCL and Hestia routing."""
import datetime
import copy
import grp
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import socket
import stat
import subprocess
import time

from files import write, write_json, trusted
import transaction
import base64
from inventory import collect
from registry import desired_state, locked_store
import routing
import browser_cache
import hosting_timeouts
import profile_settings
import progress
import cookie_policy
import cookie_admin
import cookie_bridge
import cookie_control
import cookie_execution
import cookie_defaults
import aggressive
import cache_behavior
import cms_inventory
import legacy_cms
import parallel_esi_state
from vcl import render, PROFILES

CONFIG = Path('/etc/varnish-for-hestia')
STORE = Path('/var/lib/varnish-for-hestia')
ACTIVE = CONFIG / 'active.vcl'


def verify_native_unit():
    result = subprocess.run(['systemctl', 'show', 'varnish', '-p', 'ExecStart', '-p', 'ExecReload', '-p', 'Type'],
                            capture_output=True, text=True, timeout=None)
    values = dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)
    if (result.returncode or values.get('Type') != 'exec' or
            str(ACTIVE) not in values.get('ExecStart', '') or
            str(CONFIG / 'admin.secret') not in values.get('ExecStart', '') or
            str(ACTIVE) not in values.get('ExecReload', '')):
        raise RuntimeError('The effective native unit no longer uses the addon configuration')


class ApplyRolledBack(RuntimeError):
    pass


def settings():
    result = json.loads((CONFIG / 'settings.json').read_text())
    if not result.get('installed'):
        raise ValueError('Install the Varnish service addon first')
    if (STORE/'restore.json').exists():
        raise ValueError('Finish the pending restore with the README restore command')
    if (STORE / 'install.json').exists():
        raise ValueError('Finish the pending installation with the README install command')
    ports = [result.get('listen_port'), result.get('admin_port')]
    if any(type(port) is not int or not 1 <= port <= 65535 for port in ports) or ports[0] == ports[1]:
        raise ValueError('Use distinct valid native TCP ports')
    from cache_size import recover
    if recover():
        result = json.loads((CONFIG / 'settings.json').read_text())
    verify_native_unit()
    return result


def admin(config, *args, required=True, timeout=None):
    from cli import command
    result = command(config['admin_port'], CONFIG / 'admin.secret', args, timeout=timeout)
    if result.returncode and required:
        # Compiler messages can quote source containing other tenants' tokens.
        # They must never be echoed to a panel owner or a shared log.
        raise RuntimeError('Varnish operation failed; existing configuration retained')
    return result


def vcls(config):
    rows = json.loads(admin(config, 'vcl.list', '-j').stdout)
    return [row for row in rows if isinstance(row, dict) and 'name' in row]


def probe_http(config):
    """Exercise the compiled unknown-host route, without a tenant/backend hit."""
    connection = http.client.HTTPConnection('127.0.0.1', config['listen_port'], timeout=5)
    try:
        connection.request('GET', '/', headers={'Host': 'readiness-'+secrets.token_hex(16)+'.invalid',
                                               'Connection': 'close'})
        response = connection.getresponse()
        if response.status != 421 or response.reason != 'Unknown cache host':
            raise RuntimeError('The native HTTP listener did not execute the managed VCL')
    except (OSError, http.client.HTTPException):
        raise RuntimeError('The native HTTP listener is not ready') from None
    finally:
        connection.close()


def wait_healthy(config, timeout=None):
    from cli import AuthenticationError
    identity = None
    while True:
        unit = native_state()
        if unit.get('LoadState') == 'not-found' or unit.get('ActiveState') in ('failed', 'inactive', 'deactivating'):
            raise RuntimeError('The native Varnish service stopped before readiness')
        pid = unit.get('MainPID', '0')
        has_manager = pid.isdecimal() and int(pid) > 0
        manager = _process(int(pid)) if has_manager else None
        if ((not has_manager and (identity is not None or unit.get('SubState') == 'start-post')) or
                (unit.get('ActiveState') == 'active' and (not has_manager or unit.get('SubState') == 'exited')) or
                (has_manager and manager is None)):
            raise RuntimeError('The native Varnish manager exited before readiness')
        if manager is not None:
            current = (int(pid), manager['start'])
            if identity is not None and current != identity:
                raise RuntimeError('The native Varnish manager restarted before readiness')
            identity = current
        if unit.get('ActiveState') == 'activating' and not has_manager:
            time.sleep(.2)
            continue
        try:
            body = admin(config, 'status', timeout=5).stdout
        except AuthenticationError:
            raise RuntimeError('The native Varnish administrator credential is not active') from None
        except (ConnectionRefusedError, ConnectionResetError):
            time.sleep(.2)
            continue
        if body.strip() == b'Child in state running':
            probe_http(config)
            final = native_state()
            manager = _process(int(pid))
            if (final.get('MainPID') != pid or manager is None or manager['start'] != identity[1]
                    or final.get('ActiveState') not in ('active', 'activating')):
                raise RuntimeError('The native Varnish manager changed during HTTP readiness')
            return
        if body.strip() not in (b'Child in state starting',):
            if body.strip() != b'Child in state stopped' or unit.get('ActiveState') != 'activating':
                raise RuntimeError('The native Varnish child is not starting or running')
        time.sleep(.2)


def native_state():
    result = subprocess.run(['systemctl', 'show', 'varnish',
        '--property=LoadState,ActiveState,SubState,MainPID,ControlPID,ControlGroup,Job'],
        capture_output=True, text=True, timeout=None)
    if result.returncode:
        raise RuntimeError('The native Varnish unit state could not be established')
    return dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)


def _process(pid):
    """An actual PID/start identity; exited and zombie processes are terminal."""
    proc = Path('/proc')/str(pid)
    try:
        first = (proc/'stat').read_text().rsplit(')', 1)[1].split()
        if first[0] in ('Z', 'X', 'x'): return None
        command = (proc/'cmdline').read_bytes().rstrip(b'\0').split(b'\0')
        second = (proc/'stat').read_text().rsplit(')', 1)[1].split()
        if second[0] in ('Z', 'X', 'x'): return None
        if first[19] != second[19]:
            raise RuntimeError('A native process identity changed during observation')
        return dict(pid=int(pid), start=int(first[19]), ppid=int(first[1]), command=command)
    except (FileNotFoundError, ProcessLookupError):
        return None


def _unit_processes(unit):
    group = unit.get('ControlGroup') or '/system.slice/varnish.service'
    if (not group.startswith('/') or '..' in Path(group).parts or
            Path(group).name != 'varnish.service'):
        raise ValueError('The native Varnish cgroup is not owned')
    root = Path('/sys/fs/cgroup')/group.lstrip('/')
    result = {}
    if root.exists():
        if root.is_symlink(): raise ValueError('The native Varnish cgroup is linked')
        paths = list(root.rglob('cgroup.procs'))
        if not paths:
            raise RuntimeError('The native Varnish cgroup could not be observed')
        for path in paths:
            if path.is_symlink(): raise ValueError('The native Varnish cgroup is linked')
            for value in path.read_text().split():
                entry = _process(int(value))
                if entry is not None: result[entry['pid']] = entry
    for key in ('MainPID', 'ControlPID'):
        value = unit.get(key, '0')
        if not value.isdecimal(): raise ValueError('Invalid native Varnish PID')
        if int(value):
            entry = _process(int(value))
            if entry is not None: result[entry['pid']] = entry
    return result


def owned_processes(config):
    """Prove this fixed base instance; never enumerate unrelated host processes."""
    verify_native_unit()
    unit = native_state()
    if unit.get('ActiveState') != 'active' or (unit.get('Job') or '0').split()[0] != '0':
        raise RuntimeError('The native Varnish service is not stably active')
    processes = _unit_processes(unit)
    manager = processes.get(int(unit.get('MainPID', '0')))
    if manager is None: raise RuntimeError('The native Varnish manager is unavailable')
    # Compare the actual argv to this adapter's existing startup owner. This
    # also refuses attached/clustered overrides and duplicate -f/-S/-T/-n flags,
    # without inventing a second command-line parser or trusting mere substrings.
    from maintenance import service_dropin
    expected = next(line.removeprefix('ExecStart=') for line in service_dropin(config).splitlines()
                    if line.startswith('ExecStart=') and line != 'ExecStart=')
    if manager['command'] != [os.fsencode(value) for value in expected.split()]:
        raise RuntimeError('The native manager does not use the exact owned startup command')
    for path in (CONFIG/'.addon-owner', ACTIVE, CONFIG/'admin.secret'): trusted(path)
    if (CONFIG/'.addon-owner').read_text().strip() != 'varnish-for-hestia':
        raise ValueError('The native bootstrap configuration is not owned')
    # Include manager descendants, including children racing with the cgroup read.
    pending = list(processes.values())
    while pending:
        entry = pending.pop()
        path = Path('/proc')/str(entry['pid'])/'task'/str(entry['pid'])/'children'
        try: children = path.read_text().split()
        except (FileNotFoundError, ProcessLookupError): continue
        for value in children:
            child = _process(int(value))
            if child is not None and child['ppid'] == entry['pid'] and child['pid'] not in processes:
                processes[child['pid']] = child
                pending.append(child)
    return tuple((entry['pid'], entry['start']) for entry in processes.values())


def owned_vcl_sources(config, previous=None):
    """Prove every actual extra generation BEFORE recover/apply/normal prune.

    Boot belongs to the actual verified bootstrap instance, not to today's disk
    source. Never dump a possibly truncated VCL or assert boot == current ACTIVE.
    """
    owned_processes(config)
    result = {}
    rows = vcls(config)
    if sum(row.get('status') == 'active' for row in rows) != 1:
        raise RuntimeError('The actual native VCL list has no unique active generation')
    for row in rows:
        name = row['name']
        if name == 'boot': continue
        match = re.fullmatch(r'hvh_gen_([0-9a-f]{32})(?:_[0-9a-f]{8})?', name)
        if match is None:
            raise RuntimeError('An unproved additional VCL was retained; optional removal cannot discard it')
        path = CONFIG/'generations'/(name+'.vcl')
        if not path.exists() and not path.is_symlink() and previous is not None and name in previous:
            source = previous[name]
        else:
            trusted(path)
            source = path.read_bytes()
        if hashlib.sha256(source).hexdigest()[:32] != match[1]:
            raise RuntimeError('An additional loaded VCL differs from its owned source identity')
        result[name] = source
    return result


def assert_inactive():
    unit = native_state()
    if (unit.get('ActiveState') not in ('inactive', 'failed') and unit.get('LoadState') != 'not-found'):
        raise RuntimeError('The native Varnish service is active or transitioning')
    if (unit.get('Job') or '0').split()[0] != '0' or _unit_processes(unit):
        raise RuntimeError('The native Varnish unit still has a process or pending job')
    # Native default -n, matching the actual fixed Hestia ExecStart above. A
    # removed executable is irrelevant: a live instance can outlast its binary.
    instance = Path('/var/lib/varnish')/socket.gethostname()
    if instance.exists() or instance.is_symlink():
        trusted(instance, True)
        pidfile = instance/'_.pid'
        if pidfile.exists() or pidfile.is_symlink():
            trusted(pidfile)
            value = pidfile.read_text().strip()
            if not value.isdecimal(): raise ValueError('Invalid native cache-instance PID')
            entry = _process(int(value))
            if entry is not None and entry['command'] and Path(os.fsdecode(entry['command'][0])).name == 'varnishd':
                raise RuntimeError('A native cache-instance process is still alive')


def assert_optional_inactive(expected_source, candidates):
    assert_inactive()
    if ACTIVE.exists() or ACTIVE.is_symlink():
        trusted(ACTIVE)
        source = ACTIVE.read_bytes()
        if source != expected_source or re.search(rb'\bimport\s+pesi\b', source):
            raise RuntimeError('An unproved optional ESI startup reference remains')


def activate_committed_serial(config, previous_sources):
    """Ordinary apply/load/use/prune, with no route or application mutation."""
    sources = owned_vcl_sources(config, previous_sources)
    trusted(STORE/'applied.json')
    state = json.loads((STORE/'applied.json').read_text())
    apply(state, state, {}, config, changes=[], parallel_publish=False, native_only=True, _retiring=True)
    sources.update(owned_vcl_sources(config, sources))
    active = next(row['name'] for row in vcls(config) if row['status'] == 'active')
    prune(config, [active])
    return sources


def assert_optional_unloaded(config, expected_source, candidates, previous_sources):
    """Only an observed owned remaining reference can require ONE restart."""
    if re.search(rb'\bimport\s+pesi\b', expected_source):
        raise RuntimeError('The committed retirement policy still imports optional ESI')
    paths = {path for build in candidates for path in build['paths']}
    inodes = {(os.major(dev), os.minor(dev), ino) for build in candidates for dev, ino in build['inodes']}
    hashes = {build['moduleSha256'] for build in candidates}
    def observe():
        sources = owned_vcl_sources(config, previous_sources)
        active = next(row['name'] for row in vcls(config) if row['status'] == 'active')
        if sources.get(active) != expected_source:
            raise RuntimeError('The actual active VCL is not the committed serial policy')
        retained = False
        for source in sources.values():
            for match in re.finditer(rb'^\s*import\s+pesi\b([^;]*);', source, re.M):
                imported = re.fullmatch(rb'\s+from\s+("(?:[^"\\]|\\.)*")\s*', match[1])
                if imported is None or json.loads(imported[1]) not in paths:
                    raise RuntimeError('An unproved optional ESI VCL import was retained')
                retained = True
        processes = owned_processes(config)
        for pid, start in processes:
            proc = Path('/proc')/str(pid)
            for line in (proc/'maps').read_text().splitlines():
                fields = line.split(maxsplit=5)
                if len(fields) < 6: continue
                path = fields[5].removesuffix(' (deleted)')
                major, minor = fields[3].split(':')
                identity = (int(major, 16), int(minor, 16), int(fields[4]))
                if identity in inodes:
                    retained = True
                elif path in paths or re.search(r'(?:^|/)(?:libvmod_|_vmod_)pesi(?:[.\-]|$)', path):
                    # Varnish caches copies, sometimes unlinks them while still
                    # mapped. Read that exact scoped mapping, not a pathname
                    # replacement; unknown optional mappings never grant restart.
                    mapped = proc/'map_files'/fields[0]
                    with mapped.open('rb') as stream:
                        info = os.fstat(stream.fileno())
                        if ((os.major(info.st_dev), os.minor(info.st_dev), info.st_ino) != identity or
                                not stat.S_ISREG(info.st_mode) or
                                hashlib.file_digest(stream, 'sha256').hexdigest() not in hashes):
                            raise RuntimeError('An unproved optional native mapping was retained')
                    retained = True
            current = _process(pid)
            if current is None or current['start'] != start:
                raise RuntimeError('The native Varnish process changed during the unload check')
        return processes, retained
    previous, retained = observe()
    if not retained: return
    routing.run('systemctl', 'restart', 'varnish')
    wait_healthy(config)
    previous_sources.update(activate_committed_serial(config, previous_sources))
    for pid, start in previous:
        current = _process(pid)
        if current is not None and current['start'] == start:
            raise RuntimeError('A previous native Varnish process still retains optional code')
    if observe()[1]:
        raise RuntimeError('An owned reference still retains optional ESI after restart')


def purge(config, site):
    if not re.fullmatch(r'[0-9a-f]{32}', site['id']):
        raise ValueError('Invalid site scope')
    admin(config, 'ban', 'obj.http.X-HVH-Site', '==', site['id'])


def prune(config, keep_names):
    # Only our generations are discarded; native reloads/other admin programs
    # are left alone. Busy generations can remain until the next reconciliation.
    rows = vcls(config)
    keep = set(keep_names)
    for row in rows:
        name = row['name']
        if row['status'] == 'active' or name in keep or not name.startswith('hvh_gen_'):
            continue
        admin(config, 'vcl.discard', name, required=False)
    used = {row['name'] for row in vcls(config)} | keep
    for file in (CONFIG / 'generations').glob('hvh_gen_*.vcl'):
        if file.stem not in used and not file.is_symlink():
            file.unlink()


def apply(state, previous, inventory, config, changes=None, cookie_ops=None, journal=None,
          *, parallel_publish=True, native_only=False, _retiring=False):
    # Root maintenance may change optional delivery on stored sites without
    # touching panel routes, inventory, web services or application settings.
    if _retiring and not native_only:
        raise ValueError('Optional ESI retirement is root native-only maintenance')
    if native_only:
        if changes not in (None, []) or cookie_ops:
            raise ValueError('Native-only maintenance cannot change routes or applications')
        changes = []
    elif changes is None:
        progress.stage('Preparing managed proxy routes')
        changes = routing.plan(state, inventory, config)
    progress.stage('Rendering the Varnish policy')
    parallel = parallel_esi_state.candidate(state, config, STORE,
        runtime_root=CONFIG/'parallel-esi', publish=parallel_publish, _retiring=_retiring)
    program = render(state, config, parallel=parallel)
    digest = hashlib.sha256(program.encode()).hexdigest()
    base_name = 'hvh_gen_' + digest[:32]
    rows = vcls(config)
    reusable = [row['name'] for row in rows if row['status'] in ('active', 'available') and
                (row['name'] == base_name or row['name'].startswith(base_name + '_'))]
    name = reusable[-1] if reusable else base_name + '_' + secrets.token_hex(4)
    while not reusable and name in {row['name'] for row in rows}:
        name = base_name + '_' + secrets.token_hex(4)
    old_name = next(row['name'] for row in rows if row['status'] == 'active')
    active_bytes = ACTIVE.read_bytes()
    # Our immutable generation names identify the complete rendered program.
    # A boot/external reload name has no such identity, and restored disk bytes
    # cannot prove what is running. Adopt the compiled managed generation once;
    # subsequent reconciliations reuse its digest name. Do not dump runtime VCL:
    # native vcl.show can truncate a valid multi-site program (CLIS_TRUNCATED).
    needs_activation = not (old_name == base_name or old_name.startswith(base_name + '_'))
    if not needs_activation:
        name = old_name
    candidate = CONFIG / 'generations' / (name + '.vcl')
    if needs_activation and name not in {row['name'] for row in rows}:
        write(candidate, program, 0o640, grp.getgrnam('varnish').gr_gid)
        try:
            progress.stage('Compiling candidate VCL with native Varnish')
            admin(config, 'vcl.load', name, str(candidate))
        except Exception:
            candidate.unlink(missing_ok=True)
            raise ApplyRolledBack('VCL compilation failed; current service retained') from None
    routing_undo = None
    try:
        if cookie_ops:
            progress.stage('Applying connected WordPress cookie policies')
            cookie_bridge.commit(cookie_ops, lambda: journal())
        if journal:
            journal(local_started=True)
        if needs_activation:
            progress.stage('Activating the compiled VCL')
            admin(config, 'vcl.use', name)
        progress.stage('Checking native child and HTTP readiness before proxy route changes')
        wait_healthy(config)
        if native_only:
            route_result = {'route_updates': 0, 'apache_updated': False}
        else:
            route_result, routing_undo = routing.apply(changes, routing.apache_config(inventory, config['origin_port']))
        old_sites = {site['id']: site for owner in (previous or {}).get('owners', {}).values() for site in owner['sites'].values()}
        old_profiles = copy.deepcopy(previous or {})
        profile_settings.consolidate(old_profiles)
        old_rules = profile_settings.choices(old_profiles)['rules']
        old_site_rules = {site['id']: old_rules[site['profile']]
                          for owner in old_profiles.get('owners', {}).values()
                          for site in owner['sites'].values()}
        new_rules = profile_settings.choices(state)['rules']
        progress.stage('Checking which site caches need invalidation')
        current_ids = set()
        invalidated = 0
        execution = cookie_execution.projections()
        for owner in state['owners'].values():
            for site in owner['sites'].values():
                current_ids.add(site['id'])
                old = old_sites.get(site['id'])
                if old and (any(old[key] != site[key] for key in ('enabled', 'profile', 'custom_recv', 'custom_backend_response')) or
                            old.get('bypass_cookies', []) != site.get('bypass_cookies', []) or
                            cache_behavior.execution(old) != cache_behavior.execution(site) or
                            any(operation['site_id'] == site['id'] and operation['base_digest'] != operation['target_digest']
                                for operation in (cookie_ops or [])) or
                            cookie_defaults.changed(previous,state,site['profile'],old['profile']) or
                            execution((previous or {}).get('cookie_policies'), old.get('cookie_policies'),old['profile']) !=
                            execution(state.get('cookie_policies'), site.get('cookie_policies'),site['profile']) or
                            old['settings'].get('routing_active') != site['settings'].get('routing_active') or
                            old_site_rules[site['id']] != new_rules[site['profile']]):
                    purge(config, site); invalidated += 1
        for sid in set(old_sites) - current_ids:
            purge(config, old_sites[sid]); invalidated += 1
        if active_bytes != program.encode():
            write(ACTIVE, program, 0o640, grp.getgrnam('varnish').gr_gid)
    except Exception as failure:
        try:
            if routing_undo is not None:
                routing.rollback(*routing_undo)
        finally:
            if needs_activation:
                admin(config, 'vcl.use', old_name)
                admin(config, 'vcl.discard', name, required=False)
            write(ACTIVE, active_bytes, 0o640, grp.getgrnam('varnish').gr_gid)
        # A failed route rollback must retain the native recovery phase. Only
        # clear it after routes, runtime VCL and durable source were restored.
        if journal:
            journal(local_started=False)
        error = ApplyRolledBack('Apply failed; previous Varnish and web settings were restored')
        if isinstance(failure, cookie_control.ControlError):
            error.cookie_control_error = failure
        raise error from None
    progress.stage('Removing unused addon VCL generations')
    prune(config, [name, old_name])
    return dict(route_result, vcl_activated=needs_activation, invalidated_sites=invalidated, generation=digest)


def transaction_paths():
    return [ACTIVE, STORE/'desired.json', STORE/'applied.json']


def record_cookie_rollback(operations):
    preserved=cookie_bridge.preserved_newer(operations)
    if preserved:
        write_json(STORE/'last-cookie-rollback.json',{'preserved':preserved,
            'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
    return preserved


def recover_pending(config_override=None, cookie_report=None, *, native_sources=None, native_only=False):
    record = transaction.read(STORE, transaction_paths())
    if native_only or (record is not None and record['extra'].get('native_only') is True):
        if any((STORE/name).exists() or (STORE/name).is_symlink()
               for name in ('resize.json', 'install.json', 'restore.json')):
            raise RuntimeError('Finish unrelated pending maintenance before optional ESI recovery')
        if record is not None and record['extra'].get('native_only') is not True:
            raise RuntimeError('Finish the unrelated pending apply before optional ESI recovery')
    else:
        from cache_size import recover
        recover()
    if record is None:
        return False
    extra = record['extra']
    if extra.get('native_only') is True:
        # Optional root maintenance has no route/application changes to undo.
        # In particular its recovery must not restart a quiet base service.
        config = config_override
        if extra.get('local_started'):
            if config is None:
                trusted(CONFIG/'settings.json')
                config = json.loads((CONFIG/'settings.json').read_text())
            owned_vcl_sources(config, native_sources)
        transaction.restore_files(record)
        if extra.get('local_started'):
            trusted(STORE/'applied.json')
            state = json.loads((STORE/'applied.json').read_text())
            apply(state, state, {}, config, changes=[], parallel_publish=False, native_only=True)
        transaction.finish(STORE)
        return True
    def persist():
        write_json(STORE/'apply.json', record)
    cookie_bridge.rollback(extra.get('cookie_operations', []), persist)
    preserved=record_cookie_rollback(extra.get('cookie_operations', []))
    if cookie_report is not None:cookie_report.extend(preserved)
    transaction.restore_files(record)
    legacy_cms.restore(extra.get('cms_resolver'))
    before = base64.b64decode(extra['apache']) if extra['apache'] is not None else None
    if extra.get('local_started', True):
        routing.rollback(extra['routes'], before)
        # A remote-only failure never requires restarting native services.
        # After a reboot the old management generation name need not exist.
        routing.run('systemctl', 'restart', 'varnish')
        wait_healthy(settings() if config_override is None else config_override)
    transaction.finish(STORE)
    return True


def reconcile(hestia, mutation=None, config_override=None, cookie_scope=None, cms_scope=None):
    # Only root-side installation code supplies the override while the public
    # bridge remains unavailable until installation commits.
    recover_pending(config_override)
    config = settings() if config_override is None else config_override
    inventory = collect(hestia)
    with locked_store(STORE) as desired_path:
        old = json.loads(desired_path.read_text()) if desired_path.exists() else None
        state = desired_state(old, inventory, 'varnish')
        cookie_bridge.reconcile_inventory(state)
        progress.stage('Reading native Nginx timeout settings')
        hosting_timeouts.refresh(state)
        browser_cache.defaults(state)
        if mutation:
            mutation(state, config)
        changed_cms=cms_inventory.changed_roots(state,inventory)
        effective_cms_scope='all' if cms_scope=='all' else changed_cms | set(cms_scope or [])
        if effective_cms_scope:
            progress.stage('Detecting CMS installations and configured private routes')
            cms_inventory.refresh(state,inventory,hestia,effective_cms_scope)
        applied_path = STORE / 'applied.json'
        previous = json.loads(applied_path.read_text()) if applied_path.exists() else None
        progress.stage('Preparing managed proxy routes')
        changes = routing.plan(state, inventory, config)
        render(state, config)
        force_sites = {state['owners'][owner]['sites'][domain]['id'] for owner, domain in (cookie_scope or [])} if cookie_scope != 'all' else set()
        cookie_ops = cookie_bridge.plan(state, previous, force=cookie_scope == 'all', force_sites=force_sites)
        cookie_bridge.inspect(cookie_ops)
        apache = routing.APACHE.read_bytes() if routing.APACHE.exists() else None
        extra = {'routes': changes, 'cookie_operations': cookie_ops, 'local_started': False,
                 'cms_resolver':legacy_cms.snapshot(),
                 'apache': base64.b64encode(apache).decode() if apache is not None else None}
        transaction.begin(STORE, transaction_paths(), extra)
        def journal(**updates):
            extra.update(updates)
            record = transaction.read(STORE, transaction_paths())
            record['extra'] = extra
            write_json(STORE/'apply.json', record)
        try:
            cookie_bridge.prepare(cookie_ops, journal)
            result = apply(state, previous, inventory, config, changes=changes, cookie_ops=cookie_ops, journal=journal)
            legacy_cms.retire()
            progress.stage('Committing desired and applied configuration')
            if old != state:
                write_json(desired_path, state)
            if previous != state:
                write_json(applied_path, state)
        except ApplyRolledBack as failure:
            cookie_bridge.rollback(cookie_ops, journal)
            legacy_cms.restore(extra.get('cms_resolver'))
            transaction.finish(STORE)
            if record_cookie_rollback(cookie_ops):
                original=getattr(failure,'cookie_control_error',failure)
                raise cookie_control.ControlError(str(original)+' A newer WordPress policy was preserved while aborting this change.') from None
            if hasattr(failure, 'cookie_control_error'):
                raise failure.cookie_control_error from None
            raise
        except Exception as failure:
            preserved=[]
            recover_pending(config_override,cookie_report=preserved)
            if preserved:
                cause=str(failure) if isinstance(failure,cookie_control.ControlError) else 'The change failed.'
                raise cookie_control.ControlError(cause+' A newer WordPress policy was preserved while aborting this change.') from None
            raise
        transaction.finish(STORE)
        write_json(STORE / 'last-run.json', {'ok': True, 'checked_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), **result})
        return state, config, result


def request(hestia, owner_name, action, payload):
    domain = payload.get('domain')
    def mutate(state, config):
        owner = state['owners'][owner_name]
        if domain is not None and domain not in owner['sites']:
            raise ValueError('Domain is not owned by this account')
        if action in ('toggle-account', 'toggle-site'):
            if not isinstance(payload.get('enabled'), bool):
                raise ValueError('Expected an enable/disable choice')
            if action == 'toggle-account':
                owner['enabled'] = payload['enabled']
            else:
                owner['sites'][domain]['enabled'] = payload['enabled']
        elif action == 'configure-site':
            site = owner['sites'][domain]
            if payload.get('profile') not in PROFILES:
                raise ValueError('Invalid Varnish profile')
            if 'parallel_esi' in payload:
                if type(payload['parallel_esi']) is not bool:
                    raise ValueError('Expected a parallel ESI enable/disable choice')
                site['parallel_esi'] = payload['parallel_esi']
            site.update(profile=payload['profile'], custom_recv=payload.get('custom_recv', ''),
                        custom_backend_response=payload.get('custom_backend_response', ''))
        elif action == 'configure-browser-cache':
            browser_cache.change(state, payload, owner['sites'][domain])
        elif action == 'configure-cache-policy':
            cache_behavior.change(owner['sites'][domain],payload)
        elif action == 'configure-cookie-policies':
            owner['sites'][domain]['cookie_policies'] = cookie_admin.normalize(payload.get('cookie_policies'))
            if 'cookie_integration' in payload:
                import cookie_control
                site = owner['sites'][domain]
                try:
                    site['cookie_integration'] = cookie_control.integration(payload['cookie_integration'], domain, site.get('aliases', []))
                    site.pop('cookie_integration_notice',None)
                except ValueError as error:
                    raise cookie_admin.CookieChoiceError(str(error)) from None
        elif action == 'token':
            value = payload.get('password')
            if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{12,}', value):
                raise ValueError('Purge tokens need at least 12 letters, digits, underscore or hyphen')
            owner['sites'][domain]['token'] = value
    if action not in ('status', 'credentials', 'toggle-account', 'toggle-site', 'configure-site', 'configure-browser-cache', 'configure-cache-policy', 'refresh-cms', 'token', 'flush', 'cookie-policies', 'configure-cookie-policies'):
        raise ValueError('Unsupported Varnish action')
    if action in ('credentials', 'toggle-site', 'configure-site', 'configure-browser-cache', 'configure-cache-policy', 'refresh-cms', 'token', 'flush', 'cookie-policies', 'configure-cookie-policies') and not isinstance(domain, str):
        raise ValueError('Select a site')
    if action == 'configure-cookie-policies':
        state, config, result = reconcile(hestia, mutate, cookie_scope={(owner_name,domain)})
    elif action in ('configure-cache-policy','refresh-cms'):
        state, config, result = reconcile(hestia, mutate, cms_scope={(owner_name,domain)})
    else:
        state, config, result = reconcile(hestia, mutate)
    owner = state['owners'][owner_name]
    if domain is not None and domain not in owner['sites']:
        raise ValueError('Domain is not owned by this account')
    if action in ('cookie-policies', 'configure-cookie-policies'):
        from cookie_views import view
        response = view(state, owner_name, domain)
        response['cookie_policy_saved'] = action == 'configure-cookie-policies'
        return response
    parallel = parallel_esi_state.candidate(state, config, STORE, runtime_root=CONFIG/'parallel-esi')
    parallel_status = parallel['states']
    if any(value['effective'] for value in parallel_status.values()):
        expected = render(state, config, parallel=parallel)
        active = next((row['name'] for row in vcls(config) if row['status'] == 'active'), None)
        running = b'running' in admin(config, 'status', required=False).stdout
        parallel_status = parallel_esi_state.observed(parallel, expected, active, running)
    response = {'ok': True, 'owner': owner_name, 'enabled': owner['enabled'],
                'allowed': owner['package'] not in config.get('denied_packages', []) and
                           (config.get('allowed_packages') is None or owner['package'] in config['allowed_packages']),
                'sites': [{'domain': name, 'aliases': site['aliases'], 'suspended': site['suspended'],
                           'enabled': site['enabled'], 'profile': site['profile'],
                           'parallel_esi': site.get('parallel_esi', False),
                           'parallel_esi_status': parallel_status[site['id']],
                           'custom_recv': site['custom_recv'], 'custom_backend_response': site['custom_backend_response'],
                           **aggressive.settings(site),
                           'custom_private_paths':site.get('custom_private_paths',[]),
                           'cms_installations':site.get('cms_installations',[]),
                           'cms_excluded_directories':site.get('cms_excluded_directories',[]),
                           'cms_discovery':site.get('cms_discovery'),
                           'browser_cache': browser_cache.selected(site, state),
                           'browser_cache_override': site.get('browser_cache'),
                           'routing_active': site['settings'].get('routing_active', False)}
                          for name, site in sorted(owner['sites'].items())]}
    if action == 'credentials':
        response['connection'] = {'host': '127.0.0.1', 'port': config['listen_port'],
                                  'domain': domain, 'token': owner['sites'][domain]['token'],
                                  'header': 'X-Hestia-Varnish-Token', 'ultracache_header': 'X-UltraCache-Token'}
    if action == 'flush':
        purge(config, owner['sites'][domain]); response['purged'] = True
    return response
