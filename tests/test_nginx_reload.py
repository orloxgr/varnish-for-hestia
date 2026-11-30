"""Reload observation must finish or fail without changing native service policy."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import nginx_reload as observer
import routing


INFO = dict(ActiveState='active', MainPID='101', PIDFile='', TimeoutStartUSec='50ms')
BEFORE = dict(identity=('101', '1000', 1, 2), workers={('201', '1100')},
              listeners={('tcp', '0100007F:1F90')})


class ReloadObserver(unittest.TestCase):
    def test_native_budget_and_invalid_or_unlimited_unit_fail_before_reload(self):
        for text, expected in (('1min 30s', 90), ('250ms', .25), ('25us', .000025),
                               ('2h', 7200), ('1d 2h 3min 4s', 93784)):
            self.assertAlmostEqual(observer.budget(text), expected)
        for text in ('', 'infinity', '0', '0s', 'unknown', '-1s'):
            with self.subTest(text=text), patch.object(observer, 'unit', return_value=dict(INFO, TimeoutStartUSec=text)), \
                    patch.object(observer.subprocess, 'run') as run:
                with self.assertRaisesRegex(RuntimeError, 'native TimeoutStartSec'):
                    observer.reload()
                run.assert_not_called()

    def test_proc_master_pidfile_and_owned_tcp_listener_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); proc = root / 'proc'; binary = root / 'nginx'; binary.write_bytes(b'fixture')
            pidfile = root / 'nginx.pid'; pidfile.write_text('101\n')
            def create(pid, title, birth):
                path = proc / pid; path.mkdir(parents=True)
                (path / 'stat').write_text(pid+' (fixture) '+' '.join(['S']+['0']*18+[birth])+'\n')
                (path / 'cmdline').write_bytes(title)
                return path
            master = create('101', b'nginx: master process /usr/sbin/nginx\0', '1000')
            (master / 'exe').symlink_to(binary)
            (master / 'task/101').mkdir(parents=True); (master / 'task/101/children').write_text('201 202')
            create('201', b'nginx: worker process\0', '1100')
            create('202', b'nginx: worker process is shutting down\0', '1101')
            (master / 'fd').mkdir(); (master / 'fd/3').symlink_to('socket:[700]')
            (master / 'net').mkdir()
            (master / 'net/tcp').write_text('header\n0: 0100007F:1F90 00000000:0000 0A 0 0 0 0 0 700\n'
                '1: 0100007F:FFFF 00000000:0000 0A 0 0 0 0 0 701\n')
            info = dict(INFO, PIDFile=str(pidfile))
            with patch.object(observer, 'PROC', proc), patch.object(observer, 'BINARY', binary):
                result = observer.observe(info)
                self.assertEqual(result['workers'], {('201', '1100')})
                self.assertEqual(result['listeners'], {('tcp', '0100007F:1F90')})
                with patch.object(observer, 'listeners') as unnecessary_scan:
                    observer.observe(info, previous_workers=result['workers'])
                    unnecessary_scan.assert_not_called()
                old_binary = binary.with_name('nginx (deleted)'); old_binary.write_bytes(b'previous package')
                (master / 'exe').unlink(); (master / 'exe').symlink_to(old_binary)
                running = observer.observe(info)
                self.assertNotEqual(running['identity'][3], binary.stat().st_ino)
                (master / 'exe').unlink(); (master / 'exe').symlink_to(binary)
                pidfile.write_text('999\n')
                with self.assertRaisesRegex(RuntimeError, 'PID file disagrees'): observer.observe(info)
                pidfile.write_text('101\n'); (master / 'cmdline').write_bytes(b'nginx: cache manager process\0')
                with self.assertRaisesRegex(RuntimeError, 'expected master'): observer.observe(info)
                with self.assertRaisesRegex(RuntimeError, 'no tracked master'): observer.observe(dict(info, MainPID='0'))

    def test_rejected_reload_uses_native_budget_and_does_not_wait_forever(self):
        clock = [0.0]
        with patch.object(observer, 'unit', return_value=INFO), \
                patch.object(observer, 'observe', return_value=BEFORE), \
                patch.object(observer.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)) as run, \
                patch.object(observer.time, 'monotonic', side_effect=lambda: clock[0]), \
                patch.object(observer.time, 'sleep', side_effect=lambda value: clock.__setitem__(0, clock[0]+value)):
            with self.assertRaisesRegex(RuntimeError, 'not confirmed.*native TimeoutStartSec'): observer.reload()
            self.assertEqual(run.call_args.kwargs['timeout'], .05)
            self.assertLessEqual(clock[0], .05)

    def test_new_workers_confirm_but_new_master_or_missing_listeners_do_not(self):
        for changed, expected in ((False, None), (True, 'master changed')):
            after = dict(BEFORE, workers={('301', '1200')})
            if changed: after['identity'] = ('102', '1190', 1, 2)
            with self.subTest(changed=changed), patch.object(observer, 'unit', return_value=INFO), \
                    patch.object(observer, 'observe', side_effect=[BEFORE, after]), \
                    patch.object(observer.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)):
                if expected:
                    with self.assertRaisesRegex(RuntimeError, expected): observer.reload()
                else: observer.reload()
        for field in ('workers', 'listeners'):
            with self.subTest(missing=field), patch.object(observer, 'unit', return_value=INFO), \
                    patch.object(observer, 'observe', return_value=dict(BEFORE, **{field:set()})), \
                    patch.object(observer.subprocess, 'run') as run:
                with self.assertRaisesRegex(RuntimeError, 'no live workers or TCP listeners'): observer.reload()
                run.assert_not_called()

    def test_native_command_failure_and_expiry_are_reported(self):
        for outcome, message in ((subprocess.CompletedProcess([], 1), 'command failed'),
                (subprocess.TimeoutExpired('fixture', .05), 'native TimeoutStartSec')):
            kwargs = {'side_effect': outcome} if isinstance(outcome, Exception) else {'return_value': outcome}
            with self.subTest(message=message), patch.object(observer, 'unit', return_value=INFO), \
                    patch.object(observer, 'observe', return_value=BEFORE), patch.object(observer.subprocess, 'run', **kwargs):
                with self.assertRaisesRegex(RuntimeError, message): observer.reload()

    def test_route_reload_failure_rolls_back_templates_and_apache(self):
        with tempfile.TemporaryDirectory() as folder:
            apache = Path(folder) / 'apache.conf'; before = (routing.MARKER+'\nprevious\n').encode(); apache.write_bytes(before)
            with patch.object(routing, 'APACHE', apache), patch.object(routing, 'set_template') as change, \
                    patch.object(routing, 'run'), patch.object(routing.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)), \
                    patch.object(routing, 'reload_nginx', side_effect=[RuntimeError('reload not confirmed'), None]) as reload:
                with self.assertRaisesRegex(RuntimeError, 'reload not confirmed'):
                    routing.apply([('fixture', 'site.example.test', 'previous', 'candidate', 'css')], routing.MARKER+'\ncandidate\n')
                self.assertEqual(apache.read_bytes(), before)
                self.assertEqual([call.args[2] for call in change.call_args_list], ['candidate', 'previous'])
                self.assertEqual(reload.call_count, 2)


if __name__ == '__main__': unittest.main()
