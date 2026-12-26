# New-store receipt for one-shot application population

The existing completed-publication schema1 stored receipt includes optional
Boolean `storedNow`. Only `completed_publication_deliver` completing this
operation's real native source store sets it true. An already stored Reserve or
idempotent Commit returns false. The flag is local to the operation, not a new
persistent registry, queue, body store, deadline or permission to reuse private
output. Original expiry, exact Vary, generation, declaration, revision and purge
checks remain unchanged.

A compatible application can use the true receipt to dispatch one ordinary
public-context population after finishing its collector publication. Concurrent
or repeated acknowledgements must not each schedule that work. Older producers
can ignore the additive field; a producer requiring it can retain source-only
behavior on older adapters. The native receipt itself asserts source storage,
not that private fragments or a complete guest response are warmed.

Two actual native runtime tests qualify a first true receipt, subsequent false
Commit/Reserve receipts, unchanged zero-origin plain-source delivery and exactly
one true receipt from two concurrent Commit requests. Both tests pass with a
matching-ABI build. No system service or installed module is changed.

The paired WordPress candidate additionally qualifies one nonblocking collector
dispatch and two subsequent independent anonymous native HITs without PHP in an
isolated WooCommerce application. It retains custom-port policy, captured public
inputs, source invalidation, old endpoints and manual Warm ownership. These are
functional lab results, not a live performance guarantee or universal private
provider claim. Subsequent application acceptance uses one actual temporary
PHP-FPM worker, two independent logged-in WordPress users and seven real nonce
submissions: valid guest/owner nonces succeed, cross-owner and fabricated values
fail. Original data/configuration and the system Varnish process are preserved.
An uncorrelated temporary FastCGI bridge connection-refusal is retained separately;
its precise request/stage is unproved and no checked application action failed
or was retried. The existing ordinary Apache/FPM qualification remains successful.

The native source/build inputs are unchanged by the final0.24.40 metadata and
documentation updates. Publication and live installation require their own
artifact and runtime receipts; this qualification does not assert Desktop100 or
minimum first-source overhead.
