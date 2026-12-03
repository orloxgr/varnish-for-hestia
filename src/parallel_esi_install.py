"""Explicit optional build/qualification through the root maintenance owner.

No installed daemon, website route, application or saved site switch is changed.
Only actual passing native scenarios can publish a compatibility witness.
"""
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request

from files import trusted, write_json
from fragments import validate
import parallel_esi
import parallel_esi_projection as projection
import parallel_esi_state
import parallel_esi_storage
import profile_settings
import progress
import service

INSTALL = Path('/opt/varnish-for-hestia')
CACHE = Path('/var/cache/varnish-for-hestia')


def owned_directory(path, mode=0o700):
    path = Path(path)
    if not path.exists():
        trusted(path.parent, True)
        path.mkdir(mode=mode)
    trusted(path, True)
    return path


def sources(cache):
    """Fetch only the two pinned upstream archives, checking bytes before use."""
    for row in parallel_esi.SOURCES.values():
        target = cache/row['name']
        if target.exists() or target.is_symlink():
            trusted(target)
            if parallel_esi.digest(target.read_bytes()) != row['sha256']:
                raise ValueError('A cached optional source differs from its pinned SHA-256')
            continue
        progress.stage('Downloading pinned optional source: '+row['name'])
        descriptor, name = tempfile.mkstemp(prefix='.download-', dir=cache)
        temporary = Path(name)
        try:
            digest = hashlib.sha256()
            with os.fdopen(descriptor, 'wb') as output:
                with urllib.request.urlopen(row['url']) as response:
                    while chunk := response.read(1024*1024):
                        output.write(chunk); digest.update(chunk)
                output.flush(); os.fsync(output.fileno())
            if digest.hexdigest() != row['sha256']:
                raise ValueError('Downloaded optional source differs from its pinned SHA-256')
            temporary.rename(target)
        finally:
            temporary.unlink(missing_ok=True)


def dependencies():
    for name in ('cc', 'make', 'autoconf', 'automake', 'aclocal', 'libtoolize', 'pkg-config', 'python3', 'rst2man'):
        if not shutil.which(name):
            raise ValueError('Install the documented optional build dependencies; missing '+name)
    # Actual installed package closure, not an operator-supplied digest.
    packages = subprocess.check_output(['dpkg-query', '-W',
        '-f=${binary:Package}\t${Version}\t${db:Status-Status}\n'])
    extra = {}
    for folder in filter(None, os.environ.get('PYTHONPATH', '').split(os.pathsep)):
        root = Path(folder).resolve(strict=True); trusted(root, True)
        extra[str(root)] = {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(root.rglob('*')) if path.is_file() and path.suffix != '.pyc'}
    return parallel_esi.identity(dict(packages=sorted(packages.decode().splitlines()), pythonDependencies=extra))


def selected_configuration(state, domain):
    selected = {'aggressive': False, 'custom_recv': '', 'custom_backend_response': ''}
    if domain is not None:
        matches = [site for owner in state['owners'].values()
                   for name, site in owner['sites'].items() if name == domain]
        if len(matches) != 1 or matches[0]['profile'] != 'ultracache':
            raise ValueError('Choose an existing UltraCache website')
        selected.update({key: copy.deepcopy(matches[0].get(key, selected.get(key)))
                         for key in ('aggressive', 'custom_recv', 'custom_backend_response')})
    # Operational names, routes, tokens and cookie selectors are deliberately
    # absent from the existing compatibility projection. Custom VCL is retained.
    fixture_site = dict(selected, id='a'*32, aliases=[], profile='ultracache',
        token='A'*32, enabled=True, suspended=False)
    fixture = {'owners': {'fixture': {'enabled': True, 'suspended': False,
        'package': 'default', 'sites': {'example.test': fixture_site}}},
        'profile_settings': profile_settings.choices(state)}
    return fixture


def qualify(source, module, cookie, fixture, output):
    """Run the existing two public scenarios once, with the normal native jail."""
    tests = source/'tests'
    for path in (tests/'test_parallel_esi.py', tests/'test_profile_compatibility.py'):
        trusted(path)
    sys.path.insert(0, str(tests))
    names = ('SCP_TEST_COOKIE_MODULE', 'SCP_TEST_PESI_MODULE', 'SCP_PESI_EVIDENCE_DIRECTORY')
    previous = {name: os.environ.get(name) for name in names}
    os.environ.update(dict(zip(names, (str(cookie), module['module'], str(output)))))
    imported = None
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location('hestia_owned_pesi_qualification', tests/'test_parallel_esi.py')
        imported = importlib.util.module_from_spec(spec); spec.loader.exec_module(imported)
        from vcl import render
        def program(profile):
            if profile != 'ultracache': raise ValueError('Unexpected qualification profile')
            text = render(fixture, dict(origin_ip='127.0.0.1', origin_port=8080),
                          parallel=dict(cookie_module=str(cookie)))
            return text.replace('"8080"', '"${s1_port}"', 1)
        imported.program = program
        suite = unittest.TestSuite(imported.ParallelESIQualification(name) for name in
            ('test_public_siblings', 'test_prepared_private_owners'))
        stream = io.StringIO()
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        if result.testsRun != 2 or not result.wasSuccessful() or result.skipped:
            raise RuntimeError('Optional native qualification failed; serial ESI retained\n'+stream.getvalue())
        rows = [json.loads((output/(name+'.json')).read_text()) for name in sorted(parallel_esi.SCENARIOS)]
        for row in rows:
            inputs = row['inputs']
            if (inputs['cookieModuleSha256'] != parallel_esi.digest(cookie.read_bytes()) or
                inputs['pesiModuleSha256'] != module['moduleSha256'] or
                inputs['fixtureSha256'] != parallel_esi.digest((tests/'test_parallel_esi.py').read_bytes()) or
                row['result']['inputsDigest'] != hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest() or
                row['result']['observationsDigest'] != hashlib.sha256(json.dumps(row['events']).encode()).hexdigest()):
                raise RuntimeError('Native qualification evidence does not match the actual inputs')
        return {'scenarioResults': [row['result'] for row in rows]}
    finally:
        for name, value in previous.items():
            if value is None: os.environ.pop(name, None)
            else: os.environ[name] = value
        sys.path.remove(str(tests))


