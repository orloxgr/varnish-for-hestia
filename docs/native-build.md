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

## Isolated native qualification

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
