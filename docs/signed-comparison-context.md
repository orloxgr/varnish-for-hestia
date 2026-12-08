# Native comparison context

The guest-composition URL grammar previously accepted only an ESI descriptor
and optional public scope. An application-issued comparison URL carrying
`ultracache_part_measure` therefore failed with `guest-grammar` before native
materialization, even after the PHP owner had accepted the comparison claim.

The parser now accepts that canonical selector only when its opaque value
exactly matches the original request supplied by the native caller. It applies
to standalone guest composition, inline selection version 1 and personal
selection, including inline version 2. JSON field order cannot change the
expected original URL. The full signed URL remains the identity used by retained
HTML coverage, public includes, fragment plans, rendered rows and child caching.
Nothing strips or normalizes the comparison selector.

PHP remains responsible for HMAC verification, active-claim ownership,
cancellation and expiration. The native parser checks the canonical wire form
and exact context equality; a structurally valid synthetic signature does not
prove an active PHP claim. Public/private scope, body hashes, occurrence counts,
plan and row binding, lifetimes and revision fences retain their existing owners.
Basic, the batch-operation URI grammar and legacy expanded guest delivery are
unchanged. No application replay or new retry mechanism is introduced.

## Isolated validation

The complete native module compiled against the matching Varnish 9.1 SDK. Six
portable C-parser tests passed, including existing guest/inline controls. Added
coverage checks ordinary and explicit-public URLs, exact comparison contexts,
the 8192-byte boundary, HTML attribute escaping, JSON key order, standalone
composition and refusal of missing, foreign, malformed or duplicate context,
extra child arguments, private scope, mismatched coverage and body generation.

Exactly two grouped HTTP scenarios used that module in isolated Varnish workers
with the default jail and an explicitly synthetic application issuer:

- Ordinary, explicit-public and comparison requests materialize complete HTML
  with HTTP 200. Inline versions 1 and 2 retain their respective guest and actual
  personal outputs. Direct requests to the full seeded child URLs are native
  HITs, with zero child-origin calls and one owner execution per cold route.
- Nine mutations of context, scope, coverage, plan source URL, rendered-row URL,
  body hash and outer request binding return HTTP 503 without child-origin calls
  or another application execution.

The existing finite seed continuation still uses its native internal restarts;
these checks do not claim zero VCL restarts. No backend retry or original-owner
resolver fallback was needed. Installed shared services were unchanged, and the
owned workers and fixture files were removed after evidence export.

## Real WordPress comparison

A separate fresh owned fixture used official WordPress 7.1.5, the exact
539-file UltraCache 3.13.13-dev.1566 package and the qualified native module.
An authored public shortcode used actual ESI delivery. The fixture used its
configured default-port localhost authority, a normal PHP front controller and
fixed loopback routing; canonical URL, signature and local-URL checks were not
disabled. Real home, robots, static CSS and REST preflights returned HTTP 200
without redirects before any measurement claim was created.

The real quick source scan completed through seven step operations. The same
administrator then obtained an actual baseline claim with `optimize-start` and
completed `optimize-prepare`. Two anonymous iframe visits executed the shipped
frontend observation function in Chrome. Both documents returned HTTP 200 and
reported an application cache HIT (`uc-part-hit`). The actual native proxy
headers were **MISS / fetch-required on the first visit** and
**HIT / cached-response on the second visit**. The observation's `cacheHit`
field alone does not establish a native Varnish HIT. Both observations were
complete, and neither reported JavaScript or fragment errors.
`optimize-save` persisted the baseline as `ready`. Native VSL confirmed
guest-composition delivery without `guest-grammar` rejection or original-owner
resolver fallback. These are functionality results, not a latency benchmark.

A separate PHP check against that fixture's real completed scan accepted a fresh
active comparison claim, then rejected it after the owning cancellation. That
check loaded the shipped optional preview class explicitly in WP-CLI. Raw saved
settings and Critical CSS option hashes matched the pre-comparison values.
All 539 package file hashes remained unchanged. Owned processes and fixture files
were removed after evidence export; installed shared services were unchanged.

This qualifies the specific public-shortcode baseline flow, without extending
the claim to every provider, private-fragment configuration or parallel ESI.
It does not publish a release or install anything on a production server.

Qualification wording corrected on 8 December 2026: the original description
of "two HTTP 200/HIT visits" conflated application and native proxy cache status.
The recorded first MISS and second HIT above are the precise native result.
The published v0.24.36 ZIP, manifest, attached release notes, hashes and tag remain
unchanged; its release body carries the same correction. A later observation in
a different application configuration exposed request-local comparison settings
changing the application's global JavaScript policy. That separate application
registration problem is not qualified as fixed by this native URL-grammar change.
