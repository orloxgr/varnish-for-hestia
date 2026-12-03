# Optional parallel ESI

Parallel ESI can fetch independent ESI children concurrently while preserving
their order in the HTML. It is an optional UltraCache delivery mode, OFF by
default. Basic has no ESI. Serial ESI remains the ordinary supported path.
Use **UltraCache WordPress 3.13.13-dev.1494** from the canonical
[ultracache-dev release](https://github.com/orloxgr/ultracache-dev/releases/tag/v3.13.13-dev.1494),
or a compatible successor. Its delivery contract retains the qualified
3.13.13-dev.1493 baseline. Use the normal WordPress plugin ZIP.

There is no general speedup promise. The ordinary public and WooCommerce pages
tested already return complete warm pages without PHP in serial mode. Enable
parallel delivery only when your site's independent fragment workload benefits.

## Ordinary upgrade

Update UltraCache and this addon using their normal installers. On existing
sites, bypass Varnish while coordinating an incompatible application/policy
transition, then re-enable after both components are applied. The addon installer
builds the native cookie module against the installed SDK and activates its VCL.
It does not replace an adopted engine or install pESI implicitly.

```sh
sudo git -C /usr/local/src/varnish-for-hestia pull --ff-only
sudo python3 /usr/local/src/varnish-for-hestia/tools/install.py
sudo systemctl is-active varnish
```

Refresh Hestia. In UltraCache, Redetect the Varnish capabilities and use its
ordinary Clear/Warm operation. No manual per-domain rebuild is needed.
Leave **Enable parallel ESI** unchecked for ordinary serial delivery.

## Acquire and qualify the optional module

The optional build currently requires the exact Varnish **9.1.0** engine/SDK
revision `ffd36e9db9a1ec2bf6637deda180a87d40a13d0f`. An unsupported engine is
refused without replacement; serial ESI continues to work independently.
Install matching Varnish development headers through the ordinary addon installer.
For the optional source build, install these additional build tools if missing:

```sh
sudo apt-get install --no-remove build-essential autoconf automake libtool pkg-config python3-docutils
```

Use the retained root-owned checkout or extracted release source tree. Its tests
are needed for explicit qualification and are included in the release ZIP.
Run the normal root maintenance entry point:

```sh
sudo python3 /usr/local/src/varnish-for-hestia/tools/manage.py prepare-parallel-esi
```

This command downloads the two pinned source archives from Varnish and UPLEX,
verifies their SHA-256, applies the bundled optional-module patch and builds
against the actual installed ABI. It preserves upstream BSD notices and the
addon's GPL license. No global upstream module installation or Varnish core
build, patch, restart, route change or application request is performed.

It then runs exactly two existing scenarios with synthetic loopback origins and
disposable native instances under Varnish's ordinary jail: concurrent public
siblings in serial/parallel order, and two distinct private owners with repeated
HTTP/1 requests. These are native compatibility checks, not a site's WordPress
acceptance or a benchmark. Only successful current evidence publishes a build
pointer and qualification. Progress and the exact build/module/fingerprint/
qualification identities are printed at completion. `--json` is available for
automation. No private lab ZIP or downloaded witness is required.

The default command qualifies the central UltraCache VCL additions with ordinary
non-aggressive delivery. For a website with its own VCL additions or aggressive
mode, qualify that actual pipeline explicitly:

```sh
sudo python3 /usr/local/src/varnish-for-hestia/tools/manage.py prepare-parallel-esi --site example.com
```

Keep parallel ESI OFF on all websites while preparing a build. Preparation never
checks a site switch for you. If a scenario fails, the command exits nonzero and
does not select its candidate; existing serial delivery remains available.

## Enable, inspect and disable

After preparation succeeds, open **Hestia → Plugins → Varnish → website**,
select **UltraCache**, check **Enable parallel ESI** and Save. Confirm the
displayed status is **Active**, then Redetect capabilities in WordPress UltraCache.
Compare a real site's complete responses and fragment workload before retaining
the setting. Application storage choices and owner/lifetime checks still apply.

The status distinguishes installed, ABI-compatible, qualified and actually active
configuration. A checked box alone does not establish activation. Missing or
outdated evidence, a changed module/SDK/policy, or changed custom VCL/aggressive
semantics produces serial fallback. After an update, turn parallel ESI off and
run preparation again for the current inputs before re-enabling it. Different
domains, tokens and ordinary cookie/TTL choices do not require new evidence.

Uncheck the setting and Save to return a website to serial ESI. To remove the
optional module through the existing root maintenance owner:

```sh
sudo python3 /usr/local/src/varnish-for-hestia/tools/manage.py remove-parallel-esi
```

Removal turns all saved parallel switches off, applies serial policy and removes
only proved owned optional files. A restart is used only when actual optional
references require it; unknown files/references are retained with an error.
It does not uninstall the base addon or change application settings.

## Source and redistribution

The source ZIP includes `shared/parallel_esi.py`, its verified pinned source URLs
and hashes, `shared/native/pesi-patches/serial-error-parity-v1/`, BSD notices,
runtime publishers and the two public qualification fixtures. The attached
SHA-256 file verifies the release ZIP; the build receipt separately identifies
the locally built DSO. Different toolchains can produce different bytes and must
qualify their own build. Private lab artifacts and their witnesses are never
promoted into a target's installation.

## Public command validation

The 0.24.31 maintenance command was exercised through its actual CLI and operation
lock with isolated configuration/state/cache/module-directory bindings. Pinned
HTTPS downloads, the real patched build, both native scenarios, witness
publication and an independent read through the normal compatibility owner
passed. The observed default-jail workers were non-root and closed before the
fixtures were removed. Site switches stayed OFF, and installed VCL/configuration,
module bytes and the running service's PID/invocation were unchanged.

Two additional projection checks verify that central defaults and site-specific
VCL comments/whitespace plus aggressive mode produce the same fingerprint as
the actual apply/status owner. An earlier isolated dependency-staging attempt
stopped at the build before any native scenario, selected no pointer and retained
serial delivery. Its original failure was preserved separately. No production
installation or general performance claim follows from these checks.

Actual SIGINT checks also cover interruption before a second owner enters and
while both prepared responses are held. Fixed owner gates release late handlers;
owned HTTP sockets and the native process are cancelled before executor join.
Both checks preserve the original interruption, finish the real joins and leave
no disposable instance or change to the installed service. There are no hidden
request/process deadlines or thread kills.
