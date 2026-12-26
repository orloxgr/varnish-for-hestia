# Original WordPress HTML revalidation

The normal UltraCache stale refresh is a distinct application operation. It
must reach the original WordPress render/store path, without being satisfied by
an existing native guest object or entering a visitor public-selection envelope.
Browser Cache-Control/Pragma directives alone retain their ordinary behavior.

## Routing owner

The shared UltraCache `scp_recv` policy recognizes only a top-level GET with
the existing literal Internal-Request, Warm, Force-Refresh and Revalidate flags,
plus the existing v2 runtime-token wire shape. It routes that operation to PASS
before guest/public selection and cookie/projection mutation. URL, query and
cookies remain under the existing origin path. No raw-v1 source marker is added.

The shape routes work; it does not authenticate a credential or approve a STORE.
WordPress continues to perform its actual runtime-token validation and cache
eligibility checks. The PASS response cannot fill/replace the shared guest
object. Basic and ordinary browser revalidation remain separate. Existing
raw-Warm/session-source routing keeps its earlier precedence and behavior.

## Current actual WordPress qualification

UltraCache source2016acc8ad5954497b21a7436267264d7a4bca7b also corrects the
application-side dispatcher registration: a collected stale HIT could exit
before registering its existing post-response callback. That source fix alone
passes standalone background STORE and two subsequent ordinary HITs. Native
previously sent the refresh but did not run the cache output callback or renew
the canonical file. Both failures are retained; they are not masked by reloads.

The paired isolated WordPress/Woo test normally installs the exact551-file
application ZIP, verifies all files and uses the previously qualified0.24.39
native module unchanged. Only this owned VCL source is changed for the paired
case. Normal Detect verifies public/private/Woo ESI; normal Warm completes.
The configured Fresh TTL is1minute and maximum total age3minutes. Deliberately
aging only the canonical owned HTML to90s exercises real stale policy without
a work deadline; native-only exact hard invalidation preserves that file.

The ordinary stale visit delivers resolved200 HTML and dispatches exactly its
normal nonblocking signed request. The actual origin request authenticates,
renders, executes STORE and renews the same canonical filename. The subsequent
ordinary native visits return MISS then HIT. No forced manual rebuild is used
between the stale response and those visits.

Additional actual controls establish:

- Browser no-cache/Pragma retains the existing shared HIT.
- A correctly shaped but unaccepted credential reaches origin without becoming
  authenticated, returns non-cacheable BYPASS, and performs no STORE.
- A malformed value is not classified as this refresh transport.
- Both unaccepted controls leave the canonical publication inode unchanged, and
  the following ordinary request still reuses the shared guest object.
- Initial normal Warm retains the existing raw-source transport.

Three isolated native tests independently verify application refresh routing
without replacing the shared object, unchanged browser directives and unchanged
Basic behavior. Their origin is a test responder, so those three tests prove
routing/cache behavior rather than WordPress authentication. An initial harness
used the helper's wrong keyword/body type and fails before exercising the new
route; its corrected invocation passes all three without a product change.

All original29 tables/checksums and site files are restored. Protected service,
module and panel manifests are unchanged; system Varnish keeps PID2017 with zero
restarts. Owned test processes/TLS listeners are absent and only the original
system Varnish remains. Evidence archive:2936bytes, SHA256
`2d8fd494f1cf91d0cb53f8efa1e03453c6d5a58a9099f8aa47f273d2a3430cf3`.
The owned staging directory is removed after independent export verification.

This qualifies the paired named flow in source/lab. It is not a new binary
benchmark, full private-cart/nonce matrix, published release or live installation.
No server/panel configuration, native hashing, privacy rule or source lifetime
is changed by this routing correction. Webuzo alignment/deployment remains a
separate integration action; no reference tree or other server is modified here.
