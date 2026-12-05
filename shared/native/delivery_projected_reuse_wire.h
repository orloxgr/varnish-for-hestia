/* SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef UC_DELIVERY_PROJECTED_REUSE_WIRE_H
#define UC_DELIVERY_PROJECTED_REUSE_WIRE_H
#include "delivery_source_body_wire.h"
#define DELIVERY_PROJECTED_REUSE_ROLE "initial-script-reuse-v1"
struct delivery_projected_reuse_context {
    char javascript_policy[65], semantic_context[65], publication[65];
    char native_representation[65], representation[65];
};
struct delivery_projected_reuse_candidate {
    struct delivery_source_body_context body;
    struct delivery_projected_reuse_context fast;
    struct delivery_reuse_candidate *candidate;
    char plan_digest[65], fast_binding[65];
    uint64_t cookie_valid_until;
    unsigned eligible;
};
struct delivery_projected_reuse_record {
    struct delivery_source_body_context body_context;
    struct delivery_projected_reuse_context fast_context;
    char plan_digest[65];
    struct delivery_reuse_record *body, *projection;
};
/* Portable framing/metadata matching only. No native ownership or grant. */
int delivery_projected_reuse_representation(const char *, const char *, const char *, char [65]);
int delivery_projected_reuse_combined(const char *, const char *, const char *, char [65]);
int delivery_projected_reuse_context_parse(const char *, size_t, struct delivery_projected_reuse_context *);
int delivery_projected_reuse_context_equal(const struct delivery_projected_reuse_context *, const struct delivery_projected_reuse_context *);
int delivery_projected_reuse_candidate_parse(const char *, size_t, struct delivery_projected_reuse_candidate **);
void delivery_projected_reuse_candidate_free(struct delivery_projected_reuse_candidate *);
int delivery_projected_reuse_candidate_matches(const struct delivery_projected_reuse_candidate *,
    const struct delivery_source_body_context *, const struct delivery_projected_reuse_context *,
    const char *, const char *, const char *, const char *, const char *);
int delivery_projected_reuse_record_parse(const char *, size_t, struct delivery_projected_reuse_record **);
void delivery_projected_reuse_record_free(struct delivery_projected_reuse_record *);
int delivery_projected_reuse_record_matches(const struct delivery_projected_reuse_record *,
    const struct delivery_projected_reuse_candidate *, const char *, const char *, const char *);
#endif
