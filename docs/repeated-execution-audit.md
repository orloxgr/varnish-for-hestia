# Repeated execution and terminal failures

The public fragment seed batch already invokes each selected provider. A signed
failed row must therefore remain the result for that fragment in the current
top-level request. Falling back to its ordinary child URL would invoke the same
failed provider again and could conceal the first error.

The native continuation retains validated failure rows alongside successful
rows. An exact matching ESI child receives the existing contained error markup,
original HTTP status and whitelisted machine-readable reason, without another
backend request. Error bodies are private/no-store and are not retained as
public fragment cache objects. A later independent request can try again.

A current scope whose batch route cannot be copied is a terminal allocation or
configuration failure. It does not authorize another public source render. An
actual change of scope or purge still uses the existing bounded reselect path.
Already selected response bytes finish their original request when storage is
retired after selection; later requests observe the current storage state.

Source review also distinguishes adjacent operation-allocation and subset-select
failures, which already return a terminal result. With retention disabled, the
hot owner has not left its idle phase and synth cannot dispatch that batch again.
With retention enabled, the last probe was already consumed; synth rejects the
empty probe before another allocation or selection. These paths do not call the
current-state reselect owner and are not classified as additional retry defects.

## Qualification scope

Separate native HTTP cycles each execute two cases:

- Signed renderer failure without ordinary-child replay, and real purge recovery.
- Current-route allocation failure, and real purge recovery. Allocation failure
  is injected in a separate test-only binary at the single route-copy boundary;
  it does not represent physical memory exhaustion or add a runtime fault switch.
- Post-selection purge and storage-disable interleavings. A native EOF barrier
  proves the ordering; elapsed time does not establish an interruption.
- Ordinary default-jail public-sibling and separate-private-owner compatibility
  with serial and optional parallel ESI.
- Optional parallel ESI failure retention and post-selection purge, with actual
  non-root default-jail workers and explicit native sibling selection.

These native cases use synthetic origins. Separate actual WordPress tests cover
the application producer, collector, WooCommerce and Warm owners; synthetic
origin counters alone are not WordPress bootstrap or provider evidence.

A separate actual WordPress/PHP/SQL and default-jail Varnish cycle exercised the
ordinary manual `warm_page_pipeline()` with a registered public fragment. Its
TTL was zero and its renderer threw during the signed fragment batch. The
failing batch called that renderer once. One ordinary assembled refill GET
contained the validated `renderer-failed` component, and the complete manual
pipeline returned a terminal failure without another ordinary refill GET.
That full manual operation also made its normal raw source GET and two parent
projection GETs; it was not one HTTP request in total.

The second case independently returned a real upstream HTTP 503 before WordPress
bootstrap, then repaired that owned origin state. The normal parent-projection
retry reached WordPress and the manual Warm completed successfully. This was an
explicit upstream boundary, not a provider failure relabeled as transient.

Separate actual application cycles cover healthy native block-theme/WooCommerce
delivery and visitor/cart isolation; a missing drawer-marker refusal retaining
the first reason and complete native body; failed cleanup without another run;
real SQL image-result reuse and physical-output recovery; and an acknowledged
unfinished SQL result owner recovering once after its process actually ended.
Controlled encoder, marker-removal and interruption boundaries are distinct from
unmodified frontend behavior. These checks do not establish whole-site speed or
full WordPress execution under parallel ESI.

The original mixed fixture was also examined passively. Its private renderer
had no public guest contract, producing `ultracache_guest_renderer`; complete
guest publication was therefore unavailable. The final orchestration made one
ordinary refill and retained that limitation instead of repeating an unchanged
request. This does not make the private output publicly cacheable.

For the automatic WordPress block, actual observation proved public scope, ESI
mode, matching authored-source fingerprint and a real emitted fragment boundary
in the raw Warm source. The block subsequently rendered through its actual
signed preparation owner. Private-manifest entries alone do not describe that
public fragment plan. The earlier failed fault injection had checked an internal
query parameter that is sanitized before provider execution; observing the
protected native preparation phase established the intended boundary instead.

The final normal native binary used for the allocation, optional-parallel and
actual WordPress cycles has SHA-256
`f1a7eeec569e19979cfb6c2587930bcb856e306d7ad066afdc3c4c8f4777c8c5`.
The earlier serial post-selection retirement controls used its predecessor
`489ae0c9554f9bf9bac0d86169ec7ab5ae161c5b77e95260b10b89ca1b43d69f`;
the subsequent native change made current-route allocation failure terminal on
synth re-entry. That allocation path has its own final-binary control above.
The optional parallel module has SHA-256
`6cf2dc0865a906f99b59ea959d35a6a2e089648bba156d006454679bbbed3691`.
The allocation-only test binary is distinct:
`461a2400b4e02f405617698f4ceb746b76e2057da68a765a30e1c19bbe9b2f2a`.
These identities describe the tested artifacts, not installation requirements or
a transferable compatibility witness. A deployment qualifies its actual build.

The audit preserves guest-key fallback, authenticated state-conflict recovery,
parent eviction recovery, finite fragment fills and genuine purge recovery.
It does not remove all native restarts or turn unknown transient failures into
terminal failures. Basic remains independent of ESI and WordPress.
