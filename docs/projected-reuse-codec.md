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

These helpers have no native caller and do not produce `publicSemanticContext`.
Actual same-frozen-tree traversal and existing native final-header selection
integration remain pending. A frame function taking caller-supplied values is
neither proof of native capture nor permission to reuse final document headers.
