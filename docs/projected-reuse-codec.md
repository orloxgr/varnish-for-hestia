# Dormant projected-reuse codec qualification

The initial checkpoint implemented portable metadata parsing and framing only.
At that checkpoint there was no native v2 caller, VCC entry, capability advertisement, source acquisition,
finalizer scheduling, artifact retention, replay or cache admission. Basic is
unchanged. The qualified original-body v1 runtime remains active independently.

The protocol under review is in
[`PROJECTED-REUSE-DRAFT.md`](../shared/PROJECTED-REUSE-DRAFT.md). The portable codec
uses the existing JSON reader, canonical recipe decoder, input-MAC framing and
signed-v1 finalizer proof/header encoder. Its success is not a native grant.

## Implemented component

- Strict FAST8 contexts and purpose-separated FAST/combined representations.
- One v2 candidate containing the unchanged original five-field candidate,
  BODY7, FAST8, actual-plan identity and nullable full-reuse cookie closure.
- One v2 finalizer wrapper with separate original-body and optional projected
  leaves. BODY requires byte receipts and forbids cookie-work authority; PROJECTED
  requires both byte receipts and real `cookieWork: {state: "none", validUntil}`.
- Exact field sets, scalar types, digest shapes, duplicate rejection, canonical
  recipes, descriptor coverage, authority coverage and natural deadline bounds.
- Cross-leaf purpose, policy/publication, original byte identity and recipe checks.
  Metadata matching refuses a full leaf when its candidate has lost eligibility.
- The pre-existing legacy parser keeps its original fields and cookie closure;
  the original-body v1 parser keeps byte receipts without cookie-work authority.

The private owner must still independently qualify the actual current native
source/plan, original input MACs, ownership, provider/CAS generations, live
namespace, all original units and deadlines. These functions do not perform
those operations and cannot replace them.

## Bounded checks

Two sequential isolated Linux cycles used the installed Varnish SDK, an owned
module output directory and disposable source exports. Neither installed a shared
module nor changed shared service configuration. Each ran exactly two methods:

1. C136: pinned independent representation/input-MAC/signed-header vectors and
   closed candidate grammar; separate leaf purposes, full-false/null behavior,
   malformed/duplicate rejection and exact v1/legacy controls. Both passed.
2. C137: real unchanged v1 original-body native storage/readback without repeat
   provider rendering; wrong original SHA refusing only admission while keeping
   the original projected response. Both passed using the default native jail.

Both built the same module SHA-256:
`80703461027e99b2831a5b707db89433247a1f17eaf12e3b783e6236fbc5ef66`.

The source archive SHA-256 values were
`acd9eeec3c2b3bc05f9219a8d1941f6538eb60efb9512f5754e2c743ba788f67`
and `bf2727b0a8f12355d3fd9b6af9565ea96ae7b125b27b748a80e59135d6e0f3b4`.
Their private evidence archive hashes were
`05a4095eefb4ace89546e8a717d5566192a4de8a0544d473759a84185337bb2b`
and `175352b6753bb8badadc0c147ce7d34c76f134ccbcee8fef5f58b3bf990b14e3`.
The source manifests pinned the same staged Git tree; ZIP archive hashes differ
because container timestamps are not a canonical source identity.

All owned processes were terminal, no owned references remained, shared service
states/PIDs were unchanged, and evidence was exported before guarded cleanup.
The local Windows compiler attempt ran zero cases because the environment lacked
zlib headers and its old compiler rejected existing source diagnostics; it was
not counted as qualification and no build warnings were suppressed.

## Remaining work

An actual signed-v2 early finalizer/native coupling test is still required. The
portable record tests use synthetic metadata, not real provider or native
authority. They do not prove full artifact replay, hot-HIT behavior, semantic
header identity, eviction/refill behavior or projected pESI support. Those are
separate implementation and acceptance steps. No release, live installation or
default feature activation is part of this checkpoint.

## Dormant semantic framing helpers

A subsequent C138 isolated installed-SDK build and exactly two portable methods
qualified the proposed per-node representation/header frames. The representation
uses the explicitly supplied actual binary selected digest and binary Vary,
under its own domain. Header framing consumes only fields explicitly selected by
the owning caller: it has no independent selection policy or exclusions.

