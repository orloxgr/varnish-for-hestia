"""Native Hestia public-cookie fallback; HTTP applications are explicit mocks."""
import shutil
import unittest

from test_cookie_delivery import proxy, cookies


def selected(name, action, identity):
    return {'schemaVersion': 2, 'rules': [{
        'id': 'custom:' + identity, 'match': {'kind': 'exact', 'value': name},
        'description': 'Explicit operator choice',
        'actions': {'basic': None, 'ultracache': action}}]}


def outcome(reply):
    return reply[0], dict(reply[1]).get('X-Cache')


@unittest.skipUnless(shutil.which('varnishd'), 'Native Varnish required; skip is not acceptance')
class SharedPublicHtmlHestia(unittest.TestCase):
    def test_known_and_unknown_request_values_share_without_response_cookie_replay(self):
        seen = []

        def origin(path, headers):
            seen.append((path, headers.get('Cookie')))
            return 'common public HTML', [('Cache-Control', 'public, max-age=120'),
                ('Vary', 'Cookie'), ('Set-Cookie', 'new_provider_id=application-owned; Path=/; HttpOnly')]

        with proxy('ultracache', origin) as get:
            for name in ('cmplz_policy_id', 'previously_unknown_identifier'):
                path = '/public/' + name
                first = get(path, name + '=visitor-A')
                self.assertEqual(outcome(first), (200, 'MISS'))
                self.assertEqual(cookies(first[1]), ['new_provider_id=application-owned; Path=/; HttpOnly'])
                for incoming in (name + '=visitor-B', None, name + '=visitor-A'):
                    reply = get(path, incoming)
                    self.assertEqual(outcome(reply), (200, 'HIT'))
                    self.assertEqual(reply[2], first[2])
                    self.assertEqual(cookies(reply[1]), [])
            self.assertEqual(seen, [('/public/' + name, name + '=visitor-A')
                for name in ('cmplz_policy_id', 'previously_unknown_identifier')])

    def test_explicit_actions_and_default_authentication_prefixes_keep_authority(self):
        central = selected('custom_region', 'variant', 'central-region')
        for site_action, expected in ((None, ('MISS', 'MISS', 'HIT')),
                ('shared', ('MISS', 'HIT', 'HIT')), ('private', ('PASS', 'PASS', 'PASS'))):
            with self.subTest(site_action=site_action), proxy('ultracache',
                    lambda path, headers: ('public HTML', [('Cache-Control', 'public, max-age=120'),
                        ('Vary', 'Cookie')]), configuration={'cookie_policies': central},
                    policies=selected('custom_region', site_action, 'site-region') if site_action else None) as get:
                for value, wanted in zip(('A', 'B', 'A'), expected):
                    self.assertEqual(outcome(get('/choice', 'custom_region=' + value)), (200, wanted))
        for prefix in ('wordpress_logged_in_', 'wordpress_sec_', 'wp-postpass_'):
            with self.subTest(prefix=prefix), proxy('ultracache',
                    lambda path, headers: ('application HTML', [('Cache-Control', 'public, max-age=120')])) as get:
                for value in ('A', 'B'):
                    self.assertEqual(outcome(get('/auth', prefix + 'fixture=' + value)), (200, 'PASS'))
        for action in ('private', 'variant'):
            with self.subTest(response_action=action), proxy('ultracache',
                    lambda path, headers: ('application HTML', [('Cache-Control', 'public, max-age=120'),
                        ('Set-Cookie', 'selected_response=actual; Path=/')]),
                    policies=selected('selected_response', action, 'response-choice')) as get:
                for _ in range(2):
                    reply = get('/response-choice')
                    self.assertEqual(outcome(reply), (200, 'PASS'))
                    self.assertEqual(cookies(reply[1]), ['selected_response=actual; Path=/'])

    def test_basic_and_ultracache_keep_distinct_cookie_behavior_in_one_program(self):
        def origin(path, headers):
            fields = [('Cache-Control', 'public, max-age=120'), ('Vary', 'Cookie')]
            if path == '/response':
                fields.append(('Set-Cookie', 'unrecognized_response=actual; Path=/'))
            return headers['Host'], fields

        with proxy('ultracache', origin, other_profile='basic') as get:
            for host, expected in (('example.test', ('MISS', 'HIT', 'HIT')),
                    ('other.test', ('MISS', 'MISS', 'HIT'))):
                for value, wanted in zip(('A', 'B', 'A'), expected):
                    reply = get('/request', 'cmplz_policy_id=' + value, extra={'Host': host})
                    self.assertEqual(outcome(reply), (200, wanted))
                    self.assertEqual(reply[2], host)
            for host, expected in (('example.test', ('MISS', 'HIT')),
                    ('other.test', ('PASS', 'PASS'))):
                for index, wanted in enumerate(expected):
                    reply = get('/response', extra={'Host': host})
                    self.assertEqual(outcome(reply), (200, wanted))
                    self.assertEqual(reply[2], host)
                    self.assertEqual(cookies(reply[1]), [] if wanted == 'HIT'
                        else ['unrecognized_response=actual; Path=/'])

    def test_application_privacy_and_http_authorization_remain_authoritative(self):
        restrictions = ([('Cache-Control', 'private, max-age=120')],
            [('Cache-Control', 'no-store')], [('Cache-Control', 'no-cache')],
            [('Cache-Control', 'public, max-age=120'), ('Surrogate-Control', 'no-store')],
            [('Cache-Control', 'public, max-age=120'), ('Pragma', 'no-cache')])
        seen = []

        def origin(path, headers):
            seen.append((path, headers.get('Authorization')))
            fields = [('Cache-Control', 'public, max-age=120')] if path == '/authorized' else list(restrictions[int(path[1:])])
            return 'application-owned response', fields + [('Set-Cookie', 'ordinary_cookie=actual; Path=/')]

        with proxy('ultracache', origin) as get:
            for index in range(len(restrictions)):
                for value in ('A', 'B'):
                    reply = get('/' + str(index), 'unknown_state=' + value)
                    self.assertEqual(outcome(reply), (200, 'PASS'))
                    self.assertEqual(cookies(reply[1]), ['ordinary_cookie=actual; Path=/'])
            for _ in range(2):
                reply = get('/authorized', extra={'Authorization': 'Bearer synthetic-application-token'})
                self.assertEqual(outcome(reply), (200, 'PASS'))
            self.assertEqual(len(seen), len(restrictions) * 2 + 2)
            self.assertEqual(seen[-2:], [('/authorized', 'Bearer synthetic-application-token')] * 2)


if __name__ == '__main__':
    unittest.main()
