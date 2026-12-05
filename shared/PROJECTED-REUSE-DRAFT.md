# Projected initial-document reuse proposal

**DRAFT: no native full projected replay or global capability activation.** The
portable context/candidate/leaf codec is qualified separately in
[`projected-reuse-codec.md`](../docs/projected-reuse-codec.md). Parsing is not
native ownership, signed-finalizer coupling or permission to replay. A bounded
owning v2 receiver/BODY bridge has isolated native qualification; actual
WordPress/early-template coupling remains separate. The qualified
original-body v1 in `SOURCE-BODY-ADMISSION.md` remains unchanged. This proposes
one existing journal candidate/finalizer with separately bounded nested grants.

## Actual owners

Initial complete-source prepare already uses the actual native transport/body
owner. Follow that owner and real cache participation. There is no global
SQL/native backend setting to invent. Existing standalone/verified-Basic Ajax
SQL ownership remains independent; never create a shadow SQL fallback or another
native body store. No new queue, PHP finalizer request or renderer is introduced.

Body-only permission can cover a genuine subset without skipping prepare/issuer.
Full replay needs every original private row and genuine no-cookie-work coverage.
Neither permission implies the other. Legacy whole-page reuse stays separate.

## Owning context and framing

An actual authenticated live owning reply can add integer `projectionReuseVersion:
1` and this separate eight-field `projectionReuseContext`:

```
{version: 1, role: "initial-script-reuse-v1",
 scriptSourceFormat: "complete-private-script-source-v1", javascriptPolicy,
 publicSemanticContext, publicationDigest, baseRepresentation, representation}
```

The namespace/current native lease stays in the outer actual source reply and
unchanged strict `sourceFrame`. Existing body support/base/context fields stay
exact. Absent new support means the exact v1 body-only wire.

`LP(s)` is U32 big-endian UTF-8 byte length followed by bytes. `U32`/`U64` below
are unsigned big-endian. Hashes are lowercase hex; JSON member order is irrelevant,
but scalar types, unknown fields and duplicates remain strict.

`baseRepresentation` is the actual native selected digest/Vary, not a URL guess.
FAST selector representation is SHA-256 of:

```
LP("ultracache-projected-representation-v1")
LP(scriptSourceFormat) LP(javascriptPolicy)
LP(publicSemanticContext) LP(baseRepresentation)
```

For policy `a*64`, semantic context `b*64`, base `c*64`, result:
`4be59f816a8b7609dda3a02c53bbec5ac81608a231f1a5698b16e32ba14ffbf5`.
The policy must include compiler/source-format revision and relevant settings,
not settings alone if compiler behavior changes.

## One candidate, combined v2

Construct body-only v1 when full replay is not proposed, including a proper body
subset. When the SAME genuine canonical body recipe covers every original row,
the producer can emit negotiated v2 of the SAME root member:

```
sourceBodyAdmission: {
 version: 2, context: <existing seven-field BODY context>,
 candidate: <unchanged genuine five-field v1 canonical candidate>,
 projectionReuse: {
  version: 1, context: <eight-field FAST context>,
  planDigest: <actual scriptProjection.planDigest>,
  inputBinding: <FAST input MAC>,
  eligible: <boolean>,
  cookieWork: {state: "none", validUntil: <real absolute bound>} | null
 }
}
```

There is one recipe and one existing backend-execution journal candidate. Retain
exact contexts/base, actual plan digest, input MACs, original body SHA/length and
provider/authority/lifetime facts, never plan/body/derived bytes or Cookie values.

`eligible: true` requires a genuine current no-work closure. False requires null
cookieWork and explicitly forbids full replay. After real shutdown issuers,
`finish_cookie_work` may monotonically revoke true to false in BOTH the same
journal candidate and emitted v2 view. It must not rewrite retained v2 into v1.
The immutable contexts/plan/MAC purposes remain; body permission is independent.
Never upgrade a false emitted proposal during finalization. Native remembers
that false proposal and rejects a nonnull full grant regardless of reply claims.

V2 rejects simultaneous root legacy `reuseCandidate`/`reuse`, duplicate/conflicting
versions or a second projection proposal. Do not select one ambiguous authority.
No v2 rule relaxes current v1 body or legacy whole-page decoders.

## One existing signed finalizer

V1 retains its exact proof. V2 uses the SAME signed v1 codec, early route, actual
method/URI, execution/challenge, delivery ID and REAL canonical recipe digest.
Its single `context.representation` is SHA-256 of:

```
LP("ultracache-source-combined-finalizer-v1")
LP(bodyContext.representation) LP(fastContext.representation)
LP(actual scriptProjection.planDigest)
```

