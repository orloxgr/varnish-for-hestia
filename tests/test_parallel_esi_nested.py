"""One native composition flow: two-level ESI, gzip and continued errors.

An explicit private root supplies the exact prequalified modules and receipt.
Only fixture location/routes are substituted; rendering and apply use the real
Hestia owners. No WordPress, new witness, core patch or global service change.
The isolated process preserves the existing runtime flags. In particular it does
not enable esi_include_onerror to conceal a serial/parallel error discrepancy.
"""
import concurrent.futures
import contextlib
import copy
import gzip
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import unittest

SOURCE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SOURCE/'shared'), str(SOURCE/'src')]


@unittest.skipUnless(os.environ.get('SCP_NESTED_OWNED_ROOT'), 'Explicit owned native fixture required')
class NestedComposition(unittest.TestCase):
    def test_nested_gzip_onerror_and_resources(self):
        self.composition(False)

    def test_feature_on_all_continue_suppresses_error_bodies(self):
        self.composition(True)

    def composition(self, feature_on):
        import parallel_esi_state
        import routing
        import service
        from files import write, write_json
        from vcl import render
        root = Path(os.environ['SCP_NESTED_OWNED_ROOT_ON' if feature_on else 'SCP_NESTED_OWNED_ROOT'])
        self.assertEqual(root.parent, Path('/var/lib'))
        self.assertTrue(root.name.startswith('hestia-pesi-nested-'))
        self.assertEqual((root/'.owned-nested').read_text(), root.name)
        meta = json.loads((root/'fixture.private.json').read_text())
        config, store = root/'config', root/'state'
        cookie = config/'vmods/libvmod_cookie_handoff.so'
        events, snapshots, requests, errors = [], [], [], []
        lock = threading.Lock()
        leaf, sibling, release = threading.Event(), threading.Event(), threading.Event()
        mode = 'serial'
        failure = 'SYNTHETIC-HTTP503-COMPONENT'
        component = '' if feature_on else failure
        continuation = ' onerror="continue"' if feature_on else ''
        expected = '<html>BEGIN[<span>A{LEAF}'+component+'A-END</span>][B]END'+component+'TAIL'+'x'*8192+'</html>'

        def event(*row):
            with lock:
                events.append(list(row))
                with (root/'events.private.jsonl').open('a') as stream:
                    stream.write(json.dumps(list(row))+'\n')

        class Origin(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'
            def do_GET(handler):
                try:
                    pieces = handler.path.strip('/').split('/')
                    self.assertEqual(len(pieces), 2)
                    selected, path = pieces
                    self.assertEqual(selected, mode)
                    event('enter', selected, path)
                    with lock: requests.append([selected, path])
                    prefix = '/'+selected+'/'
                    status = 200
                    if path == 'parent':
                        body = '<html>BEGIN[<esi:include src="'+prefix+'branch-a"'+continuation+'/>]['+\
                            '<esi:include src="'+prefix+'branch-b"'+continuation+'/>]END'+\
                            '<esi:include src="'+prefix+'fail-tail" onerror="continue"/>TAIL'+'x'*8192+'</html>'
                    elif path == 'branch-a':
                        body = '<span>A{<esi:include src="'+prefix+'good-leaf"'+continuation+'/>}'+\
                            '<esi:include src="'+prefix+'fail-leaf" onerror="continue"/>A-END</span>'
                    elif path == 'good-leaf':
                        leaf.set(); release.wait(); body = 'LEAF'
                    elif path == 'branch-b':
                        sibling.set()
                        if mode == 'parallel': release.wait()
                        body = 'B'
                    else:
                        self.assertIn(path, ('fail-leaf', 'fail-tail'))
                        release.wait()
                        status = 503; body = failure
                    raw = gzip.compress(body.encode(), mtime=0)
                    handler.send_response(status)
                    handler.send_header('Content-Type', 'text/html')
                    handler.send_header('Content-Encoding', 'gzip')
                    handler.send_header('Content-Length', str(len(raw)))
                    handler.send_header('Cache-Control', 'public, max-age=120' if status == 200 else 'private, no-store')
                    handler.send_header('Connection', 'close')
                    if path in ('parent', 'branch-a'): handler.send_header('Surrogate-Control', 'ESI/1.0')
                    handler.end_headers(); handler.wfile.write(raw); handler.wfile.flush()
                    event('sent', selected, path, status, len(raw))
                except BaseException as error:
                    errors.append(repr(error)); release.set(); leaf.set(); sibling.set()
                    handler.close_connection = True
            def log_message(handler, *args): pass

        origin = ThreadingHTTPServer(('127.0.0.1', 0), Origin)
        origin_thread = threading.Thread(target=origin.serve_forever, daemon=True)
        origin_thread.start()
        process = None
        originals = (service.CONFIG, service.STORE, service.ACTIVE, routing.apply,
                     routing.apache_config, parallel_esi_state.candidate)
        real_candidate = originals[-1]
        def candidate(state, cfg, directory, **kwargs):
            kwargs.setdefault('cookie_module', cookie)
            kwargs.setdefault('runtime_root', config/'parallel-esi')
            return real_candidate(state, cfg, directory, **kwargs)
        def routes(changes, apache):
            self.assertEqual(changes, [])
            return {'route_updates': 0, 'apache_updated': False}, None
        service.CONFIG, service.STORE, service.ACTIVE = config, store, config/'active.vcl'
        routing.apply, routing.apache_config = routes, lambda inventory, port: b''
        parallel_esi_state.candidate = candidate
        def port():
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0)); return sock.getsockname()[1]
        cfg = {'installed': True, 'origin_ip': '127.0.0.1', 'origin_port': origin.server_port,
               'listen_port': port(), 'admin_port': port(), 'memory_mb': 64}
        self.assertNotEqual(cfg['listen_port'], cfg['admin_port'])
        site = {'domain': 'example.test', 'id': 'a'*32, 'aliases': [], 'profile': 'ultracache',
                'token': secrets.token_urlsafe(32), 'enabled': True, 'suspended': False,
                'parallel_esi': False, 'custom_recv': '', 'custom_backend_response': '',
                'settings': {'routing_active': True}}
        state = {'schema': 1, 'kind': 'varnish', 'retired': [], 'owners': {'fixture': {
            'enabled': True, 'suspended': False, 'package': 'default', 'sites': {'example.test': site}}}}
        result = {'passed': False, 'scope': 'native composition, not WordPress acceptance',
                  'nativeFeature': 'explicit isolated esi_include_onerror ON' if feature_on else
                      'unchanged +http2,+esi_ignore_other_elements; esi_include_onerror OFF',
                  'events': events, 'resources': snapshots, 'observations': [], 'requests': requests}

        def resources(label):
            parent = Path('/proc')/str(process.pid)
            children = (parent/'task'/str(process.pid)/'children').read_text().split()
            processes = []
            for pid in [str(process.pid), *children]:
                data = Path('/proc')/pid/'status'
                if not data.exists(): continue
                fields = dict(line.split(':', 1) for line in data.read_text().splitlines() if ':' in line)
                processes.append({key: fields.get(key, '').strip() for key in ('Name', 'VmRSS', 'VmHWM', 'Threads')})
            native = subprocess.run(['varnishstat', '-1', '-j', '-n', str(root/'instance')], capture_output=True, text=True)
            self.assertEqual(native.returncode, 0)
            counters = json.loads(native.stdout)['counters']
            chosen = ('MAIN.threads', 'MAIN.thread_queue_len', 'MAIN.threads_limited',
                      'MAIN.ws_client_overflow', 'MAIN.ws_backend_overflow')
            snapshots.append({'label': label, 'processes': processes,
                              'counters': {key: counters[key]['value'] for key in chosen},
                              'scope': 'point snapshots around existing held request; not peak or savings proof'})

        def request(path):
            with contextlib.closing(http.client.HTTPConnection('127.0.0.1', cfg['listen_port'], timeout=None)) as client:
                client.request('GET', path, headers={'Host': 'example.test', 'Accept-Encoding': 'gzip'})
                response = client.getresponse(); fields = response.getheaders()
                try: raw, error = response.read(), None
                except http.client.IncompleteRead as incomplete:
                    raw, error = incomplete.partial, type(incomplete).__name__
                return response.status, fields, raw, error
        def private_control_header(name):
            name = name.lower()
            return (name.startswith('x-ultracache-vcl-') or name.startswith('x-scp-') or name in {
                'x-ultracache-token', 'x-ultracache-delivery-authorization',
                'x-ultracache-delivery-manifest', 'x-ultracache-delivery-prepare',
                'x-ultracache-delivery-request', 'x-ultracache-delivery-phase',
                'x-ultracache-delivery-original-url'})
        try:
            context = candidate(state, cfg, store, publish=True)
            self.assertEqual(context['states'][site['id']]['fingerprint'], meta['fingerprint'])
            self.assertTrue(context['states'][site['id']]['verified'])
            self.assertFalse(context['states'][site['id']]['effective'])
            write(config/'active.vcl', render(state, cfg, parallel=context), 0o640, meta['varnishGid'])
            write(config/'admin.secret', secrets.token_urlsafe(48)+'\n')
            write_json(config/'settings.json', cfg)
            log = (root/'native.private.log').open('wb')
            process = subprocess.Popen(['varnishd', '-F', '-n', str(root/'instance'), '-f', str(config/'active.vcl'),
                '-a', '127.0.0.1:'+str(cfg['listen_port']), '-T', '127.0.0.1:'+str(cfg['admin_port']),
                '-S', str(config/'admin.secret'), '-s', 'malloc,64m',
                '-p', 'feature=+http2,+esi_ignore_other_elements'+(',+esi_include_onerror' if feature_on else '')],
                stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            log.close()
            self.enterContext(patch.object(service,'native_state',side_effect=lambda: dict(
                LoadState='loaded',ActiveState='active',SubState='running',MainPID=str(process.pid))))
            while True:
                if process.poll() is not None: self.fail('Owned native startup failed; inspect private log')
                try:
                    with socket.create_connection(('127.0.0.1', cfg['listen_port'])): break
                except ConnectionRefusedError: time.sleep(.05)
            flags = service.admin(cfg, 'param.show', 'feature').stdout.decode()
            active_flags = re.search(r'(?m)^\s*Value is:\s*([^\r\n]+)', flags)
            self.assertIsNotNone(active_flags)
            result['actualFeatureValue'] = active_flags[1]
            self.assertEqual('+esi_include_onerror' in active_flags[1], feature_on)
            for mode in ('serial', 'parallel'):
                if mode == 'parallel':
                    previous = copy.deepcopy(state); site['parallel_esi'] = True
                    applied = service.apply(state, previous, {}, cfg, changes=[])
                    self.assertTrue(applied['vcl_activated'])
                context = candidate(state, cfg, store)
                self.assertEqual(context['states'][site['id']]['fingerprint'], meta['fingerprint'])
                self.assertEqual(context['states'][site['id']]['effective'], mode == 'parallel')
                leaf.clear(); sibling.clear(); release.clear()
                resources(mode+'-before')
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                    future = pool.submit(request, '/'+mode+'/parent')
                    try:
                        leaf.wait()
                        if mode == 'parallel': sibling.wait()
                        self.assertFalse(errors)
                        self.assertFalse(future.done())
                        resources(mode+'-held')
                    finally: release.set()
                    status, fields, raw, wire_error = future.result()
                resources(mode+'-after')
                headers = {key.lower(): value for key, value in fields}
                try: html, gzip_error = gzip.decompress(raw).decode(), None
                except (OSError, EOFError, UnicodeError) as error:
                    html, gzip_error = None, type(error).__name__
                result['observations'].append({'mode': mode, 'status': status, 'encoding': headers['content-encoding'],
                    'wireSha256': hashlib.sha256(raw).hexdigest(), 'wireBytes': len(raw),
                    'wireError': wire_error, 'gzipError': gzip_error,
                    'htmlSha256': hashlib.sha256(html.encode()).hexdigest() if html is not None else None,
                    'completeOrderedHTML': html == expected,
                    'errorComponentOccurrences': html.count(failure) if html is not None else None,
                    'setCookieAbsent': not any(key.lower() == 'set-cookie' for key, value in fields),
                    'controlHeadersAbsent': not any(private_control_header(key) for key, value in fields),
                    'publicDiagnosticHeaderNames': sorted(key for key, value in fields
                        if key.lower().startswith('x-ultracache-') and not private_control_header(key))})
                (root/(mode+'-response.private.bin')).write_bytes(raw)
                self.assertEqual(status, 200)
                self.assertEqual(headers.get('content-encoding'), 'gzip')
                if mode == 'serial':
                    self.assertEqual(html, expected)
                    for path in ('parent', 'branch-a', 'branch-b', 'good-leaf', 'fail-leaf', 'fail-tail'):
                        self.assertEqual(requests.count([mode, path]), 1)
                self.assertTrue(result['observations'][-1]['setCookieAbsent'])
                self.assertTrue(result['observations'][-1]['controlHeadersAbsent'])
                self.assertIsNone(wire_error, 'Parallel wire delivery must preserve complete serial response')
                self.assertIsNone(gzip_error, 'Parallel gzip must remain complete')
                self.assertEqual(html, expected, 'Parallel error behavior must match the serial control')
            self.assertFalse(errors)
            result['passed'] = True
        finally:
            release.set(); leaf.set(); sibling.set()
            if process is not None: process.terminate(); process.wait()
            origin.shutdown(); origin.server_close(); origin_thread.join()
            (service.CONFIG, service.STORE, service.ACTIVE, routing.apply,
             routing.apache_config, parallel_esi_state.candidate) = originals
            result['nativeStopped'] = process is None or process.poll() is not None
            result['errors'] = errors
            (root/'evidence.private.json').write_text(json.dumps(result, indent=2))


if __name__ == '__main__': unittest.main()
