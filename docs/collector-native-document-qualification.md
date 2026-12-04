# Collector native-document compatibility

## Scope

Hestia 0.24.33 was checked against UltraCache 3.13.13-dev.1498 using
real WordPress 7.1.5 and WooCommerce 11.3.1 in an isolated owned lab. The existing
native adapter and qualified optional parallel ESI module were reused unchanged.
No production installation, Basic change or additional wire capability was
needed. See the [inline document contract](inline-selection.md).

The portable C regression in
[`test_collector_document_contract.py`](../tests/test_collector_document_contract.py)
also passes its two checks: both inline envelopes preserve complete body bytes,
status and content type, while mixed public outcomes and another request's ID or
URL are rejected. This parser check alone does not establish application or HTTP
correctness.

## Admitted collector publication

Two application scenarios used the same saved front-page content and actual
Twenty Twenty-Five block-template canvas, once with serial ESI and once with
parallel ESI. The content included an auto-discovered dynamic WordPress block, a
declared private shortcode and WooCommerce's native mini-cart block with its
footer and interactivity state. Browser cookies and cart sessions came from real
application responses and add-to-cart operations. The ordinary product capability
check ran before the cold resets; no successful capability state was injected.

JavaScript defer and build-on-visit were saved through normal settings. The
normalized settings were checked before the requests. Setting only the legacy
defer flag in a complete defaults-based patch is insufficient when that same
patch explicitly retains an inactive JavaScript strategy.

Both scenarios passed these checks:

| Check | Observed result |
| --- | --- |
| Natural first response | Complete public block, visitor-specific shortcode, native Woo header/footer/state and original issued cookie |
| Rendering | One natural callback per authored WordPress part; one original backend in the cold visitor request graph, no ESI children |
| Actual collector admission | `STORE`, optimization `preparing` and a persisted preparing snapshot |
| Independent completion | The ordinary collector worker completed the same source publication |
| Public-source isolation | Neither visitor's private shortcode value occurred in public HTML or the retained collector original |
| Subsequent visitors | Original and new browser kept their own private shortcode output and cookies |
| WooCommerce state | Real distinct persisted cart sessions produced quantities one and two in their corresponding native bundles |

The independent collector POST is an additional PHP owner, not a second render
of the visitor's WordPress parts. Capture and publication metadata still have
synchronous work; this check does not show that all collector work moved after
the response.

The application subsequently reported completed cached-source reuse. Whole
browser responses in this deliberately private-content fixture remained native
`PASS`; they are not evidence of complete zero-PHP shared-page HITs. Recorded
request timings are fixture observations, not a website latency target or a
serial-versus-parallel performance comparison.

## Refused publication and lifecycle diagnosis

A separate one-scenario regression retained a real missing-import-map refusal.
That fixture kept an active block theme but forced a PHP template which called
`wp_head()` before rendering the blocks. WordPress 7.1.5's
`WP_Script_Modules::add_hooks()` prints the import map in the head for block
themes, because their normal canvas renders block content first. With this mixed
lifecycle there were no imports at that point, so `print_import_map()` emitted
nothing, although module scripts and interactivity data appeared later.

This was not a genuine classic-theme lifecycle and was not evidence that the
Woo import-map guard should be relaxed. The admitted scenarios above used the
actual block-template canvas and produced the normal import map.

The refused-publication regression did reveal a separate response bug: converted
WordPress includes could escape literally when the final private document was
not composed. The matching application repair preserves the refusal and returns
the complete already-rendered visitor copy. The regression passed with `SKIP`,
the original Woo refusal, private/no-store handling, no public snapshot, complete
output and cookie, and no additional provider rendering. Repairing that response
does not make the refused source cacheable.

All accepted runs retained complete request/lifecycle evidence, closed their
owned PHP/native/log-reader processes, removed their temporary database and
namespaces, and verified the original lab files, SQL and global services were
unchanged. Private response bodies and operational receipts are not repository
or release assets.
