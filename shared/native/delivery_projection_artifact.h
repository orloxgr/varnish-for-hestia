/* SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef UC_DELIVERY_PROJECTION_ARTIFACT_H
#define UC_DELIVERY_PROJECTION_ARTIFACT_H
#include "delivery_copy_program.h"
#include "delivery_script_projection.h"
struct delivery_projection_reference { const char *unit, *occurrence; };
struct delivery_projection_artifact {
    unsigned char *template_bytes;
    size_t template_length;
    unsigned char *body;
    size_t length;
    char template_digest[65], sha256[65];
};
/* Portable typed collection only. References align with all original COPY
 * units in actual semantic preorder, including omitted/empty originals. The
 * native caller must independently own/check the bound projection, current
 * frame/pins, final headers and union grant before any private admission.
 * Output contains derived bytes only; hashes never supply that authority. */
int delivery_projection_artifact_collect(const struct delivery_copy_program *,
    const struct delivery_copy_program *, const struct delivery_projection_reference *, size_t,
    const struct delivery_script_projection *, const char *, struct delivery_projection_artifact **);
void delivery_projection_artifact_free(struct delivery_projection_artifact *);
struct delivery_projection_rebind_context {
    const char *frame_id, *context, *manifest, *javascript_policy, *application_scope, *semantic_context;
};
/* Strict payload reader and fresh-reference metadata reconstruction only.
 * It does not create/change a native frame phase, execution or retained grant.
 * The reference hashes must come from the actual qualified native owner. */
int delivery_projection_artifact_rebind(const struct delivery_copy_program *,
    const struct delivery_projection_reference *, size_t, const struct delivery_projection_rebind_context *,
    const void *, size_t, const char *, const char *, struct delivery_script_projection **);
#endif
