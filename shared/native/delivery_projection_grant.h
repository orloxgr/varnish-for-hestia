/* SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef UC_DELIVERY_PROJECTION_GRANT_H
#define UC_DELIVERY_PROJECTION_GRANT_H
#include "delivery_reuse_wire.h"
/* Framing only, not validation of live native identity/tag/cache authority.
 * The genuine FULL record supplies the complete aggregate recipe/input MAC;
 * per-row input extensions are not required or inferred from their absence.
 * All original descriptors, including omitted/empty bodies, remain bound. */
int delivery_projection_union_digest(const struct delivery_reuse_record *, char [65]);
int delivery_projection_artifact_key(const unsigned char [32], const struct delivery_reuse_record *,
    const char *, const char *, const char *, char [65]);
#endif
