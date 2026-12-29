"""Readiness and failure ordering, runnable without a host service or SDK."""
import ast
import base64
import http.client
import http.server
import json
from pathlib import Path, PurePosixPath
import secrets
import socket
import subprocess
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]


def functions(path, names, namespace):
    tree = ast.parse((ROOT/path).read_text())
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    if len(nodes) != len(names): raise AssertionError('Missing source function')
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(ROOT/path), 'exec'), namespace)
    return namespace


class Startup(unittest.TestCase):
    def owner(self):
        unit = dict(LoadState='loaded', ActiveState='activating', SubState='start-post', MainPID='123')
        space = dict(time=Mock(), http=http, secrets=secrets,
            native_state=Mock(return_value=unit), _process=Mock(return_value=dict(start=42)),
            admin=Mock(return_value=SimpleNamespace(stdout=b'Child in state running')))
        # The real function imports only this exception; no Linux service import.
        import sys
        self.addCleanup(patch.stopall)
        patch.dict(sys.modules, {'cli':SimpleNamespace(AuthenticationError=type('AuthenticationError',(ConnectionError,),{}))}).start()
        functions('src/service.py', ('wait_healthy',), space)
        space['probe_http'] = Mock()
        return space

    def test_running_child_requires_http_and_stable_manager(self):
        owner = self.owner()
        owner['wait_healthy']({'listen_port':1234})
        owner['probe_http'].assert_called_once_with({'listen_port':1234})
        owner['admin'].assert_called_once_with({'listen_port':1234}, 'status', timeout=5)
        owner['probe_http'].side_effect = RuntimeError('HTTP not ready')
        with self.assertRaisesRegex(RuntimeError,'HTTP not ready'):
            owner['wait_healthy']({})
        owner['probe_http'].side_effect = None
        owner['_process'].side_effect = [dict(start=42),dict(start=43)]
        with self.assertRaisesRegex(RuntimeError,'changed during HTTP readiness'):
            owner['wait_healthy']({})

    def test_compile_condition_skip_dead_child_and_manager_restarts_are_terminal(self):
        owner = self.owner()
        owner['native_state'].return_value = dict(ActiveState='inactive', MainPID='0')
        with self.assertRaisesRegex(RuntimeError,'stopped before readiness'):
            owner['wait_healthy']({})
        owner['native_state'].return_value = dict(ActiveState='activating', MainPID='123')
        owner['admin'].return_value.stdout = b'Child in state died, (restarting)'
        with self.assertRaisesRegex(RuntimeError,'child is not starting or running'):
            owner['wait_healthy']({})
        owner['probe_http'].assert_not_called()
        owner['admin'].return_value.stdout = b'Child in state starting'
        owner['native_state'].side_effect = [dict(ActiveState='activating',MainPID='123'),
                                             dict(ActiveState='activating',MainPID='124')]
        with self.assertRaisesRegex(RuntimeError,'manager restarted'):
            owner['wait_healthy']({})

    def test_legitimate_starting_child_has_no_fixed_compile_deadline(self):
        owner = self.owner()
        owner['admin'].side_effect = [SimpleNamespace(stdout=b'Child in state starting') for _ in range(120)]
        owner['admin'].side_effect = list(owner['admin'].side_effect)+[SimpleNamespace(stdout=b'Child in state running')]
        owner['wait_healthy']({})
        self.assertEqual(owner['time'].sleep.call_count,120)
        owner['probe_http'].assert_called_once()

    def test_dead_main_is_terminal_while_start_post_keeps_the_unit_activating(self):
        owner=self.owner()
        owner['native_state'].return_value=dict(ActiveState='activating',SubState='start-post',MainPID='0')
        with self.assertRaisesRegex(RuntimeError,'manager exited before readiness'):
            owner['wait_healthy']({})
        owner['admin'].assert_not_called()
        owner['time'].sleep.assert_not_called()
        owner['native_state'].side_effect=[dict(ActiveState='activating',SubState='start-post',MainPID='123'),
                                          dict(ActiveState='activating',SubState='auto-restart',MainPID='0')]
        owner['admin'].return_value.stdout=b'Child in state starting'
        with self.assertRaisesRegex(RuntimeError,'manager exited before readiness'):
            owner['wait_healthy']({})
        self.assertEqual(owner['time'].sleep.call_count,1)

    def test_http_probe_uses_non_tenant_route_and_rejects_merely_open_socket(self):
        observed = []
        class Handler(http.server.BaseHTTPRequestHandler):
            status, phrase = 421, 'Unknown cache host'
            def do_GET(self):
                observed.append((self.path,dict(self.headers)))
                self.send_response(self.status,self.phrase)
                self.send_header('Content-Length','0');self.end_headers()
            def log_message(self,*args): pass
        server = http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread = threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            owner = functions('src/service.py',('probe_http',),dict(http=http,secrets=secrets))
            config = dict(listen_port=server.server_port)
            owner['probe_http'](config)
            Handler.status, Handler.phrase = 200,'OK'
            with self.assertRaisesRegex(RuntimeError,'managed VCL'): owner['probe_http'](config)
            self.assertTrue(all(path=='/' and headers['Host'].endswith('.invalid')
                and 'Cookie' not in headers and 'Authorization' not in headers for path,headers in observed))
        finally:
            server.shutdown();thread.join();server.server_close()

    def test_managed_unit_conditions_build_before_start_and_checks_readiness_after(self):
        owner = functions('src/maintenance.py',('service_dropin',),dict(MARKER='# Managed by varnish-for-hestia',
            INSTALL=PurePosixPath('/opt/varnish-for-hestia'),service=SimpleNamespace(
                ACTIVE=PurePosixPath('/etc/varnish-for-hestia/active.vcl'),CONFIG=PurePosixPath('/etc/varnish-for-hestia'))))
        unit = owner['service_dropin'](dict(listen_port=6081,admin_port=6082,memory_mb=256))
        self.assertIn('[Unit]\nStartLimitIntervalSec=900\nStartLimitBurst=3',unit)
        self.assertIn('Restart=on-failure\nRestartSec=5\nTimeoutStartSec=0',unit)
        self.assertIn('ExecCondition=+/usr/bin/python3 -I /opt/varnish-for-hestia/tools/prepare-cookie-module.py',unit)
        self.assertNotIn('ProtectSystem=',unit)
        self.assertNotIn('ExecStart=+',unit)
        self.assertNotIn('ExecStartPre=',unit)
        self.assertIn('ExecStartPost=/usr/bin/python3 -I /opt/varnish-for-hestia/tools/check-service-ready.py',unit)

    def test_readiness_failure_restores_old_vcl_without_publishing_routes_or_active_file(self):
        import hashlib
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root/'generations').mkdir()
            active = root/'active.vcl';active.write_text('old policy')
            space = dict(hashlib=hashlib,secrets=secrets,CONFIG=root,STORE=root,ACTIVE=active,
                parallel_esi_state=Mock(),render=Mock(return_value='new policy'),
                vcls=Mock(return_value=[dict(name='old',status='active')]),
                grp=Mock(),admin=Mock(),progress=Mock(),routing=Mock(),
                wait_healthy=Mock(side_effect=RuntimeError('HTTP readiness failed')),
                cookie_control=SimpleNamespace(ControlError=type('ControlError',(RuntimeError,),{})),
                write=lambda path,data,*args:path.write_bytes(data.encode() if isinstance(data,str) else data),
                ApplyRolledBack=RuntimeError)
            functions('src/service.py',('apply',),space)
            with self.assertRaisesRegex(RuntimeError,'previous Varnish and web settings were restored'):
                space['apply']({}, {}, {}, {}, changes=[])
            space['routing'].apply.assert_not_called()
            self.assertEqual(active.read_text(),'old policy')
            uses = [call.args[2] for call in space['admin'].call_args_list if call.args[1]=='vcl.use']
            self.assertEqual(uses[-1],'old')

    def test_failed_upgrade_restores_startup_hooks_before_old_code_and_never_commits(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);unit=root/'unit.conf';cron=root/'cron'
            unit.write_bytes(b'old unit');cron.write_bytes(b'old cron')
            original=json.dumps(dict(installed=True,memory_mb=256)).encode()
            (root/'settings.json').write_bytes(original)
            events=[]
            def prepare(config):events.append('prepare');unit.write_bytes(b'new unit with new helper')
            def schedule():events.append('cron');cron.write_bytes(b'new cron')
            def reconcile(*args,**kwargs):
                events.append('reconcile')
                self.assertEqual(unit.read_bytes(),b'new unit with new helper')
                raise RuntimeError('candidate readiness failed')
            def rollback():
                self.assertEqual(unit.read_bytes(),b'old unit')
                self.assertEqual(cron.read_bytes(),b'old cron')
                events.append('old-code')
            owner=dict(Path=Path,json=json,platform=Mock(return_value=8080),progress=Mock(),
                PENDING=root/'pending',DROPIN=unit,CRON=cron,SOURCE=root,
                native_version=Mock(),ensure_cookie_modules=Mock(),ensure_cookie_handoff=Mock(),
                run=Mock(),hestia=Mock(),routing=Mock(),
                maintenance=SimpleNamespace(configure_esi=prepare,install_cron=schedule),
                service=SimpleNamespace(CONFIG=root,settings=lambda:dict(installed=True,memory_mb=256),reconcile=reconcile),
                deployment=Mock(PENDING=root/'deployment.json',rollback=Mock(side_effect=rollback)),base64=base64,
                write=lambda path,data,*args:path.write_bytes(data),
                write_json=lambda path,data:path.write_text(json.dumps(data)))
            owner['routing'].install_templates.return_value='new-template'
            functions('tools/install.py',('upgrade_integration_snapshot','restore_upgrade_integration','install'),owner)
            with self.assertRaisesRegex(RuntimeError,'candidate readiness failed'):
                owner['install'](SimpleNamespace(memory_mb=None))
            self.assertEqual(events,['prepare','cron','reconcile','old-code'])
            self.assertEqual((root/'settings.json').read_bytes(),original)
            owner['deployment'].commit.assert_not_called()
            self.assertIn(('systemctl','daemon-reload'),[call.args for call in owner['run'].call_args_list])

    def test_initial_start_has_its_installed_helpers_before_releasing_guard(self):
        import os
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);config=root/'config';store=root/'store'
            config.mkdir();store.mkdir()
            source=root/'source';installed=root/'installed';pending=root/'install.json'
            events=[]
            state=dict(owners={});settings=dict(installed=False,memory_mb=256)
            record=dict(mode='fresh',desired=state,settings=settings,admin_secret=base64.b64encode(b'fixture').decode())
            def initialize(*args):
                pending.write_text('{}')
                return record
            def run(*args):
                if args==('python3',str(source/'tools/install-integration.py')):
                    installed.mkdir();(installed/'prepare.py').write_text('# installed helper')
                    events.append('published')
                if args==('systemctl','restart','varnish'):
                    self.assertTrue((installed/'prepare.py').is_file())
                    events.append('restart')
            def release():
                self.assertTrue((installed/'prepare.py').is_file())
                events.append('guard-released')
            owner=dict(Path=Path,json=json,base64=base64,platform=Mock(return_value=8080),
                progress=Mock(),PENDING=pending,RECEIPT=root/'receipt',DROPIN=root/'unit',
                CRON=root/'cron',SOURCE=source,initialize=initialize,collect=Mock(return_value={}),
                desired_state=Mock(return_value=state),hestia=Mock(),render=Mock(return_value='policy'),
                routing=Mock(APACHE=root/'apache'),maintenance=Mock(),prepare_guard=Mock(),release_guard=release,
                install_package=Mock(),native_version=Mock(),ensure_cookie_modules=Mock(),ensure_cookie_handoff=Mock(),
                grp=Mock(),run=run,save_pending=Mock(),deployment=Mock(),subprocess=Mock(),
                service=SimpleNamespace(CONFIG=config,STORE=store,ACTIVE=config/'active.vcl',
                    verify_native_unit=Mock(),wait_healthy=Mock(),reconcile=Mock(return_value=(state,None,{}))),
                os=SimpleNamespace(chown=Mock(),replace=os.replace,open=Mock(return_value=1),close=Mock(),fsync=Mock(),
                    O_RDONLY=os.O_RDONLY,O_DIRECTORY=getattr(os,'O_DIRECTORY',0)),
                write=lambda path,data,*args:path.write_bytes(data.encode() if isinstance(data,str) else data),
                write_json=lambda path,value:path.write_text(json.dumps(value)))
            owner['grp'].getgrnam.return_value.gr_gid=0
            owner['routing'].install_templates.return_value='managed'
            functions('tools/install.py',('install',),owner)
            result=owner['install'](SimpleNamespace(memory_mb=None))
            self.assertTrue(result['ok'])
            self.assertEqual(events,['published','guard-released','restart'])
            owner['deployment'].commit.assert_called_once()

    def test_interrupted_upgrade_retry_uses_the_original_code_journals_hook_undo(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);unit=root/'unit';cron=root/'cron';journal=root/'publication.json'
            journal.write_text(json.dumps(dict(schema=1,previous='/example/previous-release')))
            owner=dict(deployment=SimpleNamespace(PENDING=journal),DROPIN=unit,CRON=cron,
                json=json,base64=base64,write_json=lambda path,value:path.write_text(json.dumps(value)))
            snapshot=functions('tools/install.py',('upgrade_integration_snapshot',),owner)['upgrade_integration_snapshot']
            original={unit:b'old unit',cron:None}
            self.assertEqual(snapshot(original,persist=True),original)
            # The next attempt sees a newer helper on disk, but its code undo
            # still points to the original release. Preserve the same pairing.
            self.assertEqual(snapshot({unit:b'new helper',cron:b'new cron'},persist=True),original)
            self.assertEqual(json.loads(journal.read_text())['previous'],'/example/previous-release')


if __name__ == '__main__': unittest.main()
