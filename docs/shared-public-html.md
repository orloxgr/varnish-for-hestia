# Shared public HTML in UltraCache

Revision `2026.11.30.1` gives the UltraCache profile a Shared cookie fallback.
Known and unrecognized cookie values no longer select separate public HTML by
default. Only `wordpress_logged_in_`, `wordpress_sec_` and `wp-postpass_` retain
bundled Private prefixes. Basic keeps its previous reviewed execution decisions.

Central and website Shared, Public variant and Private choices retain their
precedence. Application privacy/no-store, authentication, private routes and
the separate explicit Aggressive HTTP setting keep their existing owners and
semantics. The recognition catalogue describes providers; it does not activate
new variants or bypasses. Scan findings remain proposals to review and apply.

## Cookies and response ownership

Origin fetches keep the original Cookie header. On an otherwise cacheable public
response, unmatched response cookie names use Shared handling in UltraCache.
An explicit Variant or Private response match still prevents shared storage.
Actual application privacy signals are not converted into public approval.

Real Set-Cookie fields are detached before public storage and returned only to
the visitor whose request fetched them. Later public HITs never replay those
values or invent another visitor's cookie. Providers retain their own browser,
consent and application behavior. The addon adds no issuer or automatic
frontend helper. The matching WordPress build keeps its optional cookie helper
off by default and publishes it only for explicit/declared work.

## Connected policy targets and upgrades

New UltraCache targets contain the three executable defaults plus explicit
choices, rather than a materialized list of neutral Shared rules. Existing native
manual choices are retained. Reconciliation uses the changed UltraCache profile
fingerprint to plan the normal signed policy transaction and targeted
invalidation; a default-only UltraCache upgrade does not target unchanged Basic
websites. The paired WordPress migration retires only exactly identified old
generated central rows, retaining edited/custom central and all site choices.

Before preparing a new apply to a configured signed WordPress target, the
authenticated status response must advertise
`cookieDefaultsMode=shared-public-html`. An older plugin is rejected before the
apply proceeds; update that plugin and retry. Unconnected native profiles do
not acquire a mandatory WordPress integration. Basic, clear/disconnect and
legacy journal recovery continue to use their existing protocol.

### Upgrade order for active sites

Before replacing either component, use the currently installed adapter to bypass
Varnish for the affected sites. Upgrade the compatible WordPress plugin and
server adapter as one coordinated step. Run the server installer successfully
so the matching module and generated VCL are actually active, then enable the
sites again and follow the plugin's normal capability Redetect/Clear/Warm checks.
Already bypassed sites stay bypassed unless the operator chooses to enable them.

A new Shared WordPress projection can omit consent identifiers that an older
native policy still requires as Variant inputs. That mismatch can fail projection
validation and surface as HTTP 503 with a generic `envelope-parse` diagnostic,
even after a well-formed resolver response. Hestia 0.24.22 includes the matching
native policy; a successful Git pull alone does not install or activate it.
The Hestia installer performs native/VCL activation; no separate Webuzo-style
Refresh sites operation is required.

Old signed snapshots, digests and rollback bodies are not reinterpreted on read.
The new capability requirement is recorded only on newly planned UltraCache
apply operations. A persisted older operation without that marker retains its
original meaning. No live site is enabled or installed by this source update.

## Qualification

Hestia 0.24.22 matches the eight common source blobs from Webuzo commit
`9a36f81d4b67898d16d6a359e46c2603912be2b7`. Source pairing verified identical
defaults JSON against a supporting WordPress policy implementation. Compatibility
is established by the authenticated mode capability, rather than a package name.
The recorded Basic
execution fingerprint is unchanged across all 2,291 bundled rows; the
UltraCache projection has three executable defaults and 2,288 neutral Shared
rows. Both generated profiles compiled against the matching Varnish 9.1 ABI.

Six native checks passed in three cycles of two, without failures, errors or
skips. They verify public sharing across known/unknown values and cookie absence,
fetching-visitor-only response fields, explicit choices, all three default auth
prefixes, Basic and UltraCache in one program, application privacy and HTTP
Authorization, isolated private-owner native HITs without more producer calls,
and empty-inventory compilation. Six additional bridge/editor checks passed in
cycles of two, covering profile targeting, explicit choices, the fixed historical
signed digest, the new mode capability and truthful Private/reset metadata.

The native HTTP origins and status clients are explicit test mocks. These checks
do not establish full real WordPress Warm/browser or production acceptance.
Qualification left installed native modules unchanged and reloaded no services.
No live installation or site-setting change was performed.
