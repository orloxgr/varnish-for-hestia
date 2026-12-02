# Parallel ESI lab record

Recorded on 2026-12-02. Addon metadata remains **0.24.30**. This is development
evidence, not a new release, production deployment or general speedup claim.
Parallel ESI defaults to off. Basic remains without ESI; serial ESI and the
application's operation without Varnish remain supported.

## Optional-module retirement

The root maintenance entry point now accepts `remove-parallel-esi` without an
archive argument. Backup, restore and whole-addon uninstall still require their
archive path. This operation uses the existing addon operation lock and switches
all stored site choices off without discovering accounts or changing website
routes, application settings, the cookie module, or ordinary serial ESI.

The existing native apply and committed prestart owners render serial policy
without publishing optional code. The running unit, manager/start identity,
additional loaded generations and scoped process mappings must establish native
ownership before retirement. Native boot ownership is distinct from the current
generated source; no potentially truncated `vcl.show` dump is used as proof.
Only observed, proved optional references can trigger one ordinary restart. A
quiet repeat does not restart Varnish, and an inactive or removed base is never
started or enabled. Unrelated pending maintenance is refused.

The shared filesystem helper accepts the exact known legacy and current build
receipts, including when a known binary is already absent. Unknown files or
unproved references are retained. The same receipt survives interrupted folder
removal; partial results remain incomplete and final metadata comes from actual
remaining files. Failure to finalize the committed policy also forces an
incomplete result and a nonzero command exit.

Hestia proves a cached VMOD copy by its actual scoped mapping inode and bytes
through `/proc/PID/map_files`; a denied read is an explicit refusal, with no
capability or unit changes. The Webuzo adapter uses its own existing mapped-file
path and inode/hash boundary. A filename alone grants neither restart nor removal.