Using BODY `d*64`, FAST vector above, plan `e*64`, result:
`72038bb45c6f9d1ee43e855f87e750025875507953617ea8702c047c3fb10e35`.

Native seals/verifies that actual plan before signing. PHP recomputes combined
purpose from the exact retained candidate and checks publication, recipe,
execution/input evidence and signed context. A plan hash alone grants nothing.

Existing input-MAC framing with the appropriate page representation produces
BODY, FAST and COMBINED bindings from the same real declared input frame. Only
COMBINED is the outer signed request binding. Each leaf uses its independently
checked BODY or FAST MAC. Never blindly replace a verified representation or
copy COMBINED binding into a leaf to make a formatter pass.

Draft independent context vectors are in
`../tests/fixtures/projected_reuse_context_draft_v1.json`: real canonical recipe,
one synthetic consumed Cookie, exact input/representation/finalizer frames,
three distinct leaf/outer MACs and body-only/full/late-loss/wrong-purpose cases.
They use only synthetic data. They establish expected framing, not provider,
native source or artifact admission. The existing input MAC uses domain
`ultracache-delivery-reuse-binding-v2` and its nine fields (site, host, scope,
epoch, native/WordPress/reuse policy, representation, recipe); publication remains
bound separately by the twelve-field finalizer proof. Do not silently add a
tenth input-MAC field or reuse the identity-evidence domain as a leaf binding.

The exact v2 reply is:

```
{schemaVersion: 1, requestId, originalUrl,
 sourceBodyAdmission: {
  version: 2, context: <BODY context>, projectionContext: <FAST context>,
  planDigest, body: <BODY inner reuse value>,
  projection: <FULL inner reuse value> | null
 }}
```

An inner reuse value is `{version:1,context:<12 fields>,recipe,admission}`.
BODY admission is exactly `{binding,validUntil,fragments}` with real body receipts
and no cookieWork. FULL admission independently requires every original row,
real no-work closure, body/identity/input/authority receipts and minimum natural
lifetimes. It uses FAST context/binding; BODY uses BODY context/binding.

Null full grant is refusal, not an empty no-work promise. Valid body permissions
survive full-only closure loss. Changed required inputs, source/privacy/ownership
invalidity are not silently reclassified as optional full failure.

Early HTTP freshness extraction: v1 uses
`sourceBodyAdmission.reuse.admission.validUntil`; v2 uses
`sourceBodyAdmission.body.admission.validUntil`. Existing media type/outcome/
freshness headers remain. Header freshness follows the BODY budget so absent or
expired optional full does not zero valid body admission. FULL is independently
bounded; its committed native metadata/artifact TTL uses its own stricter minimum.
There is no v2 `.reuse` member to search. Provider finalization still runs once.

## Semantic content identity, separate native lease

Do not rewrite or weaken the existing native frame/receipt. Its current context
includes generation/VXID/raw storage facts. The new semantic digest additionally
addresses reusable decoded meaning, with all current pinned-source checks intact.

Proposed SHA-256 frame:

```
LP("ultracache-public-semantic-context-v1") U32(1)
LP(siteId) LP(canonicalHost) LP(applicationScope)
LP(scriptSourceFormat) LP(javascriptPolicy) U32(originalOccurrenceCount)
for each occurrence in actual native event-tree preorder:
 U32(parentIndex; root=0xffffffff) U32(ordinal)
 LP(scope: "public"|"private") LP(host) LP(url) LP(applicationScope)
 public:
  LP(stable native representation) LP(decoded whole-body SHA256) U64(byteLength)
  LP(forwarded semantic-header digest; empty for non-forwarded child headers)
  U32(visibleRangeCount) [U64(offset) U64(length)]*
  U32(eventCount) [U64(offset) U32(order) U32(childIndex)]*
 private:
  LP(actual descriptor digest) U64(descriptorOccurrenceCount)
```

Walk actual events ordered by `(offset,order)`, root first, private boundaries
terminal; repeated objects remain distinct occurrences. Indices are positions
in that list, never URL-derived identities. Visible ranges are a digest-only
union of positive adjacent output ranges. Actual frame zero gzip extents stay
unchanged; hidden ESI syntax never becomes output. Exclude physical VXIDs, request
frame IDs, compressed/gzip storage offsets and vector addresses from this digest.
Changed decoded bytes/topology/scope/variant/policy must miss or fail current proof.

The per-node stable representation uses the actual selected native pin digest
and actual binary `OA_VARY`, not the existing inventory's physical representation
(which additionally binds raw packed headers). SHA-256 framing is:

```
LP("ultracache-public-semantic-representation-v1")
LP(actual selected 32-byte digest) LP(actual binary OA_VARY; empty if absent)
```

