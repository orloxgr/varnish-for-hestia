# Native module build and validation

The installer compiles the addon's native cookie module against the installed
Varnish SDK. Starting with 0.24.38, the compiler receives `-O2` alongside the
existing `-Wall -Wextra -Werror -fPIC -shared -pthread` flags. Assertions remain
enabled. Hash algorithms, authority checks and cache policy are unchanged;
there is no fast-math option or relaxed validation.

## Upgrade and build identity

Use the ordinary addon installer. No separate compiler command or module copy
is required. The build signature includes the complete builder source, native
sources, matching engine interface, installed headers and compression dependency.
Changing the builder therefore invalidates its previous build receipt, produces
a new module identity and follows normal VCL activation. An unchanged, matching
build can still be reused on subsequent installations.

This change does not enable parallel ESI, change per-site choices or introduce
ESI into Basic. Optional parallel ESI preparation remains a separate installer
choice, and enabling it remains a per-site setting.

## SHA-256 backend in 0.24.39

Production builds now select the installed OpenSSL EVP implementation of the
same SHA-256 algorithm. The native compiler sets `UC_NATIVE_OPENSSL_SHA256=1`
and links `libcrypto`. The ordinary installer adds missing `libssl-dev` through
its existing pinned-engine, no-removal dependency transaction. Standalone parser
builds remain independent of OpenSSL unless that compile definition is selected.
There is no runtime algorithm fallback: an EVP failure or output length other
than 32 bytes returns failure through the existing callers.

The digest signature, input/overflow guards, 64-character lowercase hex format
and HMAC construction are unchanged. Authority, native current/Vary/TTL checks,
mutation, private ownership and nonce checks still execute. No decoded-view
handoff, digest memoization, stored-valid flag or reduced validation count is
part of this change.

The normal build signature and receipt include the explicit backend selector,
EVP/version headers, pkg-config compile/link flags and version, and the resolved
libcrypto library's identity. Dependency discovery/build failure retains the
previous native module and receipt. An identical build reuses them without
invoking the compiler.

A non-installed component compared one fixed batch of 36 hashes of the same
975,368-byte synthetic public source, 35,113,248 bytes per backend:

| SHA-256 implementation | Thread CPU |
| --- | ---: |
| Existing scalar implementation, `-O2` | 104.121 ms |
| Installed Varnish VSHA256 | 107.021 ms |
| Installed OpenSSL EVP SHA-256 | 15.656 ms |

The Varnish backend showed no benefit and was not adopted. OpenSSL was a
separate, single batch against retained scalar/Varnish observations; those
batches were not repeated. The installed library was OpenSSL 3.5.5. Exact output
agreement was checked for 16 SHA and 50 HMAC vectors, empty/binary/block-boundary
inputs and the original invalid-input guards. These component timings exclude
initial provider setup already exercised by correctness calls and are not a
replay of every digest input in the earlier whole-owner profile.

The actual uninstrumented native module then passed one baseline/candidate
source-frame and COPY owner pair: 975,368 public bytes, four private appearances,
three descriptors, one source selection and one private preparation in both.
Both returned HTTP 200 HIT with identical HTML and gzip. Observed native work
counts, including 19 public-inventory lookups, were unchanged. The single-pair
wall observations were 122.605 ms and 36.390 ms; no statistical or live-site
speedup is inferred. No new instrumented digest-call count is claimed.

Focused tests cover both compile modes, actual EVP failure/incorrect-size
refusal without retry or fallback, installer dependency handling, unchanged-build
reuse and dependency-discovery failure preserving the existing module. Five
native controls additionally pass: real-purge revocation, another backend's
mutation-receipt rejection, completed-source storage followed by a no-origin
HIT, four private includes not executed during publication, and encoding/Vary
preservation across native publication restart. These remain synthetic native
fixtures, not full WordPress browser acceptance or a production installation.

## Compiler-only qualification in 0.24.38

The exercised engine and SDK were Varnish 9.1.0, interface revision
`ffd36e9db9a1ec2bf6637deda180a87d40a13d0f`, with zlib 1.3.1.
A synthetic protocol producer exercised the actual native source-frame and COPY
path with a 975,368-byte public parent, four private appearances and three
distinct descriptors. A cold selection stored the source; a separate owner
reused it with its own private preparation. Both builds returned HTTP 200 HIT
with byte-identical decoded HTML and gzip output. The uninstrumented optimized
module passed the same functional case.

Private, isolated instrumentation measured thread CPU in the unchanged digest
function after the cold seed, over one hot owner and its source-frame control:

| Build | Digest calls | Total hashed bytes | Digest thread CPU |
| --- | ---: | ---: | ---: |
| Previous compiler flags | 225 | 35,158,405 | 459.884 ms |
| `-O2` | 225 | 35,158,405 | 101.691 ms |

Instrumentation was identical between the two profiling builds and was absent
from the qualified product module. Function-level timings overlap their callers
and must not be added together. The call counts and hashed bytes are unchanged;
no digest memoization or skipped current-object check is part of this change.

Two focused tests also passed with the uninstrumented optimized module:

- A real public purge revokes the production source frame and COPY admission
  without executing another public render.
- A mutation receipt from another backend is rejected while preserving the
  actual application response and write behavior.

These are isolated, single-owner observations with a synthetic producer. They
are not full WordPress browser acceptance, a statistical benchmark or a promised
production latency improvement. The profiling API and test binaries are not
included in the product or its source release.
