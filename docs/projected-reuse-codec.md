# Dormant projected-reuse codec qualification

This checkpoint implements portable metadata parsing and framing only. There is
no native v2 caller, VCC entry, capability advertisement, source acquisition,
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

There is still no new reply field/support bit, VCC entry or FAST admission path.
The portable tree tests use independent resolved metadata fixtures; normal runtime
regressions prove the existing path remains intact, not that an emitted FAST tuple
was observed. Actual authenticated owning tuple/early signed-v2 native coupling,
final-document header/CSP lifecycle proof and full artifact replay remain separate
implementation and acceptance gates.
