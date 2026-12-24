/* SPDX-License-Identifier: GPL-3.0-or-later
 * Actual digest implementation with test-only EVP failure injection.
 */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#ifdef UC_NATIVE_OPENSSL_SHA256
#include <openssl/evp.h>
static unsigned failure_mode, digest_calls;
void digest_test_mode(unsigned mode) { failure_mode = mode; digest_calls = 0; }
unsigned digest_test_calls(void) { return digest_calls; }
int __real_EVP_Digest(const void *, size_t, unsigned char *, unsigned int *, const EVP_MD *, ENGINE *);
int __wrap_EVP_Digest(const void *body, size_t length, unsigned char *out,
    unsigned int *produced, const EVP_MD *type, ENGINE *engine) {
    int result;
    ++digest_calls;
    if (failure_mode == 1) return 0;
    result = __real_EVP_Digest(body,length,out,produced,type,engine);
    if (failure_mode == 2 && result == 1) *produced = 31;
    return result;
}
#endif
#include "selection_digest.c"
