# Completed public-parent publication, contract v1

Status: implementation in qualification. No native runtime, application pairing,
release or live installation is established by portable/source checks. This is
not a completed-guest or private reuse capability, and Basic does not use it.

## Worker contract

Discovery advertises `X-UltraCache-VCL-Completed-Publication-Version: 1` only
for an accepted UltraCache public-source/projection/source-retention scope on
the source-qualified native build. No ordinary caller header grants this mode.
All operations use the existing loopback/site-token authenticated
`PURGE /__ultracache-vcl-contract-v2` owner with `X-UltraCache-Contract: 2`,
the existing site token and `X-UltraCache-Public-Selection-Scope`.

The worker supplies actual intended `Host`, `X-Forwarded-Proto` and `Accept`,
plus any other request fields named in the public response's `Vary`. It sends
no visitor Cookie or Authorization. Public Variant inputs are supplied by the
existing projection below. Upload Content-Type/Length/Transfer-Encoding are
control transport fields, absent from the canonical GET.

Common headers, with prefix `X-UltraCache-Completed-Publication-`:

| Suffix | Value |
| --- | --- |
| `Version` | `1` |
| `Id` | 64-hex original collector publication version |
| `URL` | Exact origin-relative path and query, inside the accepted scope |
| `Deadline` | Absolute Unix source expiry in seconds; never a renewed TTL |
| `Projection` | Standard Base64 of the existing resolvedPublic v1 JSON |

Projection has `version:1`, `bucket:"html"`, `locale`, `language` and sorted
`cookieValues:[{name,valueBase64}]`. Only current Variant actions may supply
Cookie values. Request fields have no new plugin size/depth cap; native/admin
HTTP, memory and runtime limits still apply. The actual source lifetime bounds
all metadata and objects. A publisher that cannot establish that deadline must
decline this operation rather than invent a new lease.

### Reserve

`X-UltraCache-Operation: completed-publication-reserve`, with no body. Reserve
precedes confirmation/read of the exact completed WP snapshot. The producer
must then recheck its actual source/purge ownership, settings, publication
identity, processing `done`, body/manifest generation and original freshness.
A reservation alone approves no HTML.

HTTP 200 JSON:

```json
{"schemaVersion":1,"status":"reserved","reservation":"<64hex>","requestId":"<opaque decimal>","deadline":1800000000,"epoch":"<64hex>","nativePolicy":"<64hex>","wordpressPolicy":"<64hex>"}
```

The current same Id/context/deadline returns the same reservation without
extending it. A newer reservation for that representation supersedes earlier
uncommitted owners. An already committed same publication reports `stored`
with its original generation/deadline, not a new cache-retention guarantee.
Its actual stored Vary input bindings must still agree; an earlier store cannot
acknowledge a different language/header representation.

### Commit

`X-UltraCache-Operation: completed-publication-commit`, the same common fields,
`X-UltraCache-Completed-Publication-Reservation: <reservation>` and
`Content-Type: application/json`. Body is the existing projected source-only
envelope, not a new HTML schema:

```text
{schemaVersion:1, requestId:<reserve requestId>, originalUrl:<reserved URL>,
 selectedPublic:{policyDigest, wordpressPolicyDigest, manifest, occurrences,
   publicParent:{generation,bodyBase64,freshRemaining}, headers,
   publicSource:{version:1,role:"parent-v1"}, resolvedPublic:<reserved tuple>,
   cookieDelivery?:true, sourceManifest?:<existing optional descriptor>}}
```

No privateDocument, renderedFragments, cookieUpdates, guest completion, issuer
cookie or private reuse claims are accepted. Public HTML is already complete;
ESI placeholders may remain for their actual later visitor-owned work.

Commit consumes the native HTTP body once, outside the registry lock. It then
rechecks epoch, declaration/policies, public invalidation revision, exact
reservation CAS, scope, URL, projection and expiry. Header digests retain the
reserve observation without storing header values; fields actually named in
public Vary must still match. The existing snapshot backend supplies the bytes
through the real canonical GET/hash/Vary/ESI parse and ordinary object storage.
The control operation intercepts delivery before ESI children or issuer work.
No origin fallback, provider render, Warm, retry or new restart budget occurs.

Only actual positive/cacheable native storage can produce HTTP 200:

```json
{"schemaVersion":1,"status":"stored","reservation":"<64hex>","requestId":"<opaque decimal>","generation":"<body sha256>","deadline":1800000000}
```

Responses may also carry the reserve epoch/policies. The stored deadline is
bounded by the source deadline and the real native TTL. A prior committed
operation is not renewed by another control call. A raw parent is not a COMPLETE
guest object; actual private/session/issuer work retains its existing owner.

### Cancel and failures

`completed-publication-cancel` uses common fields and Reservation, with no body.
A pending operation returns HTTP 200 `status:"cancelled"` with the reservation,
requestId and deadline. It revokes in-flight admission, including a concurrent
store before its final ACK. Cancelling an already acknowledged store returns
409; actual public invalidation continues to use the existing invalidation API.

Malformed input is 400; the existing outer authentication gate returns 403;
expired, changed, superseded or invalidated authority is 409; upload/storage or
native restart-budget failure is 503. Rejections are JSON
`{schemaVersion:1,status:"rejected",reason:<fixed code>}`. All control replies
are private/no-store. Failure never retries the source or changes settings.
TOP teardown frees upload/source bytes and cancels uncommitted active admission.
Expired metadata is pruned using its actual source deadline; registry/scope
replacement also releases it. There is no detached global HTML cache.

## Required native lab qualification

Use the existing synthetic native fixture, without production traffic. Prove:
reserve then commit of one complete parent, actual stored body/vector and a
following ordinary lookup with zero origin source executions; four private
includes are parsed but not executed by the publication control; real later
private/session work retains separate owners. Exercise scoped/public Variant
and actual Vary separation, TTL reduction, expiry during upload/store, real purge
and declaration changes at each boundary, superseded A after B, cancellation
and partial upload/client abort, invalid source/digest/role/private fields,
unavailable storage and exhausted admin restart allowance. Check task/pin/body
cleanup and Basic behavior. A skip because Varnish is unavailable is not a pass.

## Local qualification boundary

Portable production-C checks cover reservation supersession, distinct context
ownership, cancellation, policy/epoch/invalidation changes, absolute expiry and
metadata cleanup. Source checks cover VCL artifact/native identity changes.
The upstream strict VCC parser/code generator accepts the added APIs; its
isolated Windows invocation supplies only Git-version metadata directly because
the upstream metadata subprocess assumes a Unix shell. This is not a native C
compile or VCL runtime qualification.

The current local Windows environment cannot complete the existing whole
envelope C build: its compiler reports warnings-as-errors in existing sources
and has no zlib development header. Native build and HTTP/store fixtures are
explicitly skipped without Varnish/development packages. No VM, production
service, application publication or live traffic was used for these checks.
Pairing with the application's completed-source serializer, real native store,
subsequent ordinary HIT and the remaining race/failure cases above are pending.
