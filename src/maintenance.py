"""Private configuration archives, cold restore and native route restoration."""
import base64
import copy
import datetime
import grp
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile

from files import write, write_json, ensure_owned_directory, trusted
from inventory import collect
from registry import desired_state, locked_store
from vcl import render
import routing
import service
import deployment
import transaction
import repository
import cookie_bridge
import cookie_control
import legacy_cms

ID = 'varnish-for-hestia'
INSTALL = Path('/opt') / ID
ROUTE = Path('/usr/local/hestia/web/plugins/varnish')
BRIDGE = Path('/usr/local/hestia/bin/v-varnish-hestia')
DROPIN = Path('/etc/systemd/system/varnish.service.d/zz-varnish-for-hestia.conf')
CRON = Path('/etc/cron.d') / ID
MARKER = '# Managed by ' + ID


def root_only():
    if os.geteuid() != 0 or os.environ.get('SUDO_USER') == 'hestiaweb':
        raise ValueError('This command requires an administrator root shell')


def remove_parallel_esi():
    """Retire optional pESI under manage.py's ONE existing operation lock.

    No inventory reconciliation, application calls, route changes, package
    uninstall or service enable/start. Ordinary native apply owns serial VCL.
    """
    import parallel_esi_state
    import parallel_esi_storage
    root_only()
    unit = service.native_state()
    active = unit.get('ActiveState') == 'active'
    if not active: service.assert_inactive()
    for name in ('install.json', 'restore.json', 'resize.json'):
        if (service.STORE/name).exists() or (service.STORE/name).is_symlink():
            raise RuntimeError('Finish the unrelated pending installation, restore or resize before optional ESI removal')
    record = transaction.read(service.STORE, service.transaction_paths())
    pending = record is not None
    if pending and record['extra'].get('native_only') is not True:
        raise RuntimeError('Finish the unrelated pending apply before optional ESI removal')
    if pending and not active:
        raise RuntimeError('Recovery is required before optional ESI removal; the inactive service was not started')
    sources = {}
    config_path = service.CONFIG/'settings.json'
    config = None
    if config_path.exists() or config_path.is_symlink():
        trusted(config_path)
        config = json.loads(config_path.read_text())
    if active:
        if config is None: raise RuntimeError('The active native service has no owned addon settings')
        # Prove additional generations before recovery's normal prune can touch
        # them; retain actual proved bytes through discarded-but-busy states.
        sources.update(service.owned_vcl_sources(config))
        if pending:
            service.recover_pending(config_override=config, native_sources=sources, native_only=True)
            trusted(config_path)
            config = json.loads(config_path.read_text())
            sources.update(service.owned_vcl_sources(config, sources))
        service.owned_processes(config)
    state_paths = (service.STORE/'desired.json', service.STORE/'applied.json')
    states = {}
    for path in state_paths:
        if path.exists() or path.is_symlink():
            trusted(path)
            value = json.loads(path.read_text())
            if value.get('schema') != 1 or value.get('kind') != 'varnish' or not isinstance(value.get('owners'), dict):
                raise ValueError('Unsupported stored Varnish state')
            states[path] = value
    applied_path = state_paths[1]
    if (active or service.ACTIVE.exists() or service.ACTIVE.is_symlink()) and (applied_path not in states or config is None):
        raise RuntimeError('The startup policy has no committed addon state; optional files were retained')
    updated = copy.deepcopy(states)
    disabled = 0
    for state in updated.values():
        # Preserve desired vs applied differences and retired slots. Only this
        # explicit switch changes; never discover or rewrite account inventory.
        owners = [*state['owners'].values(), *state.get('retired', [])]
        for owner in owners:
            for site in [*owner.get('sites', {}).values(), *owner.get('retired_sites', [])]:
                disabled += int(site.get('parallel_esi') is True)
                site['parallel_esi'] = False
    if active:
        transaction.begin(service.STORE, service.transaction_paths(),
                          {'native_only': True, 'local_started': False})
        def journal(**updates):
            record = transaction.read(service.STORE, service.transaction_paths())
            record['extra'].update(updates)
            write_json(service.STORE/'apply.json', record)
        try:
            for path, state in updated.items():
                if states[path] != state: write_json(path, state)
            sources.update(service.owned_vcl_sources(config, sources))
            service.apply(updated[applied_path], states[applied_path], {}, config,
                          changes=[], journal=journal, parallel_publish=False, native_only=True, _retiring=True)
            sources.update(service.owned_vcl_sources(config, sources))
            transaction.finish(service.STORE)
        except Exception:
            service.recover_pending(config_override=config, native_sources=sources, native_only=True)
            raise
    else:
        # Each switch-only write is atomic and retryable. No active native
        # transaction may be recovered by starting an inactive/uninstalled base.
        for path, state in updated.items():
            if states[path] != state: write_json(path, state)

    def finalize():
        # Use the same committed startup owner both before and after deletion.
        # No nested operation lock, no publication of the retiring .so.
        parallel_esi_state._prepare_boot_locked(service.STORE, service.CONFIG,
            _retiring=True)
        if active:
            sources.update(service.activate_committed_serial(config, sources))
        if service.ACTIVE.exists() or service.ACTIVE.is_symlink():
            trusted(service.ACTIVE)
            source = service.ACTIVE.read_bytes()
            if re.search(rb'\bimport\s+pesi\b', source):
                raise RuntimeError('The committed startup policy still imports optional ESI')
            return source
        return None

    expected = finalize()
    report = None
    try:
        report = parallel_esi_storage.retire(service.STORE, service.CONFIG/'parallel-esi',
            trusted=trusted, assert_unloaded=(
                lambda candidates: service.assert_optional_unloaded(config, expected, candidates, sources)) if active else (
                lambda candidates: service.assert_optional_inactive(expected, candidates)))
    except (OSError, ValueError, RuntimeError) as error:
        # Shared preflight failures precede deletion. Keep a truthful incomplete
        # root report and still refresh metadata from what actually remains.
        report = dict(complete=False, removed=[], already_absent=[], retained=[], error=str(error))
    try:
        final_source = finalize()
        if active:
            current = next(row['name'] for row in service.vcls(config) if row['status'] == 'active')
            if service.owned_vcl_sources(config, sources).get(current) != final_source:
                raise RuntimeError('The actual active VCL differs from the final committed serial policy')
        else:
            service.assert_optional_inactive(final_source, ())
    except (OSError, ValueError, RuntimeError) as error:
        report['complete'] = False
        report['finalization_error'] = str(error)
    return dict(report, ok=report['complete'], operation='remove-parallel-esi',
                disabled_stored_choices=disabled, native_service_was_active=active)


