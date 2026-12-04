# Internal public source acquisition

Status: internal, dormant acquisition component. No production caller, VCC
entry, capability advertisement, application handoff, projected private metadata
or JavaScript projection is implemented by this component. Existing legacy
private reuse and Basic remain unchanged.

## Implemented source components

`delivery_public_inventory.c` owns one request-local node per actual public ESI
placement. Repeated URLs remain separate occurrences with a parent, ordinal,
native vector position and storage offset. Attaching a public source discovers
its own nested placements from its immutable native ESI vector. Private
boundaries require an explicitly authenticated opaque reference; URL patterns
and cookies cannot classify them. They have no source body or acquired subtree.
The original native verbatim/skip extents remain explicit, including omissions
without an include. Hidden fallback bytes such as `esi:remove` content must not
be passed to the application parser as browser-visible executable source.

Every attached public source owns an independent pin, exact stored body/vector
copies, generation, canonical representation, authority identity, encoding and
original freshness deadline. An unresolved, refused, expired or revoked node
cannot produce a completed context. Canonical occurrence numbering makes the
context independent of child acquisition completion order. Entry mode and the
explicit JavaScript policy participate in the domain-separated internal digest.
It is not a wire/MAC format agreed with the application.

`delivery_public_inventory_runtime.c` supplies the dormant selected-object
capture primitive to the existing TOP continuation. It reads the actual
selected object's native digest/Vary, obtains an independent reference through
the existing read-only native lookup and copies the finished object's bytes.
It refuses fetching objects, guest publications, personal/private objects,
issuer fields, expired selections and unavailable authority. Initial root
support is deliberately limited to committed native raw-source receipts;
public children use the existing approved public-fragment response contract.
Other legitimate raw-parent provenance is not yet integrated.

Revalidation uses the actual captured canonical digest and request-header
snapshot for native Vary/BAN lookup, not a reconstruction from the URL or the
private body-key namespace. The request snapshot is private to the pin and is
never serialized into the public inventory. Declaration/registry/public
revision and receipt checks remain separate. The TOP finalizer releases all
pins and snapshots. No original cache object, byte sequence or ESI vector is
modified and there is no fetch or additional application render.

## Exact remaining control-flow boundary

The current hot entry in `vmod_delivery_deliver` calls
`delivery_reuse_capture_parent` and then `delivery_reuse_try_hit` before native
ESI child requests exist. The existing public-seed continuation probes public
children later through real receive/hash restarts; its signed ticket provides
URL/count coverage, not the nested occurrence tree. The new capture primitive
does not yet dispatch these probes or delay projected metadata lookup.

Canonical child selection must run through the real receive and hash path:
application/site selection, fragment routing, custom receive code, cookie
projection, normalized key, selection epoch, native site/aggressive dimensions
and native Vary. The existing private-object lookup digest cannot substitute
for this. The dispatcher must position this component at each actual selected
public child, resolve every private boundary through authenticated authority,
complete the tree, and revalidate the final context at projected metadata's
actual lookup/commit boundary. Missing/busy children need explicit acquisition
outcomes; they cannot be replaced by WordPress source-cache bytes or another
render. Cold bytes absent before their first producer invocation likewise need
an agreed later lifecycle boundary.

None of that integration is enabled here. The future handoff, entry-mode
identity, immutable source readback and separate projected metadata namespace
still require joint application/adapter agreement. No existing useful legacy
record is rekeyed or vetoed by the dormant inventory.

## Coordinate and execution limits

