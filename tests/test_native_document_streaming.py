"""Original-route HTML streaming through the existing native raw transport."""
import http.client
import shutil
import threading
import unittest

from test_cookie_delivery import proxy, cookies
from test_guest_publication import GUEST_POLICY
from test_inline_selection_runtime import InlineApplication
from test_public_selection_runtime import control

FIELD = 'X-UltraCache-Delivery-Native-Document-Version'
CAPABILITY = 'X-UltraCache-VCL-Native-Document-Version'


def declare(get, compact=False):
    extra = {
        'X-UltraCache-Public-Selection-Public-Source-Version': '1',
        'X-UltraCache-Public-Selection-Public-Source-Projection-Version': '1',
        'X-UltraCache-Public-Selection-Guest-Version': '1',
        'X-UltraCache-Public-Selection-Guest-Policy': GUEST_POLICY,
        'X-UltraCache-Public-Selection-Inline-Version': '1',
    }
    if compact:
        extra['X-UltraCache-Public-Selection-Backend-Features-Version'] = '1'
    status, fields, _ = control(get, enabled=True, names='', extra=extra)
    if status != 200 or fields.get(CAPABILITY) != '1':
        raise AssertionError((status, fields))


@unittest.skipUnless(shutil.which('varnishd'), 'Native Varnish required; skip is not acceptance')
class NativeDocumentStreaming(unittest.TestCase):
    def test_html_prefix_arrives_before_controlled_origin_tail(self):
        for compact in (False, True):
            with self.subTest(compact=compact):
                release = threading.Event()
                prefix_sent = threading.Event()
                finished = threading.Event()
                calls = []
                first = b'<!doctype html><html><body>' + b'<p>native owner bytes</p>' * 8192
                last = b'controlled-tail</body></html>'

                def chunks():
                    try:
                        yield first
                        prefix_sent.set()
                        release.wait()
                        yield last
                    finally:
                        finished.set()

                def origin(path, headers):
                    calls.append((path, dict(headers)))
                    return chunks(), [
                        ('Content-Type', 'text/html; charset=UTF-8'),
                        ('Cache-Control', 'public, max-age=600'),
                        ('Set-Cookie', 'actual=first; Path=/; HttpOnly'),
                        ('Set-Cookie', 'actual=final; Path=/; HttpOnly'),
                        (FIELD, 'echo-must-not-leak'),
                        (CAPABILITY, 'echo-must-not-leak'),
                    ]

                with proxy('ultracache', origin) as get:
                    declare(get, compact)
                    client = http.client.HTTPConnection(*get.endpoint, timeout=None)
                    try:
                        client.request('GET', '/native-cold', headers={
                            **get.request_headers, FIELD: 'forged', CAPABILITY: 'forged'})
                        response = client.getresponse()
                        prefix = response.read(32)
                        prefix_sent.wait()
                        self.assertFalse(finished.is_set(), 'HTML was held until origin EOF')
                        self.assertEqual(prefix, first[:32])
                        self.assertEqual(response.status, 200)
                        fields = response.getheaders()
                        self.assertEqual(cookies(fields), [
                            'actual=first; Path=/; HttpOnly', 'actual=final; Path=/; HttpOnly'])
                        self.assertEqual(dict(fields)['X-Cache'], 'PASS')
                        self.assertIn('no-store', dict(fields)['Cache-Control'])
                        self.assertNotIn(FIELD, dict(fields))
                        self.assertNotIn(CAPABILITY, dict(fields))
                        release.set()
                        self.assertEqual(prefix + response.read(), first + last)
                    finally:
                        release.set()
                        client.close()
                    finished.wait()
                    self.assertEqual(len(calls), 1)
                    self.assertEqual(calls[0][1].get(FIELD), '1')
                    self.assertEqual(calls[0][1].get('X-UltraCache-Delivery-Phase'), 'public-select')
                    self.assertIsNone(calls[0][1].get(CAPABILITY))

    def test_native_error_status_and_repeated_cookies_remain_private(self):
        calls = []

        def origin(path, headers):
            calls.append(dict(headers))
            return 503, '<html>actual unavailable response</html>', [
                ('Set-Cookie', 'state=first; Path=/'), ('Set-Cookie', 'state=last; Path=/')]

        with proxy('ultracache', origin) as get:
            declare(get)
            for _ in range(2):
                status, fields, body = get('/native-error')
                self.assertEqual((status, body), (503, '<html>actual unavailable response</html>'))
                self.assertEqual(cookies(fields), ['state=first; Path=/', 'state=last; Path=/'])
                self.assertEqual(dict(fields)['X-Cache'], 'PASS')
                self.assertIn('no-store', dict(fields)['Cache-Control'])
            self.assertEqual(len(calls), 2)
            self.assertTrue(all(call.get(FIELD) == '1' for call in calls))

    def test_legacy_producer_can_keep_its_existing_envelope(self):
        app = InlineApplication('private')
        with proxy('ultracache', app) as get:
            declare(get)
            status, fields, body = get('/legacy-envelope', extra={'X-Test-Visitor': 'original'})
            self.assertEqual((status, body), (200, 'private:original'))
            self.assertEqual(dict(fields)['X-Cache'], 'PASS')
            self.assertEqual(len(app.calls), 1)
            self.assertEqual(app.wire[0].get(FIELD), '1')

    def test_basic_and_ordinary_origin_fetch_do_not_inherit_the_capability(self):
        for profile in ('basic', 'ultracache'):
            with self.subTest(profile=profile):
                calls = []

                def origin(path, headers):
                    calls.append(dict(headers))
                    return 'ordinary body', [('Cache-Control', 'private, no-store')]

                with proxy(profile, origin) as get:
                    self.assertEqual(get('/ordinary', extra={FIELD: '1', CAPABILITY: '1'})[0], 200)
                    self.assertEqual(len(calls), 1)
                    self.assertNotIn(FIELD, calls[0])
                    self.assertNotIn(CAPABILITY, calls[0])


if __name__ == '__main__':
    unittest.main()