The initial retirement checkpoint received source/static review. The subsequent
qualification and actual root-command lifecycle are recorded below under
[Root retirement with isolated operational bindings](#root-retirement-with-isolated-operational-bindings).
Earlier lifecycle results describe their own source and artifacts; their
witnesses must not be relabelled as matching changed executable source.

## Initial qualified inputs and attribution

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
| Initial nested gzip and HTTP errors | Failed; retained | Under unchanged native flags, serial returned the complete gzip document with two synthetic HTTP 503 components; the initial pESI binary truncated delivery |
| Patched native qualification | Passed | Both original qualification scenarios ran on the same newly built optional module and the unchanged exact cookie module |
| Patched nested gzip and HTTP errors | Passed within scope | The exact default-feature-OFF failure now matches serial; a separate feature-ON/all-continue case suppresses error bodies and preserves the complete document |
| Patched optional-module lifecycle | Passed within scope | Unset default OFF, ON/OFF, native apply rollback, physical DSO absence with pointer present, old-witness rejection, serial restart and exact restoration on the same new artifact |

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

## Error parity repair and remaining work

The additional native composition flow exposed an error-handling mismatch.
It uses two ESI levels, an independent sibling, real origin/client gzip and
`onerror="continue"` includes for a failing leaf and tail. With the existing
`esi_include_onerror` feature disabled, serial returned valid complete gzip
(224 wire bytes); the same pESI composition returned 58 bytes and failed with
`IncompleteRead` and gzip `EOFError`. Neither response exposed cookies or private
control headers. The complete serial response intentionally contains the
synthetic 503 component bodies under these native defaults; this is not a claim
that `onerror` suppresses them with that feature disabled.

Source review identified different non-200 handling in the pinned pESI and native
serial delivery code. The optional module now carries the reviewed
`serial-error-parity-v1` source patch. Its two full source replacements preserve
the upstream BSD notices. The canonical patch manifest SHA-256 is
`c4d07e49f3956a3efd120bb22858d0ac0f95b0718d514f4693b52c79b633f053`.
The builder checks both original sources and both replacement assets before any
replacement, and records the patch in a new build recipe and identity. The
native engine, global VMODs and administrator settings were not changed.

New artifact identities, separate from the initial ones above:

- pESI DSO SHA-256:
  `7195b45a9ab35238aa689abbf76f0179ea5eab5d629b9adb6116bdb56c9faf49`.
- Build identity:
  `0435788ea58c3d8ec8ffdc119c39b2c5c50c386420e7d5552b6dea73e1d4a8c6`.
- Hestia compatibility fingerprint:
  `17431d6b826fe20dde25184b3f9fbf7d76a3a03d4f43ec5b8340659947edd324`.
- Qualification identity:
  `6764696db6fa6b9b35eb8e5ce9b293e7c40693232389b82520deaa0edb1a4d3f`.

Both existing qualification scenarios passed on this same new DSO and the exact
unchanged cookie module. A private post-test metadata fixture initially requested
a fingerprint before publishing its readable runtime copy. The native tests had
already passed. Only metadata publication was corrected through the existing
owner, followed by verification of the actual published DSO and current
policy/module fingerprint; the passed native cases were not repeated.

The subsequent two-case composition cycle used the exact packaged new DSO and
the real Hestia candidate/render/apply owners in a normal native jail. The first
case repeated the exact failing default-feature-OFF mixed-include document.
Serial and parallel returned identical 224-byte valid gzip responses, complete
ordered HTML and the same two synthetic 503 components. The second explicitly
enabled `esi_include_onerror` only in its isolated test process and used all
`onerror="continue"` includes. Both modes returned identical 160-byte valid gzip,
omitted both error bodies and delivered the complete tail. The actual native
feature value was checked in each case. All four responses omitted cookies and
private control headers; public diagnostic headers remained available.

This establishes those specific behaviors. Mixed-include feature-ON abort
behavior and the separate private CAS conflict flow remain pending. Webuzo
lifecycle coverage is separate from the Hestia flows recorded here. Neither
source review nor the two initial qualification cases alone establish those
results. No release or production deployment is claimed.

One subsequent lifecycle case used the same patched DSO and matching witness,
through the retained isolated Hestia Fixture and existing owners. With the
option absent from state, actual native capabilities reported OFF and the
functional ESI request continued serially. Normal ON/OFF and a failed native
apply with rollback preserved the expected active generation and state. Both
actual optional DSO files were then moved out of their expected private and
readable locations while the current pointer remained present. The existing
prestart owner removed the import and a normal-jail restart served serial ESI.
After exact binary restoration, an intact old witness at the current expected
location was rejected: the module remained available but unverified and serial.
Restoring the original current witness restored the qualified ON state. The
cookie module, pointer and optional DSO bytes were checked unchanged at the end.

The first attempt at that lifecycle case stopped on a missing fixture hash
helper after three completed stages. Its failure and observations were retained.
Correcting only that fixture binding allowed the same failed case to pass;
neither the binary nor the completed qualification cases were rebuilt or rerun.
The completed case retained 24 before/held/after process observations around its
eight existing functional requests. These include actual manager/worker
`VmRSS`, `VmHWM`, threads, PID/start-time identities and CPU user/system ticks.
CPU deltas use only matching identities; restart counters are not subtracted
across different processes. Warm VCL/cache history affects RSS, and HWM is since
process birth, so these are functional observations, not an isolated module
memory-cost or peak-savings benchmark. Artifacts were exported, owned process
references reached zero and only the owned fixture paths were removed.

At that checkpoint, clean optional-module removal remained separate work in its
existing storage owner. The later root-command lifecycle below exercises that
operation while preserving the base adapter, cookie module and working serial
ESI. Whole-addon removal and deletion of lab directories remain distinct actions.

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

Webuzo lifecycle evidence remains platform-specific. A separately built binary
must not inherit these exact binary receipts blindly. Deterministic packaging of
the retained artifacts is complete; see [private packaging](PARALLEL-ESI-PACKAGING.md).
The lab builder records real tool/environment inputs, but cross-host compiler
reproducibility, build-path normalization and release distribution remain separate
work. The exact pESI binary retains debug build paths, so the resulting package
stays private. There is no release asset or production install from this record.

Private actors were stopped and their exact artifacts exported before cleanup.
The public tree contains synthetic fixtures and source-level evidence only, not
customer logs, browser cookie values, credentials or private runtime receipts.

## Root retirement with isolated operational bindings

The executable source anchor is
`7dcd9dafd5494cf642c67eee2a0ddbbb46565f25`. The two existing public-sibling and
prepared-private-owner qualification cases both passed in 11.543 seconds on that
source, using the same patched pESI and cookie DSOs recorded above. Neither
binary was rebuilt. The existing qualification owner bound the actual new
scenario inputs and event digests to these identities:

- Compatibility fingerprint:
  `dbe077eebd77eae296890175813b0ae820dc20d8c8153bf13bab4bc3470402c4`.
- Qualification identity:
  `c641cdde25a34a1e1a4834f1c8f485651762951a3bf37bea7ec44b47117203f3`.

No earlier witness was copied into those new results. Qualification observations
and the later root-removal lifecycle have separate retained evidence.

Two subsequent coherent lifecycle cases passed using real isolated systemd
units, native processes/cgroups, authenticated TCP CLI and the actual
`tools/manage.py remove-parallel-esi` root entry point. Recorded operational
bindings changed only the external unit names, paths, instance directories,
module search paths and endpoints in three nonprojected ownership files. The
other 351 original files, including all 12 projected adapter files and shared
native/policy sources, remained byte-identical. Private dispatchers supplied the
existing root-side cookie-module path argument and called the committed owners;
they supplied no process, CLI or unload-result stubs. The actual initial native
fingerprint and qualification headers matched the new identities before ON.

The active case observed an absent flag reporting default OFF, ON/OFF/ON,
physical absence of both optional DSO payloads with receipts retained, serial
prestart/restart, rejection of an intact old witness, restoration of the current
qualification, and qualified ON again. The actual root command then removed the
proved optional files, disabled stored choices and retained functional serial
ESI. Repeating the command preserved the actual manager PID/start identity.
Settings and administrator-secret bytes were unchanged; desired/applied state
changed only in the stored parallel switches. This repeat observation does not
establish a separate warm-HIT or worker-memory benchmark.

The inactive case used retained committed configuration with `installed=False`
and a known optional payload already absent. Both first and repeated root removal
completed without starting or enabling the unit. Native activation timestamps,
invocation identity, execution PID and restart history remained unchanged around
each call, alongside the inactive unit/cgroup/process checks.

The final explicit stop of the active fixture recorded PID 1 sending SIGTERM,
the child exiting with signal 15, and the manager exiting with status
`64/USAGE`. Systemd recorded that owned unit as `failed` with zero manager/control
PIDs, no job and no live cgroup processes. Its complete journal and terminal
status were retained. Closure used the existing owner's inactive-or-failed
terminal proof; only the owned failed unit was reset after verified export.
The installed global unit and native feature settings were not changed.

Two earlier attempts remain failed in the retained record. The first stopped
on a declared SDK-directory prerequisite before creating a root or unit; its
inactive case never ran. The second completed the active functional steps but
failed its final comparison of raw global `ExecStart` serialization after
`daemon-reload`; the inactive case again did not run. Files, native flags, unit
command and reported global `MainPID` were unchanged, while serialized start-time/PID
bookkeeping changed. The corrected fixture compares actual process identity,
loaded unit/dropin files and semantic unit settings, retaining raw stdout
separately. Those original failures were not rewritten as passes.

The successful cycle retained nine active and two inactive resource samples,
including six observed manager/worker PID/start identities in the active flow.
Actual global configuration/module hashes, modes and ownership, process identity,
feature flags and VM power state were preserved. Full artifacts were exported
before fresh zero-reference checks and marker/hash-guarded removal of two owned
roots, two owned unit files and their uploads. Earlier failed attempts remain
available separately.

This establishes root lifecycle behavior with the recorded isolated operational
bindings. Installed panel/global-unit rollout, native cookie-builder validation
and production deployment require their own attribution. Addon version remains
0.24.30; these observations do not constitute a release or a general performance
claim.
