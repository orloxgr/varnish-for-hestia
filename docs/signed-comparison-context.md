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

These are native HTTP regression results, not successful end-to-end WordPress
comparison or browser qualification. A real PHP-issued active claim must still
complete its baseline through the adapter before that broader result can be
claimed. This change does not publish a release or install anything on a server.
