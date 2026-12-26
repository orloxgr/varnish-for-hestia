"""Original-route refresh routing remains separate from browser cache policy."""
import unittest
from test_cookie_delivery import proxy


class HtmlRevalidationRouting(unittest.TestCase):
    @staticmethod
    def refresh_headers():
        return {
            'X-UltraCache-Internal-Request': '1', 'X-UltraCache-Warm': '1',
            'X-UltraCache-Force-Refresh': '1', 'X-UltraCache-Revalidate': '1',
            'X-UltraCache-Runtime-Token': 'v2:1234567890:' + '0' * 64,
        }

    def test_application_refresh_reaches_origin_without_replacing_shared_guest(self):
        calls = []
        def origin(path, headers):
            calls.append(path)
            if headers.get('X-UltraCache-Revalidate') == '1':
                return 'origin-refresh-response', [('Cache-Control', 'private, no-store')]
            return 'original-public', [('Cache-Control', 'public, max-age=120'),
                ('X-UltraCache-Cacheable', '1'), ('X-UltraCache-Page-Cacheable', '1')]
        with proxy('ultracache', origin) as get:
            self.assertEqual(get('/owned-refresh')[2], 'original-public')
            self.assertEqual(dict(get('/owned-refresh')[1])['X-Cache'], 'HIT')
            reply = get('/owned-refresh', extra=self.refresh_headers())
            self.assertEqual(reply[0], 200)
            self.assertEqual(reply[2], 'origin-refresh-response')
            self.assertEqual(dict(reply[1])['X-Hestia-Varnish-Reason'], 'ultracache-html-revalidation')
            self.assertEqual(get('/owned-refresh')[2], 'original-public')
            self.assertEqual(dict(get('/owned-refresh')[1])['X-Cache'], 'HIT')
            self.assertEqual(len(calls), 2)

    def test_browser_directives_do_not_become_application_refresh(self):
        calls = []
        def origin(path, headers):
            calls.append(path)
            return 'public', [('Cache-Control', 'public, max-age=120'),
                ('X-UltraCache-Cacheable', '1'), ('X-UltraCache-Page-Cacheable', '1')]
        with proxy('ultracache', origin) as get:
            get('/owned-refresh')
            reply = get('/owned-refresh', extra={'Cache-Control': 'no-cache', 'Pragma': 'no-cache'})
            self.assertEqual(dict(reply[1])['X-Cache'], 'HIT')
            self.assertNotEqual(dict(reply[1]).get('X-Hestia-Varnish-Reason'), 'ultracache-html-revalidation')
            self.assertEqual(len(calls), 1)

    def test_basic_keeps_its_normal_policy_with_refresh_shaped_headers(self):
        calls = []
        def origin(path, headers):
            calls.append(path)
            return 'basic-public', [('Cache-Control', 'public, max-age=120')]
        with proxy('basic', origin) as get:
            get('/owned-refresh')
            reply = get('/owned-refresh', extra=self.refresh_headers())
            self.assertEqual(reply[2], 'basic-public')
            self.assertEqual(dict(reply[1])['X-Cache'], 'HIT')
            self.assertNotEqual(dict(reply[1]).get('X-Hestia-Varnish-Reason'), 'ultracache-html-revalidation')
            self.assertEqual(len(calls), 1)


if __name__ == '__main__':
    unittest.main()
