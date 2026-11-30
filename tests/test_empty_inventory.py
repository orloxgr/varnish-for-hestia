"""Compile Hestia policy at empty inventory and last-site disable boundaries."""
import copy
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from test_profile_compatibility import render


CONFIG = {'origin_ip': '127.0.0.1', 'origin_port': 8080}


@unittest.skipUnless(shutil.which('varnishd'), 'Native Varnish required; skip is not acceptance')
class EmptyInventory(unittest.TestCase):
    def compile(self, state):
        source = render(state, CONFIG)
        module = os.environ.get('SCP_TEST_COOKIE_MODULE')
        if module:
            source = source.replace('import cookie_handoff;', 'import cookie_handoff from "' + module + '";')
        with tempfile.TemporaryDirectory(prefix='hvh-inventory-') as folder:
            root = Path(folder)
            policy = root / 'policy.vcl'
            policy.write_text(source, encoding='utf-8')
            result = subprocess.run(['varnishd', '-C', '-j', 'none', '-n', str(root / 'instance'),
                '-f', str(policy)], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_empty_inventory_compiles_without_cookie_rule_groups(self):
        for owners in ({}, {'siteowner': {'enabled': True, 'suspended': False,
                'package': 'default', 'sites': {}}}):
            with self.subTest(owners=bool(owners)):
                self.compile({'owners': owners})

    def test_last_configured_site_remains_compilable_when_disabled(self):
        for profile in ('basic', 'ultracache'):
            state = {'owners': {'siteowner': {'enabled': True, 'suspended': False,
                'package': 'default', 'sites': {'example.test': {
                    'id': 'a' * 32, 'aliases': [], 'profile': profile, 'token': 'A' * 32,
                    'enabled': True, 'suspended': False, 'custom_recv': '',
                    'custom_backend_response': ''}}}}}
            for enabled in (True, False):
                candidate = copy.deepcopy(state)
                candidate['owners']['siteowner']['sites']['example.test']['enabled'] = enabled
                with self.subTest(profile=profile, enabled=enabled):
                    self.compile(candidate)


if __name__ == '__main__':
    unittest.main()
