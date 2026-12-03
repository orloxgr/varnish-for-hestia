"""Maintenance qualification uses the same canonical pipeline as native apply."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SOURCE/'shared'), str(SOURCE/'src')]
import parallel_esi_install as installer
import parallel_esi_state as adapter


class PreparationProjection(unittest.TestCase):
    def compare(self, custom):
        site = dict(id='a'*32, profile='ultracache', enabled=True, suspended=False,
            aliases=[], token='A'*32, custom_recv='', custom_backend_response='', aggressive=False)
        state = {'owners': {'fixture': {'enabled': True, 'suspended': False,
            'package': 'default', 'sites': {'example.test': site}}}}
        if custom:
            site.update(aggressive=True, custom_recv='# local comment\nset req.http.X-User-Example = "local";',
                        custom_backend_response=' set beresp.ttl = 90s; ')
            state['profile_settings'] = {'rules': {'ultracache': {
                'custom_recv': 'set req.http.X-User-Example = "central"; # central comment',
                'custom_backend_response': '\nset beresp.grace = 10s;\n'}}}
        before = copy.deepcopy(state)
        fixture = installer.selected_configuration(state, 'example.test' if custom else None)
        with tempfile.TemporaryDirectory() as folder:
            cookie = Path(folder)/'module'; cookie.write_bytes(b'synthetic-native-identity')
            module = dict(installed=True, available=True, module=str(cookie), buildIdentity='b'*64,
                          moduleSha256='c'*64, runtime={'synthetic': True})
            with patch.object(installer.parallel_esi, 'inspect', return_value=module), \
                 patch.object(installer.parallel_esi_storage, 'runtime_module', side_effect=lambda value, *a, **k: value), \
                 patch.object(installer.parallel_esi, 'witness', return_value=None), \
                 patch.object(adapter, 'trusted'):
                actual = adapter.candidate(state, {}, folder, cookie_module=cookie)['states']['a'*32]['fingerprint']
                prepared = installer.configuration_fingerprint(SOURCE, module, cookie, fixture)
            self.assertEqual(prepared, actual)
            self.assertEqual(state, before)
            self.assertNotIn('domain', fixture['owners']['fixture']['sites']['example.test'])
    def test_central_default_matches_actual_candidate(self):
        self.compare(False)
    def test_custom_comments_whitespace_and_aggressive_match_actual_candidate(self):
        self.compare(True)