def configuration_fingerprint(source, module, cookie, fixture):
    rules = profile_settings.choices(fixture)['rules']['ultracache']
    site = next(iter(fixture['owners']['fixture']['sites'].values()))
    central = {'profile_rules': {'ultracache': {
        'recv_vcl': validate(rules['custom_recv'], 'recv'),
        'backend_vcl': validate(rules['custom_backend_response'], 'backend_response')}}}
    selected = dict(site, recv_vcl=validate(site['custom_recv'], 'recv'),
                    backend_vcl=validate(site['custom_backend_response'], 'backend_response'))
    semantics = projection.semantics(central, selected, transport=parallel_esi_state.TRANSPORT)
    policy = projection.policy_source(projection.code_manifest(source, parallel_esi_state.ADAPTER_SOURCES))
    return parallel_esi.fingerprint(module, parallel_esi.digest(cookie.read_bytes()), policy, semantics)


def prepare(source, domain=None):
    """Caller holds the normal addon operation lock; optional switches stay OFF."""
    from maintenance import root_only
    root_only()
    source = Path(source).resolve(strict=True)
    trusted(source, True)
    progress.stage('Checking the installed addon, native ABI and maintenance state')
    for name in ('apply.json', 'install.json', 'restore.json', 'resize.json', 'code-update.json'):
        if (service.STORE/name).exists() or (service.STORE/name).is_symlink():
            raise ValueError('Finish pending addon maintenance before optional ESI preparation')
    for path in (service.CONFIG/'settings.json', service.STORE/'applied.json', service.STORE/'desired.json'):
        trusted(path)
    config = json.loads((service.CONFIG/'settings.json').read_text())
    state = json.loads((service.STORE/'applied.json').read_text())
    desired = json.loads((service.STORE/'desired.json').read_text())
    if config.get('installed') is not True or desired != state:
        raise ValueError('Complete the ordinary addon installation/reconciliation first')
    if any(site.get('parallel_esi') for owner in state['owners'].values() for site in owner['sites'].values()):
        raise ValueError('Switch parallel ESI off for all websites before preparing an optional build')
    installed = INSTALL.resolve(strict=True)
    if projection.code_manifest(source, parallel_esi_state.ADAPTER_SOURCES) != projection.code_manifest(installed, parallel_esi_state.ADAPTER_SOURCES):
        raise ValueError('Run the ordinary installer first; retained source and installed native policy differ')
    runtime = parallel_esi.runtime_identity()
    folder = Path(subprocess.check_output(['pkg-config', '--variable=vmoddir', 'varnishapi'], text=True).strip())
    cookie = folder/'libvmod_cookie_handoff.so'; trusted(cookie)
    receipt = folder/'cookie_handoff.build.json'; trusted(receipt)
    if json.loads(receipt.read_text()).get('library') != parallel_esi.digest(cookie.read_bytes()):
        raise ValueError('Run the ordinary installer to repair the native cookie module')
    closure = dependencies()
    cache = owned_directory(owned_directory(CACHE)/'parallel-esi')
    sources(cache)
    progress.stage('Building the optional module against the installed Varnish SDK')
    # No global installation of upstream pESI and no core configure/build/patch.
    built = parallel_esi.build(cache, service.STORE, trusted=trusted,
        build_env={'PARALLEL_ESI_DEPENDENCY_CLOSURE': closure, 'CFLAGS': '-O2 -g0'})
    module = dict(installed=True, available=True, module=built['module'],
        buildIdentity=built['buildIdentity'], moduleSha256=built['receipt']['moduleSha256'],
        runtime=runtime, _root=service.STORE/'parallel-esi')
    module = parallel_esi_storage.runtime_module(module, service.CONFIG/'parallel-esi', trusted=trusted, publish=True)
    fixture = selected_configuration(state, domain)
    progress.stage('Qualifying public sibling assembly and separate private owners (two scenarios)')
    with tempfile.TemporaryDirectory(prefix='.qualification-', dir=module['_root']) as output:
        evidence = qualify(source, module, cookie, fixture, Path(output))
    # The existing compatibility owner computes the exact same fingerprint as
    # panel/apply, including custom VCL and the actual immutable native libraries.
    fingerprint = configuration_fingerprint(source, module, cookie, fixture)
    witness = parallel_esi.qualification_record(fingerprint, evidence)
    qualifications = owned_directory(module['_root']/'qualifications')
    write_json(qualifications/(fingerprint+'.json'), witness)
    # Last: a failed build or failed actual scenario never selects a candidate.
    write_json(module['_root']/'current.json', {'buildIdentity': built['buildIdentity']})
    return dict(ok=True, operation='prepare-parallel-esi', scenarios_passed=2,
        build_identity=built['buildIdentity'], module_sha256=module['moduleSha256'],
        fingerprint=fingerprint, qualification=witness['identity'],
        enabled=False, running_service_changed=False,
        next_step='Enable parallel ESI for the intended UltraCache website in Hestia and Save; confirm Active, then Redetect capabilities in UltraCache')