Independent vectors and mutation controls cover exact binary bytes, separate hash
domains, field-name case/order, outer OWS, repeated CSP value order, changed
nonce/charset/unknown forwarded fields, invalid names/CRLF/control bytes and
duplicate ownership of Content-Type. Both methods passed. Source archive:
`c553ea12517176c98e9f37c69746cb895ef78348b6798267b9f0e0e96227d6ce`;
module: `4af8b304a213bc40a84897e1bae75c4114733edb07ad82ab645b3f23df8c4632`;
private evidence: `46e2a5b76be6b962a3247263aa005145df9535ad45cb14207ed5469749f3bde0`.
Shared services were unchanged, no owned references remained, and guarded cleanup
completed after evidence export.

At C138 these helpers had no native caller and did not produce
`publicSemanticContext`. A frame function taking caller-supplied values is
neither proof of native capture nor permission to reuse final document headers.

## Internal same-frozen-tree producer

The subsequent source-frame integration computes an internal `semantic_context`
on the original selected-parent DELIVER, before prepare JSON. It uses the same
already decoded frozen unit views, actual selected native pin digest/binary Vary,
the existing `delivery_document_headers()` selector on the selected root response,
and separately its actual HTML Content-Type. It performs no second acquisition,
decoder or renderer. Child CSP/content headers are not forwarded and receive no
document semantic-header identity. Actual issuer forwarding is unchanged.

The portable tree canonicalizer assigns native event-tree preorder independent of
acquisition completion/allocation order. It retains each repeated occurrence,
whole decoded body SHA/length, scopes/variant, root headers, actual private
descriptor/count, visible ranges and child event order. It verifies structural
coverage and merges only positive adjacent visible ranges for the digest, leaving
real zero extents/vector facts intact. Existing native manifest/current-pin checks
bracket the computation. A missing optional digest clears only that field and
leaves the original frame ID/context/lease and BODY base unchanged.

Three sequential isolated installed-SDK cycles ran exactly two methods each:

- C139: independent pinned tree frame/storage-invariance and changed-content,
  topology, variant, header, descriptor and invalid-structure controls. Both pass.
- C140: existing actual production source-frame projection identity/native-gzip
  controls. Both pass with the internal producer in the module.
- C141: after source-comment clarification only, final exact-source independent
  tree/storage-invariance and actual native-gzip projection controls. Both pass.

Final C141 source archive:
`ec8e9f2075110e7739adc0fa90729236e404ca9cb23e77432b3ea4c6e96b6e81`;
module: `5322220c1fcffee752163b03ec4be1b149b30bb4d8f2cd79e4db96afe4c67ffc`;
private evidence: `d8d63d3cdb17cbb29fe354d9449c1dfbab42abe606fdcd5d6b7852bc0007797b`.
C139/C140 used module
`bac7212d1ee02309381ad09d9c0116ce5416042199759dc96cddd630eeef426e`,
source archives `f7d9fb0181f64a9a36d07dff0fd63855f14f063ff3ab8f8b6d2ce9bdc854b804`
and `aa056bf9d974571ee9cf1e2faf2cfc604368a2a15c2aafa7dc54ac87f4c9d645`,
and private evidence hashes
`0d48e1b84445adf9c06d93305ef4528407b9ab2b2108253a35ecff434a7df644`
and `32ffacd1ba63a30d637d7e8c5ce965fc5b3cef71adb8842b2dc39146dba59ad3`.
All cycles ended with terminal owned processes, no owned references, unchanged
shared service states/PIDs, and evidence export before guarded cleanup. Actual
native projection cases used default jailed workers.

At that internal-producer checkpoint there was no new reply field/support bit,
VCC entry or FAST admission path.
The portable tree tests use independent resolved metadata fixtures; normal runtime
regressions prove the existing path remains intact, not that an emitted FAST tuple
was observed. Actual authenticated owning tuple/early signed-v2 native coupling,
final-document header/CSP lifecycle proof and full artifact replay remain separate
implementation and acceptance gates.

