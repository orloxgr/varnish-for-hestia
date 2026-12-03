"""Installer selection precedes mutation; optional dependencies retain the engine."""
import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SOURCE/'shared'), str(SOURCE/'src')]
import parallel_esi_install as optional


class Terminal(io.StringIO):
    def isatty(self): return True


def installer():
    spec = importlib.util.spec_from_file_location('owned_installer', SOURCE/'tools/install.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


class InstallerChoice(unittest.TestCase):
    def test_prompt_precedes_lock_no_skips_optional_and_scripts_do_not_prompt(self):
        owner = installer(); events = []; output = io.StringIO()
        class Answer(Terminal):
            def readline(self, *args):
                events.append('question'); return super().readline(*args)
        @contextlib.contextmanager
        def lock():
            events.append('lock'); yield
        with patch.object(sys, 'stdin', Answer('n\n')), patch.object(sys, 'stderr', output), \
             patch.object(owner, 'exclusive', lock), \
             patch.object(owner, 'install', side_effect=lambda args: (events.append('base') or {'ok': True})), \
             patch.object(optional, 'install_selected') as prepare, \
             patch.object(owner.service, 'reconcile') as reconcile:
            result = owner.perform(SimpleNamespace(memory_mb=None, json=False, parallel_esi=None))
        self.assertEqual(events, ['question', 'lock', 'base'])
        self.assertIn('Do you want to install parallel ESI module? [y/N]', output.getvalue())
        self.assertEqual(result['parallel_esi']['status'], 'not-requested')
        prepare.assert_not_called(); reconcile.assert_not_called()
        quiet = io.StringIO()
        self.assertFalse(optional.requested_choice(None, json_output=True, input_stream=Answer('y'), output_stream=quiet))
        self.assertFalse(optional.requested_choice(None, input_stream=io.StringIO('y'), output_stream=quiet))
        self.assertEqual(quiet.getvalue(), '')
        self.assertTrue(optional.requested_choice(True, json_output=True))
        self.assertFalse(optional.requested_choice(False))
        self.assertTrue(optional.requested_choice(None, input_stream=Terminal('yes\n'), output_stream=quiet))

    def test_dependencies_refuse_engine_replacement_and_unsupported_abi_keeps_base(self):
        calls = []
        def command(*args, **kwargs):
            calls.append(args)
            return subprocess.CompletedProcess(args, 0, stdout=b'Inst varnish [9.1.0] (9.2.0 example [amd64])\n')
        with patch.object(optional.subprocess, 'run', return_value=SimpleNamespace(returncode=1, stdout='')):
            with self.assertRaisesRegex(ValueError, 'replace the native engine or SDK'):
                optional.install_dependencies(command, '9.1.0-1')
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][:4], ('apt-get', '-s', '--no-remove', 'install'))
        self.assertIn('varnish=9.1.0-1', calls[0])
        owner = installer()
        @contextlib.contextmanager
        def lock(): yield
        with patch.object(owner, 'exclusive', lock), \
             patch.object(owner, 'install', return_value={'ok': True, 'mode': 'upgrade-or-reinstall'}), \
             patch.object(owner, 'native_version', return_value='9.2.0-1'), \
             patch.object(optional.parallel_esi, 'runtime_identity', side_effect=ValueError('No matching optional ABI recipe')), \
             patch.object(owner, 'run') as mutation, patch.object(owner.service, 'reconcile') as reconcile:
            result = owner.perform(SimpleNamespace(memory_mb=None, json=True, parallel_esi=True))
        self.assertTrue(result['ok'])
        self.assertEqual(result['parallel_esi']['status'], 'unavailable')
        self.assertFalse(result['parallel_esi']['engine_replaced'])
        mutation.assert_not_called(); reconcile.assert_not_called()
