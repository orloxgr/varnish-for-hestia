"""Opt-in cold compiler/systemd/HTTP qualification, with an isolated native unit.

No installed source, DSO, production unit, route or application is replaced.
Run only in a coordinated Linux SDK stage with HVH_TEST_SYSTEMD_STARTUP=1.
"""
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'shared')]


def command(*args):
    return subprocess.run(args,capture_output=True,text=True)


def free_port():
    with socket.socket() as connection:
        connection.bind(('127.0.0.1',0));return connection.getsockname()[1]


@unittest.skipUnless(sys.platform.startswith('linux') and os.environ.get('HVH_TEST_SYSTEMD_STARTUP')=='1'
    and getattr(os,'geteuid',lambda:-1)()==0 and Path('/run/systemd/system').is_dir()
    and shutil.which('varnishd') and Path('/usr/include/varnish/vmod_abi.h').is_file(),
    'Coordinated root Linux/systemd/Varnish SDK stage required; skip is not acceptance')
class NativeStartup(unittest.TestCase):
    def test_failed_cold_compile_skips_restart_good_child_serves_http_and_bad_vcl_stops_after_three_starts(self):
        import maintenance
        import native_build
        import service
        from unittest.mock import patch
        unit='hvh-owned-startup-'+secrets.token_hex(8)+'.service'
        unit_path=Path('/run/systemd/system')/unit
        preparation_output=Path('/etc')/unit.removesuffix('.service')
        preparation_output.mkdir(mode=0o700)
        self.addCleanup(shutil.rmtree,preparation_output)
        target=Path(native_build.command('pkg-config','--variable=vmoddir','varnishapi'))
        def installed():
            return {name:(target/name).read_bytes() if (target/name).exists() else None
                for name in ('libvmod_cookie_handoff.so','cookie_handoff.build.json')}
        before=installed()
        with tempfile.TemporaryDirectory(prefix='hvh-owned-startup-') as folder:
            root=Path(folder);root.chmod(0o755)
            shutil.copytree(ROOT/'shared/native',root/'native')
            shutil.copyfile(ROOT/'shared/native_build.py',root/'native_build.py')
            output=root/'vmods';output.mkdir(mode=0o755)
            cfg=dict(listen_port=free_port(),admin_port=free_port(),memory_mb=64)
            while cfg['listen_port']==cfg['admin_port']:cfg['admin_port']=free_port()
            (root/'settings.json').write_text(json.dumps(cfg))
            (root/'admin.secret').write_text(secrets.token_hex(32)+'\n')
            source=root/'native/cookie_handoff.c';original=source.read_bytes()
            source.write_bytes(original+b'\n#error Intentional owned cold compiler failure\n')
            prepare=root/'prepare.py'
            prepare.write_text('from pathlib import Path\nimport sys\n'
                'sys.path.insert(0,'+repr(str(root))+')\nfrom native_build import build\n'
                'Path('+repr(str(preparation_output/'prepared'))+').write_text("root-preparation")\n'
                'with Path('+repr(str(root/'attempts'))+').open("a") as f:f.write("attempt\\n")\n'
                'try:\n build(target=Path('+repr(str(output))+'),force=True)\n'
                'except Exception as error:\n Path('+repr(str(root/'prepare-error'))+').write_text(str(error))\n raise\n')
            check=root/'check.py'
            check.write_text('import sys,json,subprocess\nfrom pathlib import Path\n'
                'try:\n Path('+repr(str(preparation_output/'sandbox-write'))+').write_text("unexpected")\n'
                'except OSError as error:\n assert error.errno==30\n'
                'else:\n raise RuntimeError("Daemon filesystem sandbox was disabled")\n'
                'sys.path[:0]='+repr([str(ROOT/'src'),str(ROOT/'shared')])+'\nimport service\n'
                'service.CONFIG=Path('+repr(str(root))+')\n'
                'def state():\n r=subprocess.run(["systemctl","show",'+repr(unit)+',"--property=LoadState,ActiveState,SubState,MainPID"],capture_output=True,text=True,check=True)\n'
                ' return dict(line.split("=",1) for line in r.stdout.splitlines() if "=" in line)\n'
                'service.native_state=state\nservice.wait_healthy(json.loads((service.CONFIG/"settings.json").read_text()))\n'
                '(service.CONFIG/"ready").write_text("child-and-http-ready")\n')
            (root/'active.vcl').write_text('vcl 4.1; import cookie_handoff from "'+str(output/'libvmod_cookie_handoff.so')+'";\n'
                'backend default { .host="127.0.0.1"; .port="1"; }\n'
                'sub vcl_recv { return(synth(421,"Unknown cache host")); }\n')
            with patch.object(maintenance,'INSTALL',ROOT),patch.object(service,'CONFIG',root),patch.object(service,'ACTIVE',root/'active.vcl'):
                text=maintenance.service_dropin(cfg)
            text=text.replace(str(ROOT/'tools/prepare-cookie-module.py'),str(prepare))
            text=text.replace(str(ROOT/'tools/check-service-ready.py'),str(check))
            # Only the disposable unit's instance, logs and faster retry pacing
            # differ from the managed service; gate/order/retry budget are real.
            text=text.replace('RestartSec=5','RestartSec=0.1').replace(' -F -a ',' -F -n '+str(root/'instance')+' -a ')
            # Test-only sentinel after ExecCondition. It cannot run when the
            # actual compiler rejects this source; it does not replace Varnish.
            text+='ExecStartPre=/usr/bin/touch '+str(root/'daemon-started')+'\n'
            text+='ProtectSystem=full\n'
            text+='StandardOutput=append:'+str(root/'native.log')+'\nStandardError=append:'+str(root/'native.log')+'\n'
            observations=[]
            def state():
                result=command('systemctl','show',unit,'--property=ActiveState,SubState,Result,NRestarts,MainPID')
                self.assertEqual(result.returncode,0,result.stderr)
                value=dict(line.split('=',1) for line in result.stdout.splitlines() if '=' in line)
                observations.append(value)
                return value
            try:
                unit_path.write_text(text)
                self.assertEqual(command('systemctl','daemon-reload').returncode,0)
                result=command('systemctl','start',unit)
                self.assertEqual(result.returncode,0,result.stderr)
                value=state()
                self.assertEqual(value['ActiveState'],'inactive')
                self.assertEqual(value['MainPID'],'0')
                # Inactive units may be collected/reloaded before show, losing
                # their transient Result. Prove the executed gate through its
                # durable attempts/error and a sentinel after the condition.
                self.assertEqual(value['NRestarts'],'0')
                self.assertEqual((preparation_output/'prepared').read_text(),'root-preparation')
                self.assertEqual((root/'attempts').read_text().splitlines(),['attempt'])
                self.assertIn('Intentional owned cold compiler failure',(root/'prepare-error').read_text())
                self.assertFalse((root/'daemon-started').exists())
                self.assertFalse((root/'ready').exists())
                self.assertFalse((output/'libvmod_cookie_handoff.so').exists())
                source.write_bytes(original)
                command('systemctl','reset-failed',unit)
                result=command('systemctl','start',unit)
                self.assertEqual(result.returncode,0,result.stderr+'; inspect private native log')
                self.assertEqual(state()['ActiveState'],'active')
                self.assertTrue((root/'daemon-started').exists())
                self.assertEqual((root/'ready').read_text(),'child-and-http-ready')
                self.assertFalse((preparation_output/'sandbox-write').exists())
                self.assertEqual(command('systemctl','stop',unit).returncode,0)
                (root/'active.vcl').write_text('invalid owned VCL')
                (root/'ready').unlink();(root/'attempts').write_text('')
                # Only VCL is now invalid. Reuse this stage's correctly built
                # DSO to test retry policy without three redundant compiles.
                prepare.write_text(prepare.read_text().replace('force=True','force=False'))
                command('systemctl','reset-failed',unit)
                command('systemctl','start',unit)
                deadline=time.monotonic()+120 # Test harness only, never production compile deadline.
                while True:
                    value=state()
                    if int(value.get('NRestarts','0'))>3:self.fail('Owned unit exceeded its restart budget')
                    if value.get('ActiveState')=='failed' and value.get('NRestarts')=='3':
                        journal=command('journalctl','--no-pager','-u',unit,'-o','short-precise').stdout
                        if 'Start request repeated too quickly.' in journal:break
                    if time.monotonic()>deadline:self.fail('Owned unit did not reach its native retry limit')
                    time.sleep(.1)
                self.assertEqual(value['ActiveState'],'failed')
                self.assertEqual(value['MainPID'],'0')
                self.assertEqual(len((root/'attempts').read_text().splitlines()),3)
                self.assertFalse((root/'ready').exists())
                self.assertEqual(installed(),before)
                print(json.dumps(dict(ownedNativeStartup=True,compilerFailureAttempts=1,compilerFailureDaemonStarts=0,
                    positiveChildAndHttpReady=True,daemonFilesystemSandboxRetained=True,invalidVclAttempts=3,terminal=value,
                    nativeRateLimitJournal=True,installedOutputUnchanged=True)))
            except BaseException:
                # Preserve actual diagnostics BEFORE TemporaryDirectory cleanup.
                # The optional destination is chosen by the coordinated stage
                # owner and must remain outside any public/release artifacts.
                evidence=dict(unit=unit,observations=observations,
                    nativeLog=(root/'native.log').read_text(errors='replace') if (root/'native.log').exists() else '',
                    attempts=(root/'attempts').read_text() if (root/'attempts').exists() else '',
                    journal=command('journalctl','--no-pager','-u',unit,'-o','short-precise').stdout)
                destination=os.environ.get('HVH_TEST_EVIDENCE_DIRECTORY')
                if destination:
                    directory=Path(destination);directory.mkdir(mode=0o700,parents=True,exist_ok=True)
                    receipt=directory/(unit+'.json');receipt.write_text(json.dumps(evidence,indent=2));receipt.chmod(0o600)
                    print('Owned startup failure evidence: '+str(receipt),file=sys.stderr)
                else:
                    print('Owned startup failure evidence: '+json.dumps(evidence),file=sys.stderr)
                raise
            finally:
                command('systemctl','stop',unit)
                unit_path.unlink(missing_ok=True)
                command('systemctl','daemon-reload');command('systemctl','reset-failed',unit)
        self.assertEqual(installed(),before)


if __name__=='__main__':unittest.main()