## Owning v2 metadata receiver and original-body bridge

Only the existing authenticated live complete-source/body operation can negotiate
the implemented v2 metadata receiver, from its actual native semantic context and
BODY base. The sibling FAST8 tuple is computed by that same owner; it is not a
global full-replay capability or a fabricated application echo. Default application
registration remains off. The native receiver verifies all actual original private
occurrences, including originals omitted by projection, and checks the pending
then actually sealed projection digest before one existing combined-purpose
finalizer. The original source-frame and BODY/native base are not overwritten.

The outer combined representation/input MAC remain separate from independently
derived BODY/FAST leaf representations/MACs. Generic record-currentness takes an
explicit expected leaf purpose; it never temporarily rewrites the native base or
copies the outer MAC into a leaf. Returned FULL metadata is independently checked
against actual current inputs, scope, provider authority, original bytes and
natural deadlines, then freed unused. Only BODY uses existing finite original
object fills. No artifact write/discovery, derived-byte retention, prepare skip or
whole-page HIT is installed. A false proposal cannot acquire FULL later. Optional
protocol/admission refusal preserves the valid checked projection/COPY; actual
source/privacy/currentness failure retains its existing real error behavior.

The first actual owning-tuple tests C142/C143 failed because request-local public
PASS children intentionally keep copied source bytes and capture metadata without
an objcore reference. Deferred variant capture at freeze incorrectly required that
reference, leaving the optional semantic field unavailable. Those failures and the
fixed-literal Debug diagnosis are retained separately. The fix captures the actual
selected digest/binary Vary while the real root/child object owner is still live.
Freeze consumes that captured digest without adding a reference, HSH lookup,
refetch or weakened currentness check. The original copied-byte/scope lifetime
remains unchanged.

Three subsequent isolated SDK cycles each ran exactly two native scenarios on the
same final module, all passing:

- C144 observed actual FAST8, independently recomputed FAST representation and
  combined signed-v1 proof/three distinct input MACs, stable public semantics across
  A/B/A with distinct actual current frame leases, and original-body reuse without
  repeat synthetic provider render. FULL was validated then unused; a false
  closure preserved BODY and the actual unrelated prepare issuer. Every complete
  response remained FILL.
- C145 qualified the original v1 proper subset/unnegotiated producer path and
  wrong-original-SHA admission refusal with unchanged current response.
- C146 qualified wrong-actual-plan and false-to-nonnull-FULL refusals. Original
  checked projection remained HTTP 200/FILL, without admission, refetch or a
  repeated renderer within the operation.

Final module SHA-256:
`15aa56f18ad891a7a8594f857e48f482a5610a589a0e8c6f3c906f395a85e053`.
Source archive SHA-256 values for C144/C145/C146 respectively:
`65b005f0439427ca214985b52d058dd72593602914de191fa775999dd9cbb8f2`,
`029b3a32be3ace4ca099f7b297db93b49f7b24fba3edfc73864c493fc578365a`,
`b28c61e154afee9304fd691eb108f271675f21794fc1f8bbd62b5b4d131bec73`.
Private evidence archive hashes respectively:
`33ad7d4ee075c269e1efa432515c5e1a1d63f4bc63f25f8141269ae32cb8c1ee`,
`88bcb6d6b6f596fe63387338d90b431f21e2938f5884c5cebf590da36f24fbe7`,
`2c6f00e70d4d89723c9dada713ef2481cea9eaf754f7c1543c2d076c8f6e9a83`.
All used default jailed workers and ended terminal with no owned references,
unchanged shared service states/PIDs, and evidence exported before guarded cleanup.

These are actual native transport/ownership checks with a synthetic authenticated
provider/finalizer. Actual WordPress SQL/lifecycle/early-template freshness/browser
v2 coupling is still required. They do not qualify full artifacts or projected
whole-page replay. No release, live install or global/default activation follows.

## Portable typed artifact collector

The next component collects the agreed template/payload from original and
projected COPY ledgers plus their actual original-unit reference map. It
rechecks exact original/final stream hashes, unit bytes, plan digest, visible
ranges and contiguous original-only derived origins. All originals stay in
the template, including omitted and empty private units. Derived units are
remapped to first use in the accepted output; old opaque references, generation
strings and lexical derived ordering do not enter the stored template.