The existing BODY base representation and current frame/receipt stay unchanged.
The root's actual selected forwarded HTML header semantics are separate from
private prepare JSON's media type and later final-document headers. Public child
headers do not become parent CSP/content headers: the existing COPY owner only
forwards their real issuer fields. Do not bind a child's unforwarded CSP to the
document semantic identity or mistake excluding it for permission to skip an issuer.

Use the existing final-header selection owner/filter, not a second header
denylist. Canonicalize only the selected semantic fields: lowercase ASCII field
names, group names in lexical order, keep repeated values in their actual order,
trim only leading/trailing SP/HTAB in values. Preserve internal whitespace, value
case, quoting and separate fields; never comma-fold. Unknown forwarded names
remain bound. Invalid names, control characters or duplicate ownership of HTML
Content-Type fail framing. SHA-256 framing is:

```
LP("ultracache-forwarded-semantic-headers-v1") U32(1)
LP(actual final HTML Content-Type including charset; empty only if absent)
U32(selectedFieldCount) [LP(lowercase name) LP(trimmed exact value)]*
```

The portable header helper frames only explicitly supplied selected fields;
it does not choose headers or inspect packed-header storage. The internal native
producer calls the existing selector on the actual selected root response and
uses the same already frozen decoded views and actual native pin digest/Vary
to compute a separate `semantic_context` field. It does not expose a new reply
field, support bit or reuse grant. Integration retains the existing
operational/hop/freshness/encoding/length/internal exclusions under their actual
owner. PHP echoes native semantic metadata; it never invents it.

Current native manifest/selection/pin checks bracket this computation. A missing
optional semantic digest leaves the original frame ID/context, lease and BODY
base unchanged; it cannot be interpreted as projected-reuse support. The tree
canonicalizer neither refetches nor reparses native ESI, changes real extents,
shortens the original-unit ledger or grants new authority.

Actual final prepare headers remain independently authoritative. A full artifact
must qualify/retain those exact final headers and their current document-local
CSP/nonce lifecycle, including root/prepare divergence. A public-source digest
cannot prove that evidence. Missing evidence declines only full replay while
preserving actual prepare/original-body delivery; CSP alone is not a blanket veto.

Keep the existing response owners distinct: an ordinary source COPY delivers
the selected public HTML parent's browser policy. The private preparation's JSON
transport CSP is not a second HTML policy to override, combine or intersect with
it. A genuine `privateDocument` instead owns its actual HTML headers through the
existing document selector. Capture any additional prepare context privately for
full-reuse proof; do not change these existing response semantics. An unqualified
divergence declines optional full reuse, preserving the valid original delivery.

## Native-owned typed private artifact

Build only from the actual already bound projection/original COPY ledger. PHP
does not upload another artifact or store it in SQL metadata. Exact derived bytes
belong to a typed value in the SAME existing HSH private-object owner/store.
Original private bodies remain in their individual objects. No expanded page
snapshot or public derived-byte admission is created.

Structural template:

```
{version:1,scriptSourceFormat,javascriptPolicy,publicSemanticContext,
 applicationScope,sourceSha256,sha256,
 units:[{scope,bodySha256,byteLength},...],
 derivedUnits:[{bodySha256,byteLength,origin:{sha256,spans}},...],
 segments:[{unit,offset,length,sha256},...]}
```

Original units follow semantic preorder and include omitted/empty originals.
Derived indices follow originals in first-use order in the accepted output
segments. Every derived unit must be used. Lexical order of old opaque refs is
not template order; changing those refs cannot change the template or payload.
Origin spans use the same four fields as segments, refer only to originals and
must prove one contiguous interval in the original composed output. Output
ranges must be visible. Source/final stream hashes are exact; zero output spans
are omitted, zero original bodies valid. Exact derived bytes remain unchanged.

Canonical template bytes:

```
LP("ultracache-initial-script-template-v1") U32(1)
LP(scriptSourceFormat) LP(javascriptPolicy) LP(publicSemanticContext)
LP(applicationScope) LP(sourceSha256) LP(sha256)
U32(unitCount) [LP(scope) LP(bodySha256) U64(byteLength)]*
U32(derivedCount)
 [LP(bodySha256) U64(byteLength) LP(origin.sha256)
  U32(originSpanCount) [U32(unit) U64(offset) U64(length) LP(sha256)]*]*
U32(segmentCount) [U32(unit) U64(offset) U64(length) LP(sha256)]*
```

`templateDigest = SHA256(templateBytes)`. Artifact payload is exactly:

```
LP("ultracache-initial-script-artifact-v1")
U64(templateByteLength) templateBytes
U32(derivedCount) [U64(derivedByteLength) exactDerivedBytes]*
```

Order/length/hash must match template. Artifact SHA hashes all payload bytes;
its byteLength is exact. Zero derived units are valid. No old frame/unit refs,
request-bound private generations or imagined execution become replay authority.

