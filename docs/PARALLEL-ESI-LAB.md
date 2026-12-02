# Parallel ESI lab record

Recorded on 2026-12-02. Addon metadata remains **0.24.30**. This is development
evidence, not a new release, production deployment or general speedup claim.
Parallel ESI defaults to off. Basic remains without ESI; serial ESI and the
application's operation without Varnish remain supported.

## Qualified inputs and attribution

- Engine: Varnish 9.1.0, revision
  `ffd36e9db9a1ec2bf6637deda180a87d40a13d0f`, with its matching installed SDK.
- Optional module: [UPLEX libvdp-pesi](https://gitlab.com/uplex/varnish/libvdp-pesi),
  pinned revision `5125576556da4cb2f9a0be68bafdd003a877aecc`.
- Cookie handoff DSO SHA-256:
  `a1cca13bc3a89f8fe61c8fd6c9b05c163e0878bd5922e0f5aadb8147de9560d6`.
- pESI DSO SHA-256:
  `eba3a7cc62040e555c3984209000774cd39a7ba450c6f7e21c5b432c58832ffe`.
- pESI build identity:
  `0ecb46e7df42f2fd3033af85652bb2312c75958187ae4baed624a59009185a86`.
- Hestia lab compatibility fingerprint:
  `936d475c399f3e0d7a8e4c3451c051cffbfc68987376caa1702e367e32e8bfa0`.
- Lab qualification identity:
  `ac003515f78eaa0fcd676d1e8b4bd7500b993a598b98823ef41b96260a413307`.

These are artifact identities, not credentials. Exact binaries, BSD notice,
private build receipts, source manifests, event inputs and observation digests
were retained outside the public repository. Source, assembly, publication,
application and lifecycle observations have separate attribution. A storage-only
fsync change is not established by repeating an assembly test; the current
publisher was exercised through the actual wrapper/lifecycle path.

The build used verified cached upstream archives, the real counter generator
and real source-provided Autoconf macros. Only the recorded optional-module
portability/VCC identity changes were made. There was no Varnish core patch or
installation, system package installation, global VMOD replacement, or adjustment
of administrator limits.

## Coverage

| Layer | Result | What was observed |
| --- | --- | --- |
| Source review | Passed | ABI/source closure, immutable module identity, tree-wide mode, final activation ordering, independent serial fallback |
| Native public assembly | Passed | Same workload in serial and parallel; both backend handlers entered before release in parallel, reverse completion, correctly ordered complete HTML |
| Native private assembly | Passed | Two independent visitors, repeated HTTP/1 connections, prepared private TTL-zero synthetic leaves and public children, correct per-visitor cookies and bytes |
| Actual Hestia wrapper | Passed | Normal native jail, exact published libraries, authenticated control and active generated-policy identity |
| Settings and rollback | Passed | Actual typed site mutation and scope checks, PHP view state, OFF/ON/Basic, native apply rollback after an injected fixture route-boundary failure |
| Prestart and absence | Passed | Existing nonblocking operation lock, in-flight journal skip, unchanged qualified restart, optional module absence with serial boot, exact pointer restoration |
| Real WordPress and browser | Passed by the application coordinator | Actual PHP registration/Redetect, public/private proof, two canonical browser visits, complete ordered content without JavaScript/delivery errors |
| Cancellation and invalidation | Passed by the application coordinator | Actual renderer gate, cancelled client, real purge while rendering, late completion, new publication content and subsequent zero-PHP HIT |
| Webuzo runtime | Pending | Shared source integration exists; its platform-specific execution remains separate from the Hestia evidence |
| Offline packaging | Passed | Exact qualified binaries, receipts and notices packaged deterministically; malformed payload/receipt/archive rejection, without runtime activation |
| Nested gzip and HTTP errors | Failed; release blocker | Under unchanged native flags, serial returned the complete gzip document with two synthetic HTTP 503 components; pESI truncated delivery |

The first native assembly attempts exposed two fixture errors: an insertion at
the wrong VCL call site and a Python name shadowing an imported module. Those
failed attempts were retained. Only corrected passing scenarios were admitted.
The lifecycle absence attempt initially selected the lab's older global mandatory
cookie module instead of its owned candidate; correcting that explicit fixture
location boundary made the single failed flow pass. Neither fix weakened module,
authentication, jail or privacy checks.

The view check used the real PHP view with fixture header/footer wrappers. It
does not establish Hestia SSO or a complete panel-browser acceptance test. Native
VCL application and rollback used the real owner; host-route side effects were
excluded because no actual panel domain was created. Actual WordPress/browser
traffic used a separate disposable application and generated native endpoint.
No production website, panel-owned configuration or server-wide setting changed.

## Limits and performance observations

The fully registered authenticated response returned HTTP 200 with **52 headers**,
including all eight pESI fields. The actual native defaults remained
`http_max_hdr=64`, `workspace_client=96k` and `workspace_backend=96k`.

On the small prepared WordPress page, both serial and parallel modes used one
PHP bootstrap for four cold public renders; the following HIT used no PHP.
Single loopback observations were approximately 74/78 ms cold and 2 ms warm.
They do not demonstrate a pESI improvement. The existing preparation batch has
already removed independent final backend work in that workload.

Native point snapshots recorded 200 pool threads, no queued/limited threads and
no client/backend workspace overflow. RSS observations were not an equivalent
OFF/ON workload or a pESI peak measurement. No native memory/worker savings are
claimed. The event-gated independent-MISS test establishes concurrency, not a
general performance forecast.

## Remaining release work

The additional native composition flow has exposed an error-handling mismatch.
It uses two ESI levels, an independent sibling, real origin/client gzip and
`onerror="continue"` includes for a failing leaf and tail. With the existing
`esi_include_onerror` feature disabled, serial returned valid complete gzip
(224 wire bytes); the same pESI composition returned 58 bytes and failed with
`IncompleteRead` and gzip `EOFError`. Neither response exposed cookies or private
control headers. The complete serial response intentionally contains the
synthetic 503 component bodies under these native defaults; this is not a claim
that `onerror` suppresses them with that feature disabled.

Source review identifies different non-200 handling in the pinned pESI and native
serial delivery code. No feature flag, engine source, binary or compatibility
receipt was changed to conceal the failure. The original two qualified native
scenarios remain their own limited evidence; they do not prove error parity or
release readiness. A repair needs explicit source/build attribution and a rerun
of this failed flow before release.

Two preceding fixture attempts are retained separately: a nested body without
the required leading XML character, cancelled explicitly with owned cleanup;
and an assertion that incorrectly rejected public diagnostic headers along with
private control headers. Correcting those fixture errors exposed the product
failure above. They are not product acceptance passes. The isolated native
processes stopped, module hashes remained unchanged and private artifacts were
exported before the owned directories were removed. The VM's user-selected
power state was preserved.

Resource point snapshots were captured before, during the event-held request
and after delivery. Both modes reported 200 native pool threads, no queued or
limited threads and no workspace overflow. Worker process thread counts were
218/219. These snapshots are neither peak measurements nor evidence of memory
or worker savings, especially since parallel delivery failed.

Webuzo needs its actual platform-specific execution. A separately built binary
must not inherit these exact binary receipts blindly. Deterministic packaging of
the retained artifacts is complete; see [private packaging](PARALLEL-ESI-PACKAGING.md).
The lab builder records real tool/environment inputs, but cross-host compiler
reproducibility, build-path normalization and release distribution remain separate
work. The exact pESI binary retains debug build paths, so the resulting package
stays private. There is no release asset or production install from this record.

Private actors were stopped and their exact artifacts exported before cleanup.
The public tree contains synthetic fixtures and source-level evidence only, not
customer logs, browser cookie values, credentials or private runtime receipts.
