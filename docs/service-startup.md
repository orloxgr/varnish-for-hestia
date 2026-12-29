# Native service startup and failure handling

The managed `varnish.service` drop-in separates build preparation from daemon
readiness. Installation must not publish proxy routes merely because
`systemctl start` returned zero or a manager process exists.

## Build preparation

`ExecCondition` runs `tools/prepare-cookie-module.py` before starting Varnish.
It uses the actual installed SDK, including the explicit `vtim.h` declaration
required by the snapshot backend. The header bytes are part of the build receipt,
alongside the native sources and other SDK/dependency inputs.

A normal preparation exception exits with status 1. Systemd skips the start
without scheduling failure restarts. This is intentionally different from a
failed `ExecStartPre`, which can repeatedly run a broken compiler. A skipped
condition is **not readiness**: its start job can return zero while the unit is
inactive. The installer checks actual service and HTTP state separately.
See [systemd's ExecCondition contract](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html#ExecCondition=).

Failed candidate compilation leaves the previous DSO and receipt intact. An
ordinary addon update builds before publishing its new integration, loads the
candidate VCL before using it, and retains the previous active VCL on failure.
Startup-hook and cron updates precede reconciliation's commit. If that upgrade
fails, their previous bytes are restored before the code pointer rolls back, so
an old release cannot be left referencing a newly introduced startup helper.
Their undo bytes travel in the existing code-publication journal; retries keep
the original hook/code pairing rather than overwriting it with partially updated
files. This is not a second service or recovery journal.
This does not make an old DSO compatible with a changed engine ABI: an SDK/build
failure after an engine update requires repair, not forced loading of old code.

## Readiness and retries

`ExecStartPost` runs `tools/check-service-ready.py`. It requires an authenticated
CLI response showing a running child, a successful HTTP request to the configured
loopback listener, and the same manager PID/start identity afterward. The HTTP
request uses a fresh reserved `.invalid` hostname and expects the managed VCL's
existing `421 Unknown cache host` response. It neither requests a tenant page nor
contacts an origin. An open socket or an arbitrary HTTP 200 is insufficient.

A child reported as died/restarting is a failed startup attempt. There is no
fixed compiler-work deadline; the individual CLI/HTTP liveness observations have
five-second socket timeouts. Service application checks this readiness before
changing proxy routes. Failure restores the previous VCL and leaves the durable
active file and routes unchanged.

**Remaining bound:** compiler commands, build-lock acquisition and the whole
startup currently have no work deadline (`TimeoutStartSec=0`). A hung compiler
does not become ready, but it can hold startup indefinitely. The condition gate
contains returned compiler errors, not hung work. A separate preparation/startup
budget and real hung-condition regression are required before claiming that
failure mode is contained; the restart-rate limit is not such a budget.

Actual daemon/readiness failures use `Restart=on-failure`, five seconds between
attempts, and a budget of three starts in 900 seconds. Once that budget is hit,
systemd stops automatic retries. An administrator can repair the cause and use
`systemctl reset-failed varnish` before starting again. See
[systemd's start-rate limits](https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html#StartLimitIntervalSec=).

The Nginx origin backup remains available when the cache is down. Its existence
does not bound expensive origin work: per-site origin admission must cover both
cache MISS/PASS traffic and the direct backup path. These startup changes do not
change tenant cache eligibility, private/cart handling, worker limits or bans.

## Qualification

Portable contract tests (no production service or native SDK needed):

```sh
python3 -m unittest discover -s tests -p test_service_startup.py -v
python3 -m unittest discover -s tests -p test_native_build_isolation.py -v
```

The fake compiler in the latter tests receipt invalidation/isolation only. It is
not proof that shipped C compiles. In a coordinated Linux SDK stage, also run:

```sh
python3 -m unittest discover -s tests -p test_native_handoff_build.py -k isolated_cold_build -v
HVH_TEST_SYSTEMD_STARTUP=1 python3 -m unittest discover -s tests -p test_native_service_startup.py -v
```

The first native case compiles into an empty isolated VMOD directory, compiles a
VCL importing that exact DSO, and verifies the installed DSO/receipt are unchanged.
The opt-in root/systemd case creates one uniquely named disposable unit under
`/run/systemd/system`, with isolated native sources, build output, instance,
ports, secret and configuration. It proves an intentional cold compiler error
skips startup with zero restarts; corrected source reaches actual child and HTTP
readiness; invalid VCL then stops at the three-start limit. It stops/removes only
that owned unit and its temporary files. It does not restart the installed
Varnish or change routes/applications. Run in one coordinated slot; skips are
unqualified results, never acceptance.

After those pass, qualify initial install/upgrade readiness failure and recovery
against an isolated Hestia installation before a production rollout. Portable
ordering tests alone do not prove native Hestia route regeneration or a full
reboot/update transaction.

The 2026-12-29 coordinated SDK stage observed an actual skipped preparation with
one attempt, inactive unit, zero manager PID and zero restarts. It was missing
the Hestia builder's OpenSSL development dependency (`pkg-config libcrypto`),
so it did **not** qualify the intentional C compiler error, complete Hestia build,
positive HTTP startup or three-attempt VCL control. Package installation was
outside that stage's scope. A passing Webuzo build is not a substitute for this
Hestia result. Re-run the frozen Hestia source in a coordinated SDK stage with
the same dependencies its normal installer supplies before release.