## Union grant, reference and committed value

Registry insertion can originate across every source. Grant the artifact the
union of ALL original private identities, consumed inputs and tag authorities,
including omitted units. Never attach it to one convenient provider.

Proposed unionGrantDigest is SHA-256 of:

```
LP("ultracache-projection-union-grant-v1") U32(descriptorCount)
for each actual descriptor sorted by digest:
 LP(descriptor) LP(cacheKey) LP(cacheTags) LP(bodySha256) U64(byteLength)
 LP(identityState) LP(owner; empty only for true anonymous)
 LP(identityBinding) LP(complete render-input binding)
 U32(authorityCount)
 [LP(tag) LP(contentRevision) LP(generation)]* sorted by tag
```

Require genuine complete inputs. No missing declaration becomes invented zero
input. Natural source/body/identity/nonce/provider/cookie-work and actual object
freshness bounds all remain; use their minimum, never sliding TTL/clock guesses
or a new duration. Equal semantic refill can rebind only within still-valid real
grants, not extend an expired grant or turn no-store into retention permission.

For the existing whole-FULL wire, the complete render-input binding above is
its genuine aggregate FAST admission binding over the complete `recipe.inputs`.
Each original descriptor remains associated with that same complete binding,
alongside its individual identity binding and current tag authority. The actual
producer does not emit per-row render-input extensions on this path. Do not
require those optional extensions, infer zero inputs from their absence, or
widen the application wire merely to duplicate the complete aggregate proof.

Artifact key is HMAC-SHA256 with the existing reuseKey over:

```
LP("ultracache-projection-artifact-object-v1")
LP(siteId) LP(canonicalHost) LP(scope) LP(epoch) LP(incarnation) LP(scopeRevision)
LP(nativePolicy) LP(wordpressPolicy) LP(reusePolicy)
LP(FAST representation) LP(real recipeDigest) LP(FAST input binding)
LP(unionGrantDigest) LP(templateDigest) LP(artifact SHA256)
```

Derive its URI natively in the existing private namespace, not a new public PHP
endpoint. Typed markers distinguish artifact and committed projection metadata.
Exact seven-field reference:

```
{version:1,kind:"initial-script-artifact-v1",storage:"native",
 key,sha256,byteLength,templateDigest}
```

Discovery retains a declaration/recipe, not a global replacement containing one
visitor's artifact digest. Existing metadata keys use FAST representation, real
recipe and FAST input binding. Per-owner committed metadata adds this reference
to the qualified full leaf. The native commit marker is issued only after all
required actual bodies/artifact/union grants/current pins qualify; a PHP proposal
cannot manufacture it.

Finite sequence: existing provider finalizer -> original body fills -> artifact
fill -> native committed metadata fill -> actual original parent. Same private
virtual source/worker lifecycle, one transition per actual operation. Full
publication failure does not revoke qualified individual body objects.

## Hot HIT and same-acquisition MISS

Preserve legacy fast reuse. For projected reuse acquire the canonical public
inventory once, compute semantic context, look up same-owner metadata, every
original private body and artifact. Verify complete original coverage, input
MACs, scope/policy/revision/tag grants, actual object identity, natural lifetimes
and hashes. An artifact/template hash alone is never permission.

HIT issues an explicit retained-proof frame, not fake CAPTURED/awaiting backend
execution. Current pins/body materialization authorize fresh occurrence refs and
private generations. Resolve the template only through that new origin ledger;
check all origins, streams, omitted bindings and final current objects. No opaque
HTML substitution. Embedded old runtime registry IDs need real document-local
initial-entry qualification and never become native authorization.

MISS resumes the actual fresh prepare from the SAME acquired inventory/results,
without restart/refetch/second renderer. Replace the public_inventory early-return
with an explicit acquired state and checked freeze transition. Busy/missing or
invalid cache entries are ordinary misses, never parking or fake accepted rows.

## Native implementation and remaining acceptance

The native writer and hot materializer now implement the finite typed-object
sequence and explicit retained-proof frame. See
[native projected source reuse](../docs/projected-source-reuse.md) for metadata
framing, independent header/cookie observations, lifecycle and test scope.

The combined v2/nested leaf framing and frame-neutral collect/rebind/union/key
codecs have focused coverage. Actual WordPress hot acceptance and
document-local runtime-ID/CSP/nonce proof remain separate requirements.
Test actual native closure loss with valid body leaf, owner/state/lease changes, eviction,
equivalent refill, no-refetch MISS, ambiguous metadata and omitted-unit invalidity.
No cold-inline, Defer/Delay, authored async/module or full pESI projected-replay
qualification is implied by the portable codecs or synthetic native tests.
