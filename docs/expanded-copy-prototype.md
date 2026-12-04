# Internal expanded COPY prototype

Status: dormant native component. No production caller, application wire,
capability advertisement or persistent expanded-document cache. This is not
completion of Native/Defer/Delay JavaScript projection.

## Internal program and ownership

The portable `delivery_copy_program` component owns immutable copies of units.
Each unit records its actual occurrence index, byte length, opaque generation,
authority reference, decoded SHA-256 and public/private role. The program binds
the complete native inventory context and an explicit application policy
identity. Its only output operation is ordered COPY: unit index, original byte
offset, length and exact span hash. It has no literal HTML operation, ESI parser
or JavaScript interpretation. Bounds, integer growth, unit/body hashes and the
sealed program digest are checked before output. A sink error stops emission.

Hashes alone do not authenticate a source. The native binding owner separately
creates public units from validated native decoded views and private units from
actual accepted prepare fragments in the same TOP. Each binding independently
retains its occurrence, generation, authority and hash. Private bindings require
the actual authenticated manifest boundary and an owned prepared-fragment
pointer, rather than obtaining arbitrary bytes from a URL map. Public COPY
spans must stay inside native output extents: hidden ESI omissions and authored
include markup are not browser output and cannot be copied as executable HTML.

The full inventory and binding checks run again before installation and at
filter initialization. Registry/scope changes, changed source context, altered
units or ranges, changed owner request/cookie/restart and unavailable private
boundary ownership refuse the prototype. Original stored bodies and ESIDATA
are never rewritten, reparsed or replaced by an expanded public object.

The current native binding types are not a frozen application contract.
Defer/Delay normalization also needs response-local application-derived units:
actual authenticated prepare outputs for rewritten tag attributes and inline
registry manifests. Those require private TOP ownership, exact bytes/hash and
derivation/source/context/plan/policy binding. They cannot be arbitrary public
literals, and they cannot obtain missing original-render facts from a later
application registry. That typed binding and its handoff remain open.

## Negotiated output and header ownership

The dormant output prototype accepts an actual GET/200 request and negotiates
identity or gzip. It uses the native token/quality parser over the original
Accept-Encoding fields, retaining their identity separately from Varnish's
normalized working header. Explicit gzip/identity exclusions and wildcard
fallback are respected. Any acceptable gzip has the native server preference;
otherwise acceptable identity is used. If neither supported representation is
acceptable, the internal install result is `-406`. There is no production
caller that converts this result to a public response yet.

Identity adds no encoding fetch. Gzip adds exactly one request-owned native
virtual fetch in the same TOP, using the existing owned virtual director and
the native VFP gzip filter. Its source streams sealed COPY spans from the
already owned units. It does not render the application, fetch the original
public/private children again, parse ESI or admit an expanded shared object.
The stage is PASS and private/no-store, with streaming disabled while its
encoded object is captured and verified. It still runs native request/backend
callbacks and allocates an encoded body; it is not a zero-cost stage.

The managed backend-fetch branch reassigns the exact owned director immediately
before `return(fetch)`, overriding an earlier supported backend selection.
The director is checked again at dispatch. A dedicated native task association,
one-stage counter, source-completion flag, selected-object receipt, gzip flag,
absence of ESIDATA, exact object length and encoded SHA-256 bind the result to
this operation. A stale encoding association fails rather than falling through
to an ordinary backend. Arbitrary unmanaged VCL that returns before this branch
is outside this adapter contract.

An installed program suppresses pESI only for its exact output request. Its VDP
initialization rechecks the final request, response status and source identity
after VCL delivery actions and before the HTTP transport sends headers. Header
reconciliation stages a complete candidate before committing it. Old encoding,
length, validators, range metadata and representation digests are removed; the
new encoding, length and private/no-store policy describe the assembled response.
Negotiated responses also carry the native Accept-Encoding Vary field. The
explicit final length also covers the native equal-old/new-length reuse branch.

Parent/prepare response headers remain the document authority, including CSP.
Actual issuer fields from acquired occurrences are appended individually in
original depth-first occurrence order, independent of COPY reordering. Existing
prepare/private issuer fields remain with their current owner. Other child
headers are not promoted to document headers without a defined application
owner and merge rule. Initialization is single-use, preventing repeated issuer
aggregation. A later incompatible status or owner change refuses before HTTP
transmit.

The VDP copies the validated identity program or verified encoded body through
the normal HTTP delivery sink once,
consumes the original object's input without forwarding it and forwards one
upstream END. It does not stop object iteration early or cancel the selected
cached object. Normal transport cleanup closes the processor; TOP finalization
owns program, unit and decoded-view cleanup.

## Validation scope

Two portable real-C cases cover exact public/private COPY ordering, sink errors,
invalid ranges and span hashes, and altered source bytes, generations and
context. They do not establish native transport or application authorization.
Private native fixture programs derived from actual selected sources are a
separate qualification boundary. Such fixtures are not real WordPress plans or
proof of correct JavaScript scheduling. Application-derived units, readback and
production integration remain separate unfinished work.

Two initial native HTTP identity cases composed an actual selected root, public
child and accepted prepared private units in source order, and repeated an
uncacheable public URL with different actual output/cookie fields per occurrence.
They used the ordinary native jail and existing prepare owner. No second child
fetch or ESI parse supplied the final response. A further pair verified final
header reconciliation after late VCL encoding/validator/cache-policy changes,
and the correct final length when original and composed byte counts were equal.
Parent CSP remained intact. These are native transport checks with synthetic
producers and original-derived fixture programs; no browser, real application
plan, HTTP/2 or retained-private fast-path qualification is implied. Gzip was
qualified separately as described below.

A subsequent pair explicitly refused a COPY span covering actual native ESI
omission bytes before output, and exercised equal old/final Content-Length in
the real native transmit path. An ordinary response for another fixture owner
still composed the original cached ESI tree afterward, with the retained public
child requiring no new origin fetch. This verifies original-object preservation
for that case, not a general application fast-path or compression contract.

A simulated unrecognized engine receipt built the fallback module against the
same installed SDK and passed ordinary Basic HIT and public-only native ESI
cases without COPY state. This found and corrected a missing unconditional time
header and an unused probe stub in the fallback build. It does not qualify a
different Varnish release or ABI; the failed build was retained separately.

## Native encoding qualification

Private source-derived fixtures exercised actual HTTP/1 native output, with
identity using zero encoding stages and gzip using exactly one. Decompressed
gzip bytes matched the owned COPY output, and original child render counts did
not increase. Positive wildcard gzip with forbidden identity succeeded; explicit
gzip exclusion selected identity when allowed. Neither-supported and explicit
gzip exclusion despite a positive wildcard returned the internal `-406` result
without an encoding stage. The initial gzip/identity pair preceded the final
managed-director guard; a later pair verified gzip with an earlier backend
override and confirmed the expected owned virtual director was used.

A separate pair verified final gzip headers after late VCL actions removed
Content-Encoding and changed validators/cache policy, and refused a deliberately
altered encoded body before sending any HTTP payload. These checks use the
ordinary native jail, synthetic producers and private fixture-only install
entries. Installed services were unchanged and owned test resources were
cleaned. The initial filter-setter compile failure and a later fixture-selector
assertion failure were preserved separately from corrected passing runs.

These are component transport and negotiation checks. They do not qualify real
WordPress plan input, browser scheduling, application-derived unit authority,
HTTP/2, pESI acquisition, retained-private reuse or a production caller.
