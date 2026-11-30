"""Real disposable Nginx; the systemd seam addresses only the owned daemon."""
import contextlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import nginx_reload as observer


@contextlib.contextmanager
def owned_nginx():
    class Origin(BaseHTTPRequestHandler):
        count = 0
        def do_GET(self):
            Origin.count += 1
            body = self.rfile.read(int(self.headers.get('Content-Length', '0'))).decode()
            data = json.dumps(dict(method=self.command, body=body, count=Origin.count)).encode()
            self.send_response(200); self.send_header('Content-Length', str(len(data)))
            self.send_header('Connection', 'close'); self.end_headers(); self.wfile.write(data)
        do_POST = do_GET
        def log_message(self, *args): pass
    origin = ThreadingHTTPServer(('127.0.0.1', 0), Origin)
    thread = threading.Thread(target=origin.serve_forever, daemon=True); thread.start()
    with tempfile.TemporaryDirectory(prefix='hvh-owned-nginx-reload-') as folder:
        root = Path(folder)
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0)); port = reservation.getsockname()[1]
        class Daemon:
            process = None
            log = None
            def configure(self, label='initial'):
                (root / 'nginx.conf').write_text(
                    'daemon off; master_process on; worker_processes 1; user nobody nogroup;\n'
                    'pid '+str(root/'nginx.pid')+'; error_log '+str(root/'error.log')+' notice;\n'
                    'events { worker_connections 64; } http { access_log off;\n'
                    'client_body_temp_path '+str(root/'body')+'; proxy_temp_path '+str(root/'proxy')+';\n'
                    'server { listen 127.0.0.1:'+str(port)+'; add_header X-Fixture-Config "'+label+'" always;\n'
                    'location / { proxy_pass http://127.0.0.1:'+str(origin.server_port)+'; } } }\n')
            def info(self, timeout=None):
                return dict(ActiveState='active', MainPID=str(self.process.pid),
                            PIDFile=str(root/'nginx.pid'), TimeoutStartUSec='2s')
            def start(self):
                self.log = (root/'process.log').open('ab')
                self.process = subprocess.Popen([str(observer.BINARY), '-p', str(root)+'/',
                    '-c', str(root/'nginx.conf')], stdout=self.log, stderr=self.log, start_new_session=True)
                deadline = time.monotonic()+5
                while time.monotonic() < deadline:
                    if self.process.poll() is not None: break
                    try:
                        state = observer.observe(self.info())
                        if state['workers'] and state['listeners']: return
                    except RuntimeError: pass
                    time.sleep(.01)
                raise AssertionError('Owned Nginx failed to start: '+(root/'process.log').read_text())
            def signal(self, number):
                identity, command = observer.process(str(self.process.pid))
                assert str(root).encode() in command and command.startswith(b'nginx: master process ')
                assert os.getpgid(self.process.pid) == self.process.pid
                os.kill(self.process.pid, number)
            def stop(self):
                if self.process and self.process.poll() is None:
                    self.signal(signal.SIGQUIT)
                    try: self.process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        self.signal(signal.SIGTERM)
                        self.process.wait(timeout=5)
                if self.log: self.log.close()
            def action(self, args, **kwargs):
                assert args == ['systemctl', 'reload', 'nginx'] and kwargs['timeout'] > 0
                self.signal(signal.SIGHUP)
                return subprocess.CompletedProcess(args, 0)
            def get(self, method='GET', body=None):
                connection = http.client.HTTPConnection('127.0.0.1', port, timeout=3)
                try:
                    connection.request(method, '/uncached', body=body)
                    response = connection.getresponse(); fields = dict(response.getheaders())
                    return response.status, fields.get('X-Fixture-Config'), json.loads(response.read())
                finally: connection.close()
        daemon = Daemon()
        try:
            daemon.configure(); daemon.start(); yield daemon
        finally:
            daemon.stop(); origin.shutdown(); origin.server_close(); thread.join(timeout=3)


@unittest.skipUnless(sys.platform.startswith('linux') and hasattr(os, 'geteuid') and os.geteuid() == 0
    and shutil.which('nginx'), 'Linux root with native Nginx required; skip is not acceptance')
class NativeReload(unittest.TestCase):
    def test_real_worker_reload_keeps_uncached_get_and_post(self):
        with owned_nginx() as daemon, patch.object(observer, 'unit', side_effect=daemon.info), \
                patch.object(observer.subprocess, 'run', side_effect=daemon.action):
            first = daemon.get(); before = observer.observe(daemon.info())
            daemon.configure('updated'); observer.reload(); after = observer.observe(daemon.info())
            self.assertEqual(before['identity'], after['identity'])
            self.assertFalse(before['workers'].intersection(after['workers']))
            self.assertTrue(after['listeners'])
            second = daemon.get(); post = daemon.get('POST', 'payload=owned-fixture')
            self.assertEqual((first[0], first[1], second[0], second[1], post[0], post[1]),
                             (200, 'initial', 200, 'updated', 200, 'updated'))
            self.assertEqual((post[2]['method'], post[2]['body']), ('POST', 'payload=owned-fixture'))
            self.assertLess(first[2]['count'], second[2]['count']); self.assertLess(second[2]['count'], post[2]['count'])

    def test_rejected_real_reload_is_bounded_and_previous_config_can_be_restored(self):
        with owned_nginx() as daemon, patch.object(observer, 'unit', side_effect=daemon.info), \
                patch.object(observer.subprocess, 'run', side_effect=daemon.action):
            before = observer.observe(daemon.info())
            daemon.configure('candidate')
            config = Path(daemon.info()['PIDFile']).parent/'nginx.conf'
            with config.open('a') as stream: stream.write('invalid_owned_fixture_directive;\n')
            with self.assertRaisesRegex(RuntimeError, 'native TimeoutStartSec'): observer.reload()
            self.assertEqual(daemon.get()[:2], (200, 'initial'))
            self.assertEqual(observer.observe(daemon.info())['workers'], before['workers'])
            daemon.configure('restored'); observer.reload()
            self.assertEqual(daemon.get()[:2], (200, 'restored'))

    def test_real_master_replacement_is_reported_and_next_reload_uses_current_master(self):
        with owned_nginx() as daemon:
            first_pid = daemon.process.pid
            def replace(args, **kwargs):
                assert args == ['systemctl', 'reload', 'nginx']
                daemon.stop(); daemon.configure('replacement'); daemon.start()
                return subprocess.CompletedProcess(args, 0)
            with patch.object(observer, 'unit', side_effect=daemon.info), \
                    patch.object(observer.subprocess, 'run', side_effect=replace):
                with self.assertRaisesRegex(RuntimeError, 'master changed'): observer.reload()
            self.assertNotEqual(first_pid, daemon.process.pid)
            with patch.object(observer, 'unit', side_effect=daemon.info), \
                    patch.object(observer.subprocess, 'run', side_effect=daemon.action):
                daemon.configure('restored'); observer.reload()
            self.assertEqual(daemon.get()[:2], (200, 'restored'))

    def test_worker_only_false_active_is_refused_before_signalling(self):
        with owned_nginx() as daemon:
            worker = next(iter(observer.workers(str(daemon.process.pid))))[0]
            with patch.object(observer, 'unit', return_value=dict(daemon.info(), MainPID=worker)), \
                    patch.object(observer.subprocess, 'run') as run:
                with self.assertRaisesRegex(RuntimeError, 'expected master'): observer.reload()
                run.assert_not_called()
            self.assertEqual(daemon.get()[:2], (200, 'initial'))


if __name__ == '__main__': unittest.main()
