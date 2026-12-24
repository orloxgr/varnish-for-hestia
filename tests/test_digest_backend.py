"""Same SHA/HMAC outputs; a failed production EVP call cannot use a fallback."""
import ctypes
import hashlib
import hmac
from pathlib import Path
import random
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CC = shutil.which('cc')
AVAILABLE = (sys.platform.startswith('linux') and CC and shutil.which('pkg-config') and
    subprocess.run(['pkg-config', '--exists', 'libcrypto'], capture_output=True).returncode == 0)


@unittest.skipUnless(AVAILABLE, 'Linux compiler and OpenSSL development files required; skipped is not qualification')
class DigestBackend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(prefix='uc-digest-backend-')
        cls.libraries = {}
        for mode in ('portable', 'openssl'):
            path = Path(cls.folder.name) / (mode + '.so')
            args = [CC, '-O2', '-std=c99', '-Wall', '-Wextra', '-Werror', '-shared', '-fPIC',
                    '-I' + str(ROOT / 'shared/native')]
            if mode == 'openssl':
                args += ['-DUC_NATIVE_OPENSSL_SHA256=1', '-Wl,--wrap=EVP_Digest']
                args += shlex.split(subprocess.check_output(['pkg-config', '--cflags', 'libcrypto'], text=True))
            args += [str(ROOT / 'tests/native/digest-backend.c'), '-o', str(path)]
            if mode == 'openssl':
                args += shlex.split(subprocess.check_output(['pkg-config', '--libs', 'libcrypto'], text=True))
            subprocess.run(args, check=True, capture_output=True, text=True)
            library = ctypes.CDLL(str(path))
            library.delivery_selection_digest.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
            library.delivery_selection_digest.restype = ctypes.c_int
            library.delivery_hmac_sha256.argtypes = [ctypes.c_void_p, ctypes.c_size_t,
                ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
            library.delivery_hmac_sha256.restype = ctypes.c_int
            cls.libraries[mode] = library
        cls.libraries['openssl'].digest_test_mode.argtypes = [ctypes.c_uint]
        cls.libraries['openssl'].digest_test_mode.restype = None
        cls.libraries['openssl'].digest_test_calls.restype = ctypes.c_uint

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_sha_and_hmac_match_existing_vectors_for_both_modes(self):
        rng = random.Random(4291)
        bodies = [rng.randbytes(n) for n in (0, 1, 3, 55, 56, 63, 64, 65, 119, 120, 127, 128, 1000, 100000)]
        bodies += [b'abc', b'abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq']
        vectors = [(b'\x0b' * 20, b'Hi There'), (b'Jefe', b'what do ya want for nothing?')]
        vectors += [(bytes(range(256))[:n], b'context' + b'x' * length)
            for n in (0, 1, 63, 64, 65, 131) for length in (0, 1, 55, 56, 63, 64, 65, 1024)]
        for mode, library in self.libraries.items():
            for body in bodies:
                with self.subTest(mode=mode, sha_length=len(body)):
                    out = ctypes.create_string_buffer(65)
                    self.assertEqual(library.delivery_selection_digest(body, len(body), out), 1)
                    self.assertEqual(out.value.decode(), hashlib.sha256(body).hexdigest())
            for key, body in vectors:
                with self.subTest(mode=mode, key_length=len(key), hmac_length=len(body)):
                    out = ctypes.create_string_buffer(65)
                    self.assertEqual(library.delivery_hmac_sha256(key, len(key), body, len(body), out), 1)
                    self.assertEqual(out.value.decode(), hmac.new(key, body, hashlib.sha256).hexdigest())

    def test_invalid_inputs_keep_original_guards_and_empty_null_is_valid(self):
        for mode, library in self.libraries.items():
            with self.subTest(mode=mode):
                out = ctypes.create_string_buffer(65)
                self.assertEqual(library.delivery_selection_digest(None, 0, out), 1)
                self.assertEqual(out.value.decode(), hashlib.sha256(b'').hexdigest())
                self.assertEqual(library.delivery_selection_digest(None, 1, out), 0)
                self.assertEqual(library.delivery_selection_digest(b'x', 1, None), 0)
                if ctypes.sizeof(ctypes.c_size_t) == 8:
                    self.assertEqual(library.delivery_selection_digest(b'x', 1 << 61, out), 0)
                self.assertEqual(library.delivery_hmac_sha256(None, 0, None, 0, out), 1)
                self.assertEqual(out.value.decode(), hmac.new(b'', b'', hashlib.sha256).hexdigest())
                self.assertEqual(library.delivery_hmac_sha256(None, 1, b'x', 1, out), 0)
                self.assertEqual(library.delivery_hmac_sha256(b'x', 1, None, 1, out), 0)
                self.assertEqual(library.delivery_hmac_sha256(b'x', 1, b'x', 1, None), 0)

    def test_evp_failure_or_wrong_digest_size_refuses_without_retry_or_fallback(self):
        library = self.libraries['openssl']
        try:
            for mode in (1, 2):
                with self.subTest(failure_mode=mode):
                    library.digest_test_mode(mode)
                    out = ctypes.create_string_buffer(b'!' * 64, 65)
                    self.assertEqual(library.delivery_selection_digest(b'body', 4, out), 0)
                    self.assertEqual(out.value, b'!' * 64)
                    self.assertEqual(library.digest_test_calls(), 1)
                    library.digest_test_mode(mode)
                    self.assertEqual(library.delivery_hmac_sha256(b'key', 3, b'body', 4, out), 0)
                    self.assertEqual(library.digest_test_calls(), 1)
        finally:
            library.digest_test_mode(0)


if __name__ == '__main__':
    unittest.main()
