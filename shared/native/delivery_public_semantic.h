/* SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef UC_DELIVERY_PUBLIC_SEMANTIC_H
#define UC_DELIVERY_PUBLIC_SEMANTIC_H
#include <stddef.h>
#include "delivery_public_view.h"
/* Portable framing only. The native caller must supply the actual selected
 * digest/Vary and headers selected by the existing final-header owner.
 * This helper neither selects headers nor supplies currentness or admission. */
int delivery_public_semantic_representation(const void *, size_t, const void *, size_t, char [65]);
int delivery_public_semantic_headers(const char *, const char *const *, size_t, char [65]);
struct delivery_public_semantic_unit {
    const struct delivery_public_view *view; /* existing immutable decoded view */
    const char *application_scope, *representation, *headers, *descriptor;
    uint64_t occurrences;
};
/* Units are aligned with the actual inventory occurrences. Metadata-only
 * canonicalization never replaces the owner's current pin/lease checks. */
int delivery_public_semantic_context(const struct delivery_public_inventory *,
    const char *, const char *, const struct delivery_public_semantic_unit *, size_t, char [65]);
#endif
