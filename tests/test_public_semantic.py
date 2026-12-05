"""Dormant framing only; actual tree acquisition/header owner are separate gates."""
import ctypes
import hashlib
import struct
import unittest
import test_reuse_cookie_inputs as wire


@unittest.skipUnless(wire.CC, 'C compiler required; skipping does not qualify behavior')
class PublicSemantic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        wire.ReuseCookieInputs.setUpClass.__func__(cls)
        cls.lib.delivery_public_semantic_representation.argtypes = [ctypes.c_void_p, ctypes.c_size_t,
            ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
        cls.lib.delivery_public_semantic_headers.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_char_p),
            ctypes.c_size_t, ctypes.c_void_p]

    tearDownClass = classmethod(wire.ReuseCookieInputs.tearDownClass.__func__)

    def representation(self, digest, vary):
        out = ctypes.create_string_buffer(65)
        result = self.lib.delivery_public_semantic_representation(digest, len(digest) if digest is not None else 0,
            vary, len(vary) if vary is not None else 0, out)
        return result, out.value.decode()

    def headers(self, lines, content_type=b'text/html; charset=UTF-8'):
        values = (ctypes.c_char_p * len(lines))(*lines)
        out = ctypes.create_string_buffer(65)
        result = self.lib.delivery_public_semantic_headers(content_type, values, len(lines), out)
        return result, out.value.decode()

    def test_selected_binary_digest_and_vary_have_independent_domain_and_exact_bytes(self):
        digest = bytes(range(32)); vary = b'\0Accept-Language\0el\0'
        frame = wire.lp('ultracache-public-semantic-representation-v1') + wire.lp(digest) + wire.lp(vary)
        expected = '66bdf2caff4d53c520a29cb230680d7c7c1b367e2904bf17ea311e2645d66300'
        self.assertEqual(hashlib.sha256(frame).hexdigest(), expected)
        self.assertEqual(self.representation(digest, vary), (1, expected))
        # Binary zeroes are part of actual native identity, never strlen data.
        for changed in (vary[:-1], vary.replace(b'el', b'en'), b'', vary + b'\0'):
            self.assertNotEqual(self.representation(digest, changed)[1], expected)
        changed_digest = bytes([255]) + digest[1:]
        self.assertNotEqual(self.representation(changed_digest, vary)[1], expected)
        self.assertEqual(self.representation(digest, None), self.representation(digest, b''))
        old_frame = wire.lp('ultracache-native-representation-v1') + wire.lp(digest) + wire.lp(vary)
        self.assertNotEqual(hashlib.sha256(old_frame).hexdigest(), expected)
        for bad in (None, b'', digest[:-1], digest + b'x'):
            self.assertEqual(self.representation(bad, vary), (0, ''))
        out = ctypes.create_string_buffer(b'previous-value', 65)
        self.assertEqual(self.lib.delivery_public_semantic_representation(digest, 32, None, 1, out), 0)
        self.assertEqual(out.value, b'')

    def test_selected_document_headers_preserve_csp_values_order_and_unknown_semantics(self):
        lines = [b'X-Feature: enabled', b"Content-Security-Policy: default-src 'self'",
            b"Content-Security-Policy: script-src 'nonce-synthetic'", b'Permissions-Policy: camera=()']
        fields = [(b'content-security-policy', b"default-src 'self'"),
            (b'content-security-policy', b"script-src 'nonce-synthetic'"),
            (b'permissions-policy', b'camera=()'), (b'x-feature', b'enabled')]
        frame = (wire.lp('ultracache-forwarded-semantic-headers-v1') + struct.pack('>I', 1)
            + wire.lp('text/html; charset=UTF-8') + struct.pack('>I', len(fields))
            + b''.join(wire.lp(k) + wire.lp(v) for k, v in fields))
        expected = '8951e75decc2c22398d095e2ca0ec27bb66057c21c7897bc91eab52daac4ec6e'
        self.assertEqual(hashlib.sha256(frame).hexdigest(), expected)
        self.assertEqual(self.headers(lines), (1, expected))
        reordered = [b'permissions-policy:\tcamera=()  ', b'CONTENT-SECURITY-POLICY:  default-src \'self\'\t',
            b'content-security-policy:\tscript-src \'nonce-synthetic\' ', b'x-FEATURE:\t enabled\t']
        self.assertEqual(self.headers(reordered, b'\ttext/html; charset=UTF-8 '), (1, expected))
        # Repeated values keep actual order, not alphabetical/comma-folded values.
        reverse = list(lines); reverse[1], reverse[2] = reverse[2], reverse[1]
        self.assertNotEqual(self.headers(reverse)[1], expected)
        for changed in (lines[:-1], lines + [b'X-Unknown-Document-Semantics: alpha'],
            [lines[0], b"Content-Security-Policy: default-src 'none'", *lines[2:]],
            [lines[0], lines[1], b"Content-Security-Policy: script-src 'nonce-other'", lines[3]],
            [b'X-Feature: en  abled', *lines[1:]]):
            self.assertNotEqual(self.headers(changed)[1], expected)
        for content_type in (b'text/html; charset=ISO-8859-1', b'application/vnd.ultracache.delivery+json', b''):
            self.assertNotEqual(self.headers(lines, content_type)[1], expected)
        # Selection remains with the existing header owner. This helper does not
        # invent a denylist: even Date is bound if a caller actually supplies it.
        self.assertNotEqual(self.headers(lines + [b'Date: synthetic timestamp'])[1], expected)
        for malformed in (b'No-Colon', b': empty-name', b'Bad Name: value', b'Bad\tName: value',
            b'X-Test: value\r\nInjected: yes', b'X-Test: \x01', b'X-Test: \x7f',
            b'Content-Type: text/html', b'content-type: application/json'):
            self.assertEqual(self.headers([malformed]), (0, ''), malformed)
        self.assertEqual(self.headers(lines, None), (0, ''))
        self.assertEqual(self.headers(lines, b'text/html\r\nX-Test: 1'), (0, ''))
        self.assertEqual(self.headers([])[0], 1)
