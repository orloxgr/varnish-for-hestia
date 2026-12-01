# Independent UltraCache fragment lifetimes

A compatible UltraCache WordPress application can retain public ESI boundaries
inside a cached guest page. The parent keeps its verified lifetime, while each
public child uses its own endpoint and native HTTP cache. For example, a parent
can remain cached for an hour while a public child refreshes every minute.

The WordPress plugin owns the fragment settings, including inheriting the HTML
lifetime or choosing a custom per-part lifetime. The adapter does not invent an
extra TTL or change fragment scope. Direct Ajax/fragment requests continue to use
their existing individual cache objects; refreshing a child does not purge the
parent. A child configured with zero lifetime remains uncached.

This feature requires matching application support in the UltraCache profile.
Older applications keep the previous complete guest protocol. Basic retains its
existing HTTP caching behavior without ESI or a WordPress dependency.

## Contract and ownership

The application opts in with
`X-UltraCache-Public-Selection-Guest-Public-ESI-Version: 1`. The scoped capability
reply is `X-UltraCache-VCL-Guest-Public-ESI-Version: 1`. Authenticated backend
feature version 1 appends that flag at bit 18 without reordering earlier flags.
The embedded application reader must support it before advertising participation.

The new `guestComposition` outcome retains every existing guest binding and adds
`publicIncludes`, an exact list of retained local signed URLs and positive literal
occurrence counts. It can accompany `sourcePublic` in the inline envelope or use
the existing non-inline guest transport. `resolvedOccurrences` still describes
the logical expanded closure; the retained-body list is checked separately.

The application verifies the internal token signature and the selected public
closure. Native code validates the local endpoint shape, installation scope,
exact URL/body coverage, body digest, source generation, manifest, public tuple,
registry epoch and guest-input evidence. A URL alone never grants public scope.
The existing `guestPublic` outcome still requires fully expanded HTML.

Composable objects have a distinct guest namespace and object kind. Native
storage keeps the verified parent deadline, including any tighter bound from
content already embedded in that object. Aggressive caching cannot extend that
deadline or a child's declared lifetime. The native snapshot enables ESI;
application no-store describes the assembled delivery, whose final browser and
downstream response remains private/no-store. Thus an outer cache cannot freeze
the current child output for the parent's longer lifetime.

Actual issuer cookies stay with the original request and are never stored in the
public parent or replayed on another visitor's HIT. Public boundaries whose
selected closure contains private, nonce or initialization work retain the
existing complete/prepared private path. If a refreshed public child introduces
private work later, it cannot authorize an unprepared callback: the existing safe
visible child-failure component reports the failure. No private error page or
issuer cookie is embedded, and failure is not replaced with an empty success.

## Qualification

Both profiles compile with native Varnish. Ten focused checks, run with at most
two per cycle, cover strict parsing and malformed declarations, independent child
expiry, Shared guest reuse, chronological issuer ownership, final downstream
privacy, the parent deadline under aggressive caching, unexpected nested private
work, non-inline composition, the appended feature bit at unchanged header and
workspace limits, and existing inline/Variant private-input behavior.

Separate isolated acceptance uses real WordPress, generated Hestia VCL and the
matching application implementation. Normal warming succeeds; anonymous and
Shared visitors receive composed HITs. After actual child expiry, the parent
marker and template execution count stay unchanged while the child changes and
the parent's Age continues increasing. Two separate User Switching owners retain
their own return links with valid native sessions and nonces. These checks do not
claim production latency or install anything on a live server.