The decoder follows the pinned engine's [ESI vector opcodes](https://github.com/varnish/varnish/blob/ffd36e9db9a1ec2bf6637deda180a87d40a13d0f/bin/vinyld/cache/cache_esi.h)
and [native delivery order](https://github.com/varnish/varnish/blob/ffd36e9db9a1ec2bf6637deda180a87d40a13d0f/bin/vinyld/cache/cache_esi_deliver.c).
Storage offsets are explicitly not proposed HTML projection spans: gzip vector
positions address compressed storage. The internal `delivery_public_view.c`
component now decodes identity/gzip bytes and maps actual native run boundaries
to decoded authored-byte coordinates. It validates complete gzip termination,
CRC/ISIZE and each native verbatim run's declared decoded length and CRC. It
keeps opaque native generation separate from decoded body/extent hashes and
ordered zero-width insertion events. No tags are parsed or reconstructed.
An application handoff still requires its own agreed ownership contract. An
inline script can cross a private nonce boundary; no assumption is made that a
JavaScript record or family fits in one source unit. Future logical composition
must map ordered, possibly multi-unit spans to those original bytes.
The engine excludes final deflate padding and CRC/ISIZE from its gzip vector.
Actual native `OA_GZIPBITS` start/last/stop evidence bounds that remaining tail;
the decoder retains it as a non-output storage extent. An arbitrary suffix or
an approximate byte allowance cannot close a source. Zero-length native
vector runs are rejected. Current authority lookup also rechecks the longest
application scope for the exact URL, including scopes registered after capture.

## Stored markup versus native insertion events

The reviewed pinned [identity ESI fetch filter](https://github.com/varnish/varnish/blob/ffd36e9db9a1ec2bf6637deda180a87d40a13d0f/bin/vinyld/cache/cache_esi_fetch.c#L268)
passes its storage buffer through while the parser records ESI metadata. In the
gzip path the parser sends both skipped and verbatim input bytes through the
compressor. A separate two-case native encoding cycle confirmed exact original
authored bytes in the selected identity object and after full decompression of
the selected `esi_gzip` object. The source contained adjacent repeated includes,
an omitted script inside `esi:remove`, and a private nonce include inside a
script. The delivered response omitted the hidden script and composed the nonce.

This does not make an include's original positive-length tag span available in
the vector. An include opcode carries ordered host/URL data, not a tag length.
The pinned [include emitter](https://github.com/varnish/varnish/blob/ffd36e9db9a1ec2bf6637deda180a87d40a13d0f/bin/vinyld/cache/cache_esi_parse.c#L476)
may defer and merge skipped runs. Original markup still existing is not proof
that a particular run belongs exclusively to a particular include. Preserve
ordered zero-width insertion events separately from actual native skip extents;
do not reconstruct tags from URLs or split merged spans by guesswork. Gzip
storage positions themselves must never be supplied as application coordinates.

The observed repeated includes in this encoding fixture had different storage
cursors. An initial assertion that they must share a cursor was incorrect and
the original failed run was retained. The corrected cycle establishes byte
retention, ordered events and omission behavior, not same-position occurrences
or a general authored-span mapping algorithm.

## Current validation

Two portable real-C cases cover repeated/nested occurrences with reversed
acquisition order, topology/generation/entry-mode identity, a private boundary
inside a script, incomplete/revoked/expired evidence, rejected reattachment,
truncated vectors, gzip coordinate separation and exactly-once pin cleanup.
Object handles, callbacks and vectors in these tests are synthetic. They do not
qualify native object lookup/Vary, the dormant native capture wrapper, a running
Varnish pipeline, WordPress, browser execution or private no-PHP reuse.

Subsequent disposable tests compiled the complete module against the actual
supported Varnish SDK. A fixture-only private entry exercised root acquisition
on a real retained raw object, its native three-occurrence vector and native
current lookup. Actual object retirement then refused the context while the
original response remained intact. A second pair covered a real native
gzip/ESI object with its actual gzip-bit attributes and an application scope
registered more specifically while the original pin was held.

Those entries and barrier instrumentation exist only in private source exports,
not production VCC or code. Boundary classification in the fixtures is explicitly
synthetic. These checks do not qualify automatic public-child dispatch, actual
nested public-object acquisition, decoded authored spans, the application
handoff or WordPress/browser/private reuse. Tests used the ordinary native jail;
owned managers and processes terminated and disposable files were exported then
removed. Installed services, panel and production configuration stayed unchanged.
An initial SDK signature failure and an initially uncompressed gzip fixture
were retained separately; neither is counted as a passing native case.

The decoded-view component subsequently passed two real native encoding cases:
its C-decoded body equaled the original bytes in both identity and gzip, and the
same three decoded event coordinates were recovered across the two different
storage representations. Separate cases changed a copy's gzip trailer CRC and
truncated a copy's trailer; both refused a view and left the selected original
response unchanged. Two portable real-C cases cover exact identity omission
hashes/events and standard gzip decoding with CRC/truncation rejection. The
complete uninstrumented module compiled against the supported SDK as well.
These establish internal decoded transport coordinates for the exercised native
filter chains, not application authorization, a plan/readback wire contract,
canonical child dispatch or cold single-render delivery.
