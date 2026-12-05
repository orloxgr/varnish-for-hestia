# Ticket-only source discovery fix

Version 0.24.35 fixes a native NULL dereference in
`delivery_reuse_source_discovery`. A complete guest publication can legitimately
carry a public-fragment ticket without a private input recipe. The registry
retains that publication with `recipe == NULL`. Discovery previously checked its
source manifest and native policy, then read `recipe->occurrences` unconditionally.

Discovery now skips entries without recipes. It preserves those entries and their
public tickets, continues looking for recipe evidence and retains the existing
policy, occurrence and lifetime checks. This changes neither Basic caching nor
the application protocol. It adds no retry, restart or cache purge.

## Validation

- Compile the actual production discovery function and publication layout. The
  two cases cover a ticket-only publication and a ticket followed by a mismatching
  and then valid recipe, including both deadline minima. Both reproduce the NULL
  access before the fix and pass after it on Windows and Linux.
- Build the complete native module against the matching Varnish 9.1 SDK. The
  isolated Linux build produced SHA-256
  `990117027bc78496c6c5e2c6ea0700866d96fa32774fdfbc056cfc10376acdf1`.
  This identifies that build, rather than promising identical binaries from every
  compiler or build environment.
- Run exactly two HTTP scenarios against that module in isolated Varnish workers
  using the default jail and an explicitly synthetic application producer. Both
  return HTTP 200 for the first guest, personal request and following guest; the
  public child remains served from its native seed. VSL confirms that ticket-only
  discovery declines with `discovery-unavailable`, while recipe-bearing discovery
  reaches `metadata-object-unavailable` and the existing personal prepare path.
  Neither worker panics. Installed shared services remain unchanged, and the
  isolated workers and fixture files are removed afterward.

These are focused native HTTP regression controls, not fresh WordPress lifecycle,
browser, parallel-ESI or typed-artifact HIT qualification. Earlier qualification
boundaries remain documented in [projected source reuse](projected-source-reuse.md).

## Activation

Pull the release and run the ordinary installer. For an existing optional parallel
ESI installation, use `tools/install.py --parallel-esi` to refresh its qualification
against the changed native module while preserving saved per-site switches. The
ordinary updater builds the source-specific module identity, compiles and selects
the candidate VCL using native `vcl.load` / `vcl.use`. A successful existing-server
upgrade supports activation without a Varnish service restart; verify its actual
result and loaded module rather than assuming an on-disk rebuild is activation.

Use the compatible UltraCache WordPress
[3.13.13-dev.1506](https://github.com/orloxgr/ultracache-dev/releases/tag/v3.13.13-dev.1506)
or a compatible successor for the companion publication fix. Its ordinary plugin
installer owns generated-reader synchronization. No manual pending-journal removal
is part of this fix.
