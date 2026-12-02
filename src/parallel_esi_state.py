"""Optional Hestia pESI compatibility and authenticated loaded-generation state."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess

import aggressive
from files import trusted
from files import write
from fragments import validate
import parallel_esi
import parallel_esi_projection
import parallel_esi_storage
import profile_settings

ROOT = Path(__file__).resolve().parents[1]
ADAPTER_SOURCES = (
    'src/vcl.py', 'src/fragments.py', 'src/profile_settings.py',
    'src/cookie_policy.py', 'src/cookie_migration.py', 'src/hosting_timeouts.py',
    'src/server_settings.py', 'src/routing.py', 'src/parallel_esi_state.py',
    'src/files.py', 'tools/prepare-cookie-module.py', 'profiles/control.vcl',
)
TRANSPORT = {
    'frontend': 'nginx-managed-loopback-http-listener',
    'origin': 'native-hestia-apache-http-backend',
    'preparation': 'existing-native-root-continuation-and-batches',
    'headers': 'request-task-owned-storage',
    'storage': 'existing-public-seeds-and-owner-bound-private-cas',
    'delivery': 'native-esi-vfp-and-optional-pesi-vdp',
}


def candidate(state, config, store, *, cookie_module=None, runtime_root=None, publish=False, _retiring=False):
    """Resolve metadata; the existing apply/prestart owner may publish code.

    Status stays read-only. No build, compatibility receipt publication or
    website probe occurs here.
    """
    if _retiring and (publish or any(site.get('parallel_esi') is not False
            for owner in state['owners'].values() for site in owner['sites'].values())):
        raise ValueError('Optional ESI retirement requires all stored sites off and no publication')
    module = parallel_esi.inspect(store, trusted=trusted)
    try:
        module = parallel_esi_storage.runtime_module(module,
            runtime_root if runtime_root is not None else Path('/etc/varnish-for-hestia/parallel-esi'),
            trusted=trusted, publish=publish)
    except (OSError, ValueError, TypeError):
        module = dict(module, available=False, module=None,
            reason='The optional cache-service module is unavailable')
    states = {}
    policy = cookie_sha = None
    # Only the existing root retirement owner omits qualification dependencies.
    # Normal OFF retains its independently qualified compatibility/UI verdict.
    # inspect/runtime still supplies actual installed/available observations.
    qualify = module['available'] and not _retiring
    if qualify:
        policy = parallel_esi_projection.policy_source(
            parallel_esi_projection.code_manifest(ROOT, ADAPTER_SOURCES))
        if cookie_module is None:
            folder = Path(subprocess.check_output(
                ['pkg-config', '--variable=vmoddir', 'varnishapi'], text=True).strip())
            library = folder/'libvmod_cookie_handoff.so'
        else:
            # A root-side isolated lifecycle may supply its actual owned DSO;
            # panel payloads/configuration never select native-library paths.
            library = Path(cookie_module)
        trusted(library)
        cookie_sha = hashlib.sha256(library.read_bytes()).hexdigest()
    # Translate Hestia's actual validated central/site fields. Passing Webuzo
    # field names directly would silently omit the effective custom VCL.
    rules = profile_settings.choices(state)['rules']
    central = {'profile_rules': {profile: {
        'recv_vcl': validate(row['custom_recv'], 'recv'),
        'backend_vcl': validate(row['custom_backend_response'], 'backend_response')}
        for profile, row in rules.items()}}
    for owner in state['owners'].values():
        allowed = (owner['enabled'] and not owner['suspended'] and
            owner['package'] not in config.get('denied_packages', []) and
            (config.get('allowed_packages') is None or owner['package'] in config['allowed_packages']))
        for site in owner['sites'].values():
            selected = dict(site, **aggressive.settings(site))
            selected.update(enabled=bool(allowed and site['enabled'] and not site['suspended']),
                recv_vcl=validate(site['custom_recv'], 'recv'),
                backend_vcl=validate(site['custom_backend_response'], 'backend_response'))
            fingerprint = receipt = None
            if qualify:
                semantics = parallel_esi_projection.semantics(central, selected, transport=TRANSPORT)
                fingerprint = parallel_esi.fingerprint(module, cookie_sha, policy, semantics)
                try:
                    receipt = parallel_esi.witness(module, fingerprint, trusted=trusted)
                except (OSError, ValueError, TypeError):
                    # Invalid optional evidence grants no parallel capability;
                    # ordinary serial ESI keeps its independent native contract.
                    receipt = None
            states[site['id']] = parallel_esi.resolve(module, fingerprint, selected, qualification=receipt)
    return dict(module=module, states=states,
                cookie_module=str(library) if qualify else None)


def observed(context, expected_source, active_name, running):
    """Separate tested compatibility from this native worker's loaded policy.

    The caller obtains active_name and running through the existing authenticated
    Varnish CLI. Immutable generation names cover the complete rendered program;
    disk bytes or an unrelated VCL name alone cannot assert current activation.
    """
    digest = hashlib.sha256(expected_source.encode()).hexdigest()
    prefix = 'hvh_gen_'+digest[:32]
    matches = bool(running and isinstance(active_name, str) and
        (active_name == prefix or active_name.startswith(prefix+'_')))
    states = copy.deepcopy(context['states'])
    if not matches:
        for value in states.values(): value['effective'] = False
    return states


def prepare_boot(store, config_root):
    """Use the committed policy at native startup if an optional import changed.

    No native CLI, Hestia inventory, website request, module download or new
    lifecycle owner. An in-flight caller retains its own transaction/recovery.
    Try the existing operation lock without waiting: install/restore may hold it
    while waiting for this pre-start hook. Their transaction then owns rendering.
    """
    from operations import exclusive
    with exclusive(blocking=False) as acquired:
        if not acquired: return False
        return _prepare_boot_locked(store, config_root)


def _prepare_boot_locked(store, config_root, *, _retiring=False):
    store, config_root = Path(store), Path(config_root)
    active = config_root/'active.vcl'
    if not active.exists(): return False
    trusted(active)
    before = active.read_bytes()
    pointer = store/'parallel-esi/current.json'
    if not _retiring and not pointer.exists() and not pointer.is_symlink() and b'import pesi from ' not in before:
        return False
    if any((store/name).exists() for name in ('apply.json','install.json','restore.json','resize.json')):
        return False
    marker = config_root/'.addon-owner'; trusted(marker)
    if marker.read_text().strip() != 'varnish-for-hestia':
        raise ValueError('Refusing an unmanaged Varnish startup policy')
    applied, settings = store/'applied.json', config_root/'settings.json'
    trusted(applied); trusted(settings)
    state, config = json.loads(applied.read_text()), json.loads(settings.read_text())
    if config.get('installed') is not True and not _retiring: return False
    from vcl import render
    program = render(state, config, parallel=candidate(state, config, store,
        runtime_root=config_root/'parallel-esi', publish=not _retiring, _retiring=_retiring))
    if program.encode() == before: return False
    write(active, program, active.stat().st_mode & 0o777, active.stat().st_gid)
    return True
