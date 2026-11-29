# Backend header transport qualification

Hestia 0.24.20 adopts the shared implementation in Webuzo commit
`dc0ee12989e432070af9ae6aad5d678a4e64028c`. The six common native, VCL and header
budget documentation files match that commit exactly. The Hestia test fixtures
retain their adapter-specific identity and were reviewed separately.

## Compatibility and scope

An authenticated registration for the exact site, canonical host and application
scope can declare compact backend feature support. The adapter acknowledges
accepted declarations through the existing capabilities response. The fixed v1
encoding replaces only feature flags on owned prepare/recovery fetches; signed
mutation context, credentials, request identity, URI, scope and policies keep
their existing fields and validation. Browser compact fields are removed at
ingress. Native declaration metadata introduces no PHP/SQL helper request.

Older plugins omit the declaration and receive the legacy fields. A new plugin
with an older adapter also retains legacy delivery. The paired plugin declares
support only when its active entry reader can decode compact input; an older
embedded drop-in therefore stays on legacy delivery until regenerated. An
authenticated legacy redeclaration removes compact participation. Installing
this adapter does not require upgrading every existing plugin simultaneously.

The legacy path also benefits from removing completed key scratch and two
redundant ordinary-request Warm hints inside an owned prepare. Actual signed
Warm operation fields remain intact. Ordinary fetches and capability discovery
retain their existing Warm hints. No cache key, cookie decision, TTL, timeout,
Varnish limit or application setting changes. Basic remains ordinary HTTP
caching without ESI or a WordPress dependency.

## Measured checks

The native module built against the installed Varnish 9.1 ABI with
`-Wall -Wextra -Werror`; both generated profiles compiled. Six targeted native
checks passed in three cycles of two tests, without failures, errors or skips:

- Legacy cold signed navigation with a 6144-byte Cookie, Pragma and Referer;
  ordinary authenticated POST with unchanged Cookie, Authorization, URL and body.
- Compact cold signed navigation and compact fragment prepare, using the actual
  portable PHP reader to decode emitted backend headers.
- Authenticated exact-application negotiation, rejected malformed/unauthorized
  declarations and legacy redeclaration; isolated private owners retaining their
  native HITs without additional producer calls.

At `http_max_hdr=64`, five pseudo fields leave 59 real header positions. The
compact cold navigation retained a 6144-byte Cookie, refresh/navigation fields
and four additional application headers. Its four owned backend requests used
48, 49, 50 and 48 real fields, leaving at least nine positions free. Client and
backend workspaces remained 96 KiB. The browser-supplied forged compact field
was removed, and feature fields were not mixed with the compact encoding.

The emitted wire was decoded by real plugin PHP source, while the origin,
provider and receipt lifecycle were explicit test mocks. These results do not
claim a full WordPress Warm/browser acceptance run or a production installation.
The installed native module directory stayed unchanged and no services were
reloaded. Live installation and site-setting changes were not performed.
