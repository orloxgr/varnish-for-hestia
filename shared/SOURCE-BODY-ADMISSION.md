# Complete private-source body admission

Status: portable wire decoders only. No runtime support flag or cache admission
is enabled by this checkpoint. The actual native fill sequence and application
producer/finalizer integration require separate qualification.

This protocol reuses original complete private-source **bodies**, while every
visit still executes its normal prepare and cookie issuer. It grants no
whole-page replay, projected fast HIT, shared private bytes or script execution.
Basic is unchanged. The complete-source legacy whole-page candidate guard stays.

## Owning context

A future supported `delivery-source-context` response adds integer
`sourceBodyAdmissionVersion: 1` only beside its actual live, authenticated source
frame and an enabled current private-body cache owner. Its additional
`sourceBodyAdmissionContext` has exactly these seven fields:

```json
{
  "version": 1,
  "role": "source-body-admission-v1",
  "scriptSourceFormat": "complete-private-script-source-v1",
  "javascriptPolicy": "<64 lowercase hex>",
  "publicSourceContext": "<64 lowercase hex>",
  "publicationDigest": "<actual native publication digest>",
  "representation": "<purpose-separated digest>"
}
```

The namespace, scope, epoch, incarnation and policy fields remain in the outer
actual owning reply. PHP echoes the seven-field context; it cannot invent a
parent identity. Missing support preserves normal projection without an
admission proposal. This support is independent of the static registration
decoder header and of `scriptProjectionVersion`.

`LP(s)` is four-byte unsigned big-endian UTF-8 byte length followed by the bytes.
The representation is SHA-256 over this exact concatenation:

1. `LP("ultracache-source-body-admission-v1")`
2. `LP("complete-private-script-source-v1")`
3. `LP(javascriptPolicy)`
4. `LP(publicSourceContext)`
5. `LP(existing actual native representation)`

An independent vector using respectively 64 `a`, 64 `b` and 64 `c` characters for
the last three fields produces
`ed9b8b0b52fb144a10f6d42ab717f91e24baaaa7fa1d70e5c02088c8ebb9c278`.
`publicationDigest` is separately echoed and validated, rather than being another
field in this hash. Different source formats, policies and complete public
contexts cannot share the legacy representation namespace.

## Prepare and finalization

The valid prepare retains `scriptSourceFormat` and `scriptProjection`, adding:

```
sourceBodyAdmission: {version: 1, context: <seven-field owning context>,
  candidate: {version: 1, requestId, challenge, recipe, inputEvidence}}
```

The five candidate fields use the existing canonical recipe/input grammar and
MAC. The recipe is built from genuine eligible claims, including all of their
consumed inputs. It can cover a cacheable subset of actual private rows; its
occurrence total must match exactly those actual descriptors and bodies. An
uncacheable sibling stays request-local and does not veto an independent body's
admission. Empty recipes and invented zero-input evidence are not qualifications.

The application retains body-only role/context, original row SHA/length, final
provider evidence, namespace, input, identity, tag and natural lifetime facts in
the same backend-execution journal. No HTML, cookie values, script/derived bytes
or old frame authority enter this metadata journal.

The same early finalizer and existing signed v1 context bind the actual method,
original URI, execution request/challenge, delivery ID, real recipe digest and
purpose-separated representation. The retained journal role and exact context
select body-only behavior. There is no unsigned role override, new queue or
fabricated legacy parent-bound grant.

The reply is exactly:

```
{schemaVersion: 1, requestId: <delivery ID>, originalUrl,
 sourceBodyAdmission: {version: 1, context: <same seven-field context>,
   reuse: {version: 1, context: <existing twelve-field native context>, recipe,
     admission: {binding, validUntil, fragments}}}}
```

The inner publication and representation must equal the outer body context.
Each admitted row retains the existing strict descriptor, URL, cache, absolute
body lifetime, identity, authority and optional complete-input fields. It also
**requires** `bodySha256` (64 lowercase hex) and `byteLength` (decoded original
body length). A genuine empty body has length zero and SHA-256 of empty bytes.

The body-only admission has **no `cookieWork` field**. It does not skip PHP or an
issuer and cannot claim a no-work closure. The independent legacy whole-page
decoder still requires its genuine `cookieWork: {state: "none", validUntil}`;
it rejects these new body fields. Each decoder rejects the other representation.
Neither parser success nor a source-only context grants native persistence.

## Required native runtime work

Actual producer-end and its own writer reconciliation precede publication.
Existing observe-before-durable-provider-read CAS, zero pending writers, clean
state, exact namespace/key and policy checks remain mandatory. A changed
namespace never rekeys old prepared bytes into a fresh namespace.

Finite native fills must use the existing private-object namespace, original
accepted body pointer/hash/length, actual owner/tag grants and remaining body,
identity and nonce lifetimes. No renderer, ESI reparse, direct object insertion
or expanded private document storage is allowed. The final original source,
projection, parent and issuer checks remain independently authoritative.

The first acceptance target is actual private lookup 200 and zero provider
rerender for a repeated valid body. Whole-delivery `FILL` can remain correct
until projected whole-page metadata/admission/rebinding is implemented.

## Component qualification

An actual SDK rebuild and two portable methods qualified canonical framing,
closed candidate/metadata grammars, binary-safe original-envelope extraction,
body hash/length fields and separate cookie-work semantics. Two existing legacy
metadata methods qualified coverage, lifetimes and unknown/duplicate rejection.
Build failures discovered during development were preserved separately. These
checks do not qualify actual native body storage, provider lifecycle or browser
execution, and do not enable the protocol at runtime.
