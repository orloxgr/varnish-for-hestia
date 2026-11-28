"""Hestia native adapter: PHP cookie names do not determine HTML privacy.

The HTTP producer is synthetic; real PHP session state belongs to application
qualification. Tests use the existing response handoff and scoped rule owner.
"""
import shutil
import unittest

from test_cookie_delivery import proxy, cookies


NAMES = ('PHPSESSID', '__Secure-PHPSESSID')


def choices(action):
    return {'schemaVersion': 2, 'rules': [
        {'id': 'custom:session-' + str(index), 'match': {'kind': 'exact', 'value': name},
         'description': '', 'actions': {'basic': action, 'ultracache': action}}
        for index, name in enumerate(NAMES)]}


@unittest.skipUnless(shutil.which('varnishd'), 'Native Varnish required')
class HestiaPhpSessionPolicy(unittest.TestCase):
    def test_default_shares_public_html_and_never_replays_the_fetching_visitors_cookie(self):
        for profile in ('basic', 'ultracache'):
            seen = []

            def origin(path, headers):
                name = NAMES[int(path.rsplit('/', 1)[1])]
                seen.append((path, headers.get('Cookie')))
                return '<html>public content</html>', [
                    ('Cache-Control', 'public, max-age=120'), ('Vary', 'Cookie'),
                    ('Set-Cookie', name + '=provider-created-A; Path=/; HttpOnly')]

            with self.subTest(profile=profile), proxy(profile, origin) as get:
                for index, name in enumerate(NAMES):
                    path = '/public-session/' + str(index)
                    first = get(path, name + '=visitor-A')
                    self.assertEqual((first[0], dict(first[1])['X-Cache']), (200, 'MISS'))
                    self.assertEqual(cookies(first[1]), [name + '=provider-created-A; Path=/; HttpOnly'])
                    for visitor in ('B', 'A'):
                        hit = get(path, name + '=visitor-' + visitor)
                        self.assertEqual((hit[0], dict(hit[1])['X-Cache'], hit[2]),
                                         (200, 'HIT', first[2]))
                        self.assertEqual(cookies(hit[1]), [])
                self.assertEqual(seen, [('/public-session/' + str(i), name + '=visitor-A')
                                       for i, name in enumerate(NAMES)])

    def test_explicit_central_and_site_actions_keep_their_original_precedence(self):
        cases = (('private', None, ('PASS', 'PASS', 'PASS')),
                 ('shared', 'private', ('PASS', 'PASS', 'PASS')),
                 ('private', 'variant', ('MISS', 'MISS', 'HIT')),
                 ('private', 'shared', ('MISS', 'HIT', 'HIT')))
        for profile in ('basic', 'ultracache'):
            for central, site, expected in cases:
                seen = []

                def origin(path, headers):
                    seen.append((path, headers.get('Cookie')))
                    return 'application public content', [
                        ('Cache-Control', 'public, max-age=120'), ('Vary', 'Cookie')]

                with self.subTest(profile=profile, central=central, site=site), proxy(
                        profile, origin, configuration={'cookie_policies': choices(central)},
                        policies=choices(site) if site else None) as get:
                    for index, name in enumerate(NAMES):
                        for visitor, outcome in zip(('A', 'B', 'A'), expected):
                            reply = get('/selected-session/' + str(index), name + '=visitor-' + visitor)
                            self.assertEqual((reply[0], dict(reply[1])['X-Cache']), (200, outcome))
                    self.assertEqual(len(seen), len(NAMES) * sum(outcome != 'HIT' for outcome in expected))

    def test_shared_default_preserves_actual_application_privacy(self):
        restrictions = ([('Cache-Control', 'private, max-age=120')],
                        [('Cache-Control', 'no-store')],
                        [('Cache-Control', 'no-cache')],
                        [('Cache-Control', 'public, max-age=120'), ('Surrogate-Control', 'no-store')],
                        [('Cache-Control', 'public, max-age=120'), ('Pragma', 'no-cache')])
        for profile in ('basic', 'ultracache'):
            seen = []

            def origin(path, headers):
                _, _, name_index, policy_index = path.split('/')
                name = NAMES[int(name_index)]
                seen.append((path, headers.get('Cookie')))
                return 'origin-only content', list(restrictions[int(policy_index)]) + [
                    ('Set-Cookie', name + '=actual-origin-cookie; Path=/; HttpOnly')]

            with self.subTest(profile=profile), proxy(profile, origin) as get:
                for name_index, name in enumerate(NAMES):
                    for policy_index in range(len(restrictions)):
                        for visitor in ('A', 'B'):
                            reply = get('/privacy/' + str(name_index) + '/' + str(policy_index),
                                        name + '=visitor-' + visitor)
                            self.assertEqual((reply[0], dict(reply[1])['X-Cache']), (200, 'PASS'))
                            self.assertEqual(cookies(reply[1]), [name + '=actual-origin-cookie; Path=/; HttpOnly'])
                self.assertEqual(len(seen), len(NAMES) * len(restrictions) * 2)


if __name__ == '__main__':
    unittest.main()