def private_path(value):
    path = Path(value)
    if not path.is_absolute() or path.name in ('.', '..') or path.parent.resolve() != path.parent:
        raise ValueError('Use an absolute backup path without symlinks')
    info = path.parent.stat()
    if info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077:
        raise ValueError('Backup parent must be root-owned and mode 700')
    if any(path.is_relative_to(p) for p in (service.CONFIG, service.STORE, INSTALL, ROUTE)):
        raise ValueError('Keep recovery archives outside addon directories')
    return path


def digest(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def validate(payload):
    config, state = payload['settings'], copy.deepcopy(payload['desired'])
    if (config.get('schema') != 1 or any(type(config.get(key)) is not int or not 1 <= config[key] <= 65535 for key in ('listen_port', 'admin_port')) or
            config['listen_port'] == config['admin_port'] or
            not isinstance(config.get('memory_mb'), int) or config['memory_mb'] <= 0 or
            state.get('schema') != 1 or state.get('kind') != 'varnish'):
        raise ValueError('Unsupported addon configuration')
    secret = base64.b64decode(payload['admin_secret'], validate=True)
    if not secret or b'\0' in secret:
        raise ValueError('Invalid administrator secret in archive')
    import profile_settings
    profile_settings.consolidate(state)
    from cookie_migration import migrate_state
    migrate_state(state)
    from cookie_bridge import validate as validate_cookies
    validate_cookies(state)
    render(state, config)
    if payload.get('repository') is not None:
        repository.validate(payload['repository'])
    for owner, row in state['owners'].items():
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', owner):
            raise ValueError('Invalid archived owner')
        for site in row['sites'].values():
            original = site['settings'].get('original_template', 'default')
            if original and (not re.fullmatch(r'[A-Za-z0-9_.-]+', original) or original.startswith(routing.NAME)):
                raise ValueError('Archive must contain an independent original proxy template')
    return secret


def backup(value):
    root_only()
    destination = private_path(value)
    service.recover_pending()
    with locked_store(service.STORE):
        payload = {'settings': service.settings(),
                   'desired': json.loads((service.STORE / 'desired.json').read_text()),
                   'admin_secret': base64.b64encode((service.CONFIG / 'admin.secret').read_bytes()).decode(),
                   'repository': repository.current()}
        validate(payload)
        archive = {'schema': 1, 'addon': ID, 'service_version': subprocess.check_output(['dpkg-query','-W','-f=${Version}','varnish'],text=True).strip(),
                   'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   'cache_data_included': False, 'payload': payload, 'sha256': digest(payload)}
        fd = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'w') as stream:
            json.dump(archive, stream, sort_keys=True, indent=2)
            stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
    return {'ok': True, 'operation': 'backup', 'accounts': len(payload['desired']['owners']), 'cache_data_included': False}


def read_backup(value):
    path = private_path(value)
    info = path.stat()
    if path.is_symlink() or not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o077:
        raise ValueError('Archive must be a private root-owned regular file')
    archive = json.loads(path.read_text())
    if (archive.get('schema') != 1 or archive.get('addon') != ID or
            archive.get('sha256') != digest(archive['payload'])):
        raise ValueError('Unsupported or damaged archive')
    validate(archive['payload'])
    return archive['payload']


def check_integration():
    deployment.check()
    for path in (ROUTE, service.CONFIG):
        if path.is_symlink() or path.resolve() != path or (path.exists() and
                (not (path / '.addon-owner').is_file() or (path / '.addon-owner').read_text().strip() != ID)):
            raise ValueError('Refusing an unmanaged addon directory')
    for path in (BRIDGE, DROPIN, CRON, routing.APACHE):
        if path.is_symlink() or (path.exists() and MARKER not in path.read_text()):
            raise ValueError('Refusing an unmanaged integration file')
    if service.STORE.is_symlink() or service.STORE.resolve() != service.STORE:
        raise ValueError('Refusing an unmanaged state path')
    record = repository.current()
    if record is not None:
        repository.check_paths(record)


def service_dropin(config):
    return (MARKER + '\n[Unit]\nStartLimitIntervalSec=900\nStartLimitBurst=3\n'
          '[Service]\nType=exec\nPIDFile=\nRestart=on-failure\nRestartSec=5\nTimeoutStartSec=0\nExecStart=\n'
          # Only root preparation needs to publish the SDK module and boot VCL.
          # Keep the native package's filesystem sandbox on the actual daemon.
          'ExecCondition=+/usr/bin/python3 -I '+str(INSTALL/'tools/prepare-cookie-module.py')+'\n'
          'ExecStart=/usr/sbin/varnishd -F -a 127.0.0.1:' + str(config['listen_port']) + ' -T 127.0.0.1:' + str(config['admin_port']) + ' -f ' + str(service.ACTIVE) +
          ' -S ' + str(service.CONFIG / 'admin.secret') + ' -p feature=+http2,+esi_ignore_other_elements -s malloc,' + str(config['memory_mb']) + 'm\n'
          'ExecStartPost=/usr/bin/python3 -I '+str(INSTALL/'tools/check-service-ready.py')+'\n'
          'ExecReload=\nExecReload=/usr/sbin/varnishreload -p hvh_reload -m 2 ' + str(service.ACTIVE) + '\n')


def configure_esi(config):
    """Enable attribute includes now and on future starts, without a restart."""
    if DROPIN.is_symlink() or DROPIN.parent.resolve() != DROPIN.parent:
        raise ValueError('Refusing an unmanaged native service path')
    expected = service_dropin(config).encode()
    previous = DROPIN.read_bytes() if DROPIN.exists() else None
    if previous is not None and MARKER.encode() not in previous:
        raise ValueError('Refusing an unmanaged native service file')
    changed = previous != expected
    try:
        if changed:
            write(DROPIN, expected, 0o644)
            routing.run('systemctl', 'daemon-reload')
        # Native incremental flag syntax retains other enabled feature flags.
        service.admin(config, 'param.set', 'feature', '+esi_ignore_other_elements')
    except Exception:
        if changed:
            if previous is None:
                DROPIN.unlink(missing_ok=True)
            else:
                write(DROPIN, previous, 0o644)
            routing.run('systemctl', 'daemon-reload')
        raise


def integration_files(source, config):
    DROPIN.parent.mkdir(parents=True, exist_ok=True)
    write(DROPIN, service_dropin(config), 0o644)
    install_cron()


def install_cron():
    if CRON.is_symlink() or (CRON.exists() and MARKER not in CRON.read_text()):
        raise ValueError('Refusing an unmanaged addon cron file')
    write(CRON, MARKER + '\nSHELL=/bin/sh\nPATH=/usr/sbin:/usr/bin:/sbin:/bin\n'
          '* * * * * root /usr/local/hestia/bin/v-varnish-hestia reconcile >/dev/null 2>&1\n', 0o644)



def restore_paths():
    return [service.CONFIG/name for name in ('settings.json','active.vcl','admin.secret')] + [
        service.STORE/name for name in ('desired.json','applied.json')] + [DROPIN,CRON]


def recover_restore():
    record=transaction.read(service.STORE,restore_paths(),filename='restore.json')
    if record is None:return
    extra=record['extra']
    legacy_cms.restore(extra.get('cms_resolver'))
    def persist():
        write_json(service.STORE/'restore.json', record)
    cookie_bridge.rollback(extra.get('cookie_operations', []), persist)
    service.record_cookie_rollback(extra.get('cookie_operations', []))
    if not extra.get('local_started', True):
        transaction.restore_files(record)
        if not extra['installed']:
            # These paths were created and ownership-checked before staging.
            # No native service/code changes took place in this phase.
            if service.CONFIG.exists():shutil.rmtree(service.CONFIG)
        transaction.finish(service.STORE,filename='restore.json')
        return
    routing.run('systemctl','stop','varnish')
    repository.restore(extra['repository'])
    transaction.restore_files(record)
    before=base64.b64decode(extra['apache']) if extra['apache'] is not None else None
    routing.rollback(extra['routes'],before)
    routing.run('systemctl','daemon-reload')
    if extra['installed']:
        subprocess.run(['systemctl','reset-failed','varnish'],capture_output=True,timeout=None)
        routing.run('systemctl','start','varnish');service.wait_healthy(extra['config'])
        deployment.rollback()
    else:
        for path in (ROUTE,service.CONFIG):
            if path.exists():shutil.rmtree(path)
        deployment.remove()
        for path in service.STORE.iterdir():
            if path.name not in ('registry.lock','restore.json') and path.is_file():path.unlink()
    transaction.finish(service.STORE,filename='restore.json')


def restore(value, hestia, source):
    root_only()
    payload = read_backup(value)
    recover_restore()
    service.recover_pending()
    check_integration()
    version = subprocess.run(['dpkg-query', '-W', '-f=${Version}', 'varnish'], capture_output=True, text=True, timeout=None)
    if version.returncode or not version.stdout.strip():
        raise ValueError('Install the native Varnish package before restore')
    installed = (service.CONFIG / 'settings.json').is_file() and json.loads((service.CONFIG / 'settings.json').read_text()).get('installed')
    if installed:
        service.settings()
    elif subprocess.run(['systemctl', 'is-active', '--quiet', 'varnish'], capture_output=True).returncode == 0:
        raise ValueError('Refusing to replace an active unmanaged Varnish')
    if not installed and service.STORE.exists() and any(p.name != 'registry.lock' for p in service.STORE.iterdir()):
        raise ValueError('Refusing unmanaged existing addon state')
    inventory = collect(hestia)
    previous_repository = repository.current()
    archived = copy.deepcopy(payload['desired'])
    for name, row in archived['owners'].items():
        if name in inventory:
            row['identity'] = inventory[name]['identity']
        for site in row['sites'].values():
            site['settings']['routing_active'] = False
    state = desired_state(archived, inventory, 'varnish')
    cookie_bridge.reconcile_inventory(state)
    # Restored aliases must be rechecked against the fresh native inventory,
    # before any saved application endpoint can become managed configuration.
    from cookie_bridge import validate as validate_cookies
    validate_cookies(state)
    config = copy.deepcopy(payload['settings'])
    config['installed'] = True
    config['template_name'] = routing.install_templates(source, config)
    changes = routing.plan(state, inventory, config)
    for change in changes:
        if not (routing.TEMPLATES / (change[3] + '.tpl')).is_file():
            raise ValueError('Restore requires the original native proxy templates')
    program = render(state, config)
    # Compile before creating or changing installed service paths. A rejected
    # archive must also leave a removed installation ready for a later restore.
    gid = grp.getgrnam('varnish').gr_gid
    with tempfile.TemporaryDirectory(prefix='hvh-restore-', dir='/var/tmp') as directory:
        os.chown(directory, 0, gid); os.chmod(directory, 0o750)
        candidate = Path(directory) / 'candidate.vcl'
        write(candidate, program, 0o640, gid)
        compiled = subprocess.run(['/usr/sbin/varnishd', '-C', '-f', str(candidate)], capture_output=True, timeout=None)
        if compiled.returncode:
            raise ValueError('Archived VCL did not compile; current service was retained')
    previous_state = json.loads((service.STORE/'applied.json').read_text()) if installed else None
    cookie_ops = cookie_bridge.plan(state, previous_state, force=True)
    # Read-only application preflight must not leave newly created addon paths
    # behind when restoring a removed installation and the endpoint is offline.
    cookie_bridge.inspect(cookie_ops)
    ensure_owned_directory(service.CONFIG, ID)
    os.chown(service.CONFIG, 0, gid); service.CONFIG.chmod(0o750)
    service.STORE.mkdir(mode=0o700, parents=True, exist_ok=True)
    (service.CONFIG / 'generations').mkdir(mode=0o750, exist_ok=True)
    os.chown(service.CONFIG / 'generations', 0, gid)
    paths = [service.CONFIG / name for name in ('settings.json', 'active.vcl', 'admin.secret')]
    paths += [service.STORE / name for name in ('desired.json', 'applied.json')]
    paths += [DROPIN, CRON]
    before = {p: p.read_bytes() if p.is_file() else None for p in paths}
    previous_config = json.loads(before[service.CONFIG / 'settings.json']) if installed else None
    undo = None
    with locked_store(service.STORE):
        original_routes=[(owner,domain,site['proxy_template'],site['proxy_template'],site['proxy_extensions'])
                         for owner,row in inventory.items() for domain,site in row['sites'].items() if site['proxy_template']]
        apache=routing.APACHE.read_bytes() if routing.APACHE.exists() else None
        extra = {'installed':bool(installed),'config':previous_config,
                          'repository':previous_repository,'routes':original_routes,
                 'apache':base64.b64encode(apache).decode() if apache is not None else None,
                 'cookie_operations':cookie_ops,'local_started':False}
        extra['cms_resolver']=legacy_cms.snapshot()
        transaction.begin(service.STORE,restore_paths(),extra,filename='restore.json')
        def journal(**updates):
            extra.update(updates)
            record = transaction.read(service.STORE,restore_paths(),filename='restore.json')
            record['extra'] = extra
            write_json(service.STORE/'restore.json',record)
        try:
            cookie_bridge.prepare(cookie_ops,journal)
            service.admin(previous_config, 'ping') if installed else None
            cookie_bridge.commit(cookie_ops,journal)
            journal(local_started=True)
            routing.run('systemctl', 'stop', 'varnish')
            write(service.CONFIG / '.addon-owner', ID + '\n', 0o644)
            write(service.CONFIG / 'admin.secret', validate(payload))
            write(service.ACTIVE, program, 0o640, gid)
            write_json(service.CONFIG / 'settings.json', config)
            repository.restore(payload.get('repository'))
            integration_files(source, config)
            routing.run('systemctl', 'daemon-reload'); service.verify_native_unit()
            subprocess.run(['systemctl', 'reset-failed', 'varnish'], capture_output=True, timeout=None)
            routing.run('systemctl', 'start', 'varnish'); service.wait_healthy(config)
            _, undo = routing.apply(changes, routing.apache_config(inventory, config['origin_port']))
            subprocess.run(['python3', str(source / 'tools/install-integration.py')], check=True, capture_output=True, timeout=None)
            legacy_cms.retire()
            write_json(service.STORE / 'desired.json', state); write_json(service.STORE / 'applied.json', state)
            routing.run('systemctl', 'enable', 'varnish')
        except Exception as failure:
            # Recovery also covers a commit whose response was lost. If remote
            # rollback fails, its durable identity remains for the next retry.
            cookie_bridge.rollback(cookie_ops,journal)
            legacy_cms.restore(extra.get('cms_resolver'))
            preserved=service.record_cookie_rollback(cookie_ops)
            if not extra['local_started']:
                recover_restore()
                if preserved:
                    cause=str(failure) if isinstance(failure,cookie_control.ControlError) else 'Restore failed.'
                    raise cookie_control.ControlError(cause+' A newer WordPress policy was preserved while aborting this restore.') from None
                raise
            routing.run('systemctl', 'stop', 'varnish')
            repository.restore(previous_repository)
            if undo is not None:
                routing.rollback(*undo)
            for path, data in before.items():
                if data is None:
                    path.unlink(missing_ok=True)
                else:
                    write(path, data, 0o640 if path == service.ACTIVE else 0o644 if path in (DROPIN, CRON) else 0o600,
                          gid if path == service.ACTIVE else 0)
            routing.run('systemctl', 'daemon-reload')
            if installed:
                subprocess.run(['systemctl', 'reset-failed', 'varnish'], capture_output=True, timeout=None)
                routing.run('systemctl', 'start', 'varnish'); service.wait_healthy(previous_config)
            else:
                for path in (ROUTE, service.CONFIG):
                    if path.exists():
                        shutil.rmtree(path)
                for path in service.STORE.iterdir():
                    if path.name != 'registry.lock' and path.is_file():
                        path.unlink()
            deployment.rollback() if installed else deployment.remove()
            transaction.finish(service.STORE,filename='restore.json')
            if preserved:
                cause=str(failure) if isinstance(failure,cookie_control.ControlError) else 'Restore failed; native configuration was restored.'
                raise cookie_control.ControlError(cause+' A newer WordPress policy was preserved while aborting this restore.') from None
            if isinstance(failure,cookie_control.ControlError):raise failure
            raise RuntimeError('Restore failed; previous service configuration restored, cache may be empty' if installed
                               else 'Restore failed; service remains stopped and archive is retained') from None
    transaction.finish(service.STORE,filename='restore.json')
    deployment.commit()
    return {'ok': True, 'operation': 'restore', 'accounts': len(state['owners']), 'cache_data_restored': False}


def uninstall(value, hestia):
    root_only()
    check_integration()
    result = backup(value)
    inventory = collect(hestia)
    state = json.loads((service.STORE / 'desired.json').read_text())
    changes = []
    for name, owner in inventory.items():
        for domain, observed in owner['sites'].items():
            current = observed['proxy_template']
            if not routing.owned_template(current):
                continue
            saved = state['owners'].get(name, {}).get('sites', {}).get(domain, {}).get('settings', {})
            original = saved.get('original_template', 'default')
            if original.startswith(routing.NAME) or not (routing.TEMPLATES / (original + '.tpl')).is_file():
                raise ValueError('The original proxy template is unavailable')
            changes.append((name, domain, current, original, observed['proxy_extensions']))
    apache_before = routing.APACHE.read_bytes() if routing.APACHE.exists() else None
    _, undo = routing.apply(changes, apache_before.decode() if apache_before else MARKER + '\n')
    try:
        routing.APACHE.unlink(missing_ok=True)
        routing.run('apache2ctl', 'configtest'); routing.run('systemctl', 'reload', 'apache2')
        routing.run('systemctl', 'disable', '--now', 'varnish')
    except Exception:
        routing.rollback(*undo)
        raise RuntimeError('Uninstall failed; original addon routes were restored') from None
    import legacy_cms
    legacy_cms.retire()
    for path in (CRON, DROPIN, BRIDGE):
        path.unlink(missing_ok=True)
    repository.remove()
    routing.run('systemctl', 'daemon-reload')
    templates = [p for p in routing.TEMPLATES.glob(routing.NAME + '*')
                 if p.suffix in ('.tpl', '.stpl') and routing.owned_template(p.stem)]
    for path in templates:
        path.unlink()
    for path in (ROUTE, service.CONFIG, service.STORE):
        if path.exists():
            if path.resolve() != path or path.is_symlink():
                raise ValueError('Unexpected removal target')
            shutil.rmtree(path)
    deployment.remove()
    return dict(result, operation='uninstall', native_package_retained=True, native_service_stopped=True,
                restored_native_routes=len(changes))
