"""Hestia forward upgrade must preserve Basic, explicit rules and signed history."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'shared')]
import cookie_admin
import cookie_bridge
import cookie_control
import cookie_defaults


def connected(profile):
    return {'owners': {'siteowner': {'sites': {'example.test': {
        'id': 'a' * 32, 'profile': profile, 'aliases': [], 'token': 'A' * 32,
        'cookie_integration': {'enabled': True,
            'url': 'https://example.test' + cookie_control.PATH}}}}}}


def status_client(capabilities):
    class StatusClient(cookie_control.Client):
        calls = []

        def call(self, operation):
            self.calls.append(operation)
            if operation != 'status':
                raise AssertionError('Preflight must not prepare or commit a policy')
            self.base_digest = 'b' * 64
            return {'capabilities': copy.deepcopy(capabilities)}
    return StatusClient


class SharedPublicHtmlBridge(unittest.TestCase):
    def test_new_ultracache_apply_requires_advertised_shared_mode(self):
        planned = cookie_bridge.plan(connected('ultracache'), None)
        self.assertEqual(planned[0]['required_cookie_defaults_mode'], 'shared-public-html')
        for mode in (None, 'earlier-mode', 'shared-public-html'):
            capabilities = {'scopedCookiePolicies': True}
            if mode is not None:
                capabilities['cookieDefaultsMode'] = mode
            client = status_client(capabilities)
            operations = copy.deepcopy(planned)
            with self.subTest(mode=mode), patch.object(cookie_control, 'Client', client):
                if mode == 'shared-public-html':
                    cookie_bridge.inspect(operations)
                    self.assertEqual(operations[0]['base_digest'], 'b' * 64)
                    self.assertIn('target_digest', operations[0])
                else:
                    with self.assertRaisesRegex(cookie_control.ControlError, 'shared public HTML'):
                        cookie_bridge.inspect(operations)
                    self.assertNotIn('request_id', operations[0])
            self.assertEqual(client.calls, ['status'])

    def test_basic_disconnect_and_legacy_operations_keep_existing_preflight(self):
        basic = cookie_bridge.plan(connected('basic'), None)[0]
        before = connected('ultracache')
        after = copy.deepcopy(before)
        after['owners']['siteowner']['sites']['example.test']['cookie_integration']['enabled'] = False
        disconnect = cookie_bridge.plan(after, before)[0]
        self.assertEqual(disconnect['kind'], 'disconnect')
        self.assertEqual(disconnect['policy'], cookie_control.snapshot())
        legacy = cookie_bridge.plan(before, None)[0]
        legacy.pop('required_cookie_defaults_mode')  # A persisted pre-mode operation.
        for operation in (basic, disconnect, legacy):
            self.assertNotIn('required_cookie_defaults_mode', operation)
            original = copy.deepcopy(operation['policy'])
            client = status_client({'scopedCookiePolicies': True})
            with patch.object(cookie_control, 'Client', client):
                cookie_bridge.inspect([operation])
            self.assertEqual(operation['policy'], original)
            self.assertEqual(client.calls, ['status'])

    def test_upgrade_targets_only_ultracache_and_preserves_manual_choices(self):
        central = {'schemaVersion': 2, 'rules': [{
            'id': 'custom:central-region', 'match': {'kind': 'exact', 'value': 'custom_region'},
            'description': 'Explicit region choice',
            'actions': {'basic': 'variant', 'ultracache': 'variant'}}]}
        local = {'schemaVersion': 2, 'rules': [{
            'id': 'custom:site-session', 'match': {'kind': 'exact', 'value': 'custom_session'},
            'description': 'Explicit private site choice',
            'actions': {'basic': None, 'ultracache': 'private'}}]}
        sites = {}
        for profile, identity in (('basic', 'a'), ('ultracache', 'b')):
            domain = profile + '.example'
            sites[domain] = dict(id=identity * 32, profile=profile, aliases=[], token='A' * 32,
                cookie_policies=copy.deepcopy(local), cookie_integration={
                    'enabled': True, 'url': 'https://' + domain + cookie_control.PATH})
        before = {'cookie_policies': central, 'owners': {'siteowner': {'sites': sites}}}
        cookie_bridge.reconcile_inventory(before)
        # Recorded executable fingerprints from the last published bundle.
        old_basic = '369a1ae0eed8c42679f879b586b850178a8a655d814134a55a2a64438ca6c836'
        old_ultracache = '0b0701d479662cea9422664bb63036131b00537c85abcc75b727ae4d61f77df0'
        before['cookie_defaults_profile_digests'] = {'basic': old_basic, 'ultracache': old_ultracache}
        after = copy.deepcopy(before)
        cookie_bridge.reconcile_inventory(after)
        self.assertEqual(cookie_defaults.fingerprint('basic'), old_basic)
        self.assertNotEqual(cookie_defaults.fingerprint('ultracache'), old_ultracache)
        planned = cookie_bridge.plan(after, before)
        self.assertEqual([(row['site_id'], row['kind']) for row in planned], [('b' * 32, 'apply')])
        self.assertEqual(planned[0]['policy']['site'], cookie_admin.project(local, 'ultracache'))
        manual = next(row for row in planned[0]['policy']['central']['rules']
            if row['id'] == 'custom:central-region')
        self.assertEqual(manual['action'], 'variant')
        self.assertEqual(after['cookie_policies'], before['cookie_policies'])
        self.assertEqual(after['owners'], before['owners'])

    def test_legacy_signed_snapshot_is_not_reinterpreted_during_digest_or_recovery(self):
        policy = {'schemaVersion': 1, 'central': {'schemaVersion': 1, 'rules': [
            {'id': 'bundled:fe0820ac-fb21-4b65-a2ed-2833d06500aa',
             'match': {'kind': 'exact', 'value': 'cmplz_policy_id'},
             'description': 'Store accepted cookie policy ID', 'action': 'variant'},
            {'id': 'bundled:policy:phpsessid', 'match': {'kind': 'exact', 'value': 'PHPSESSID'},
             'description': '', 'action': 'shared'},
            {'id': 'bundled:policy:wordpress-logged-in-prefix',
             'match': {'kind': 'prefix', 'value': 'wordpress_logged_in_'},
             'description': '', 'action': 'private'}]}, 'site': {'schemaVersion': 1, 'rules': [
            {'id': 'custom:retained-region', 'match': {'kind': 'exact', 'value': 'custom_region'},
             'description': 'Explicit operator choice', 'action': 'variant'}]}}
        original = copy.deepcopy(policy)
        wire = cookie_control.canonical(policy)
        digest = cookie_control.effective_digest('example.test', policy)
        self.assertEqual(digest, '2d1bac3e44c0d15f435223cd9d36992147a107d18257285ea2c476c58e1c7490')
        operation = dict(configuration={'enabled': True,
            'url': 'https://example.test' + cookie_control.PATH}, host='example.test', aliases=[],
            token='A' * 32, policy=policy, request_id='a' * 32, base_digest='b' * 64)
        client = cookie_bridge._client(operation)
        self.assertEqual(client.target_digest, digest)
        self.assertEqual(cookie_control.canonical(client.policy), wire)
        self.assertEqual(client.base_digest, 'b' * 64)
        self.assertEqual(policy, original)
        self.assertEqual(operation['policy'], original)


if __name__ == '__main__':
    unittest.main()