Only exact derived bytes enter the payload. Original private bodies are not
serialized into it. Temporary validation buffers are cleared after hashing;
they do not become retained expanded-page objects. Zero derived units and empty
output remain valid structural cases with the complete original ledger.

This portable collector is not connected to runtime admission, discovery,
private object writes or replay. It cannot establish current native ownership,
final response headers, document-local runtime lifecycle or a union grant.
Those facts remain prerequisites of the real native caller; a valid template
or payload hash is insufficient. FULL leaves remain validated then unused.

The first installed-SDK pair failed for the missing collector. Subsequent
focused pairs passed independent exact template/payload bytes, renamed current
references/generations and reversed lexical derived order, retained omitted
bindings, hidden/noncontiguous/ambiguous-origin refusals, empty/zero-derived
output and wrong stream-hash/policy refusals. The existing plan grammar already
rejects an unused derived row before collection; that rejection is not a new
collector grant. No application/browser or full native replay claim follows.

## Portable artifact reader and fresh-ledger rebinding

The strict binary reader checks exact payload/template hashes, length prefixes,
version/format, current semantic context/policy/scope, every original unit's
scope/hash/length, canonical first-use order, exact derived bytes and full input
consumption. Allocation counts are bounded by actual remaining framing bytes.
It refuses trailing data, truncated/changed bodies, impossible lengths/counts,
unbound original ranges and changed omitted units, even with freshly recomputed
outer hashes.

Rebinding reconstructs projection metadata using the supplied current original
ledger's refs and generations plus current frame/context/manifest. It validates
visible spans, original-only contiguous derived origins and exact source/final
streams, then computes a new plan digest. Derived bytes stay exact. Empty output
and zero-derived artifacts retain all original bindings.

This operation changes no native frame phase and creates no execution, object
pin, issuer permission or retained grant. A caller cannot use this codec to fake
a captured prepare. Real retained-proof frame creation, current union authority,
header/CSP lifecycle, private storage/commit and same-acquisition hot lookup/MISS
remain unimplemented runtime gates. FULL is still validated then unused.

An initial two-case missing-reader failure preceded implementation. Two focused
SDK pairs then passed exact fresh-ref/generation canonical output, changed
omitted/context/hash and malformed payload refusals, empty/zero-derived output,
noncanonical derived use and allocation-overflow framing refusals. These are
portable codec checks, not native replay or browser acceptance.

An actual native header-ownership pair separately verifies a selected public
HTML parent with a different private prepare JSON CSP/semantic field: ordinary
source COPY retains the root HTML policy for both private owners. Its paired
existing privateDocument case retains the actual fresh document CSP/headers and
leaves the cached public parent unchanged. These checks introduce no header
override/merge rule or full-reuse grant.

## Portable all-original union and artifact key

The FULL-union codec deterministically binds every original descriptor's real
cache key/tags, original byte hash/length, identity state/owner/binding and all
tag revision/generation facts. Descriptor and authority lists have canonical
sorting. Its complete render-input binding is the genuine aggregate FAST MAC
over the complete FULL recipe. Individual identity declarations remain required;
optional per-row render-input extensions are not a new admission requirement.
BODY alone has no closed cookie-work grant and cannot supply this union.

The artifact key uses the existing reuse key and the agreed separate HMAC domain,
including actual scope incarnation/revision, policies, FAST representation, real
recipe/input MAC, union digest and exact template/artifact hashes. It deliberately
excludes physical/public publication identity so a proven equivalent refill can
rebind while all genuine current source/private grants and lifetimes still hold.
This does not extend any natural deadline or grant validity to a different source.

The initial missing-component pair failed. The implemented codec pair passed
independent exact framing/HMAC, row/tag order invariance, personal/anonymous and
genuine empty original coverage, changed identity/input/authority/body/cache and
artifact dimensions, missing aggregate declaration and BODY-only refusal. These
portable functions create no native identity, object, lookup or replay authority.
