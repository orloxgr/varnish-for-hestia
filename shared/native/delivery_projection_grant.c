/* SPDX-License-Identifier: GPL-3.0-or-later
 * Portable all-original FULL provenance/key framing. Included after existing
 * reuse codecs; no native authority, clock extension, lookup or admission.
 */
#include "delivery_projection_grant.h"
static int projection_grant_row_compare(const void *left, const void *right) {
    const struct delivery_reuse_admitted_fragment *const *a = left, *const *b = right;
    return strcmp((*a)->descriptor,(*b)->descriptor);
}
static int projection_grant_authority_compare(const void *left, const void *right) {
    const struct delivery_reuse_authority *const *a = left, *const *b = right;
    return strcmp((*a)->tag,(*b)->tag);
}
static int projection_grant_authority(struct reuse_frame *frame, const struct delivery_reuse_admitted_fragment *f) {
    const struct delivery_reuse_authority *a, **rows = NULL;
    size_t count = 0, i, j;
    int ok = 0, owner = f->anonymous;
    for (a = f->authority; a; a = a->next) {
        if (count == UINT32_MAX || !mutation_hex(a->tag,64) || !mutation_hex(a->revision,64) ||
            !mutation_hex(a->generation,64)) return 0;
        ++count;
    }
    if (count != f->identity_tag_count || (count && !f->identity_tags) ||
        count > SIZE_MAX/sizeof(*rows) || (count && !(rows = malloc(count*sizeof(*rows))))) return 0;
    for (a = f->authority, i = 0; a; a = a->next, ++i) rows[i] = a;
    if (count > 1) qsort(rows,count,sizeof(*rows),projection_grant_authority_compare);
    if (!reuse_u32(frame,count)) goto done;
    for (i = 0; i < count; ++i) {
        a = rows[i];
        if (i && !strcmp(rows[i-1]->tag,a->tag)) goto done;
        for (j = 0; j < count; ++j) if (f->identity_tags[j] && !strcmp(f->identity_tags[j],a->tag)) break;
        if (j == count || !reuse_lp_string(frame,a->tag) || !reuse_lp_string(frame,a->revision) ||
            !reuse_lp_string(frame,a->generation)) goto done;
        if (!strcmp(a->tag,f->owner)) owner = 1;
    }
    ok = owner;
done:
    free(rows); return ok;
}
int delivery_projection_union_digest(const struct delivery_reuse_record *record, char output[65]) {
    struct reuse_frame frame = {NULL,0,0};
    const struct delivery_reuse_admitted_fragment *f, **rows = NULL;
    const struct delivery_reuse_descriptor *descriptor;
    size_t count = 0, expected = 0, i;
    uint64_t occurrences = 0;
    char recipe[65], empty[65];
    int ok = 0;
    if (!output) return 0;
    output[0] = 0;
    if (!record || !record->recipe || !record->recipe->inputs || !record->valid_until ||
        record->valid_until > record->cookie_valid_until || !mutation_hex(record->binding,64) ||
        !delivery_reuse_recipe_digest(record->recipe,recipe) || strcmp(recipe,record->recipe->digest) ||
        !delivery_selection_digest((const unsigned char *)"",0,empty)) return 0;
    for (f = record->fragments; f; f = f->next) {
        if (count == UINT32_MAX || !mutation_hex(f->descriptor,64) || !f->url || !delivery_relative(f->url) ||
            !f->cache_key || !*f->cache_key || !f->cache_tags || !*f->cache_tags || !f->cache_ttl ||
            !mutation_hex(f->source_body_sha256,64) || (!f->source_byte_length && strcmp(empty,f->source_body_sha256)) ||
            f->body_valid_until < record->valid_until || f->identity_valid_until < record->valid_until ||
            !f->identity_inputs || !mutation_hex(f->identity_binding,64) || f->anonymous > 1 ||
            (f->anonymous ? *f->owner != 0 : !mutation_hex(f->owner,64))) goto done;
        for (descriptor = record->recipe->fragments; descriptor; descriptor = descriptor->next)
            if (!strcmp(descriptor->descriptor,f->descriptor) && !strcmp(descriptor->url,f->url)) break;
        if (!descriptor || UINT64_MAX-occurrences < descriptor->occurrences) goto done;
        occurrences += descriptor->occurrences; ++count;
    }
    for (descriptor = record->recipe->fragments; descriptor; descriptor = descriptor->next) {
        if (expected == UINT32_MAX) goto done;
        ++expected;
    }
    if (count != expected || occurrences != record->recipe->occurrences || count > SIZE_MAX/sizeof(*rows) ||
        (count && !(rows = malloc(count*sizeof(*rows))))) goto done;
    for (f = record->fragments, i = 0; f; f = f->next, ++i) rows[i] = f;
    if (count > 1) qsort(rows,count,sizeof(*rows),projection_grant_row_compare);
    if (!reuse_lp_string(&frame,"ultracache-projection-union-grant-v1") || !reuse_u32(&frame,count)) goto done;
    for (i = 0; i < count; ++i) {
        f = rows[i];
        if ((i && !strcmp(rows[i-1]->descriptor,f->descriptor)) ||
            !reuse_lp_string(&frame,f->descriptor) || !reuse_lp_string(&frame,f->cache_key) ||
            !reuse_lp_string(&frame,f->cache_tags) || !reuse_lp_string(&frame,f->source_body_sha256) ||
            !reuse_u64(&frame,f->source_byte_length) || !reuse_lp_string(&frame,f->anonymous ? "anonymous" : "personal") ||
            !reuse_lp_string(&frame,f->anonymous ? "" : f->owner) || !reuse_lp_string(&frame,f->identity_binding) ||
            /* The actual FULL recipe declares ALL render inputs. Its aggregate
             * FAST MAC is the complete binding, including every original row;
             * absent optional per-row extensions never imply zero inputs. */
            !reuse_lp_string(&frame,record->binding) || !projection_grant_authority(&frame,f)) goto done;
    }
    ok = delivery_selection_digest(frame.bytes,frame.length,output);
done:
    free(rows); delivery_reuse_frame_free(frame.bytes,frame.length); return ok;
}
int delivery_projection_artifact_key(const unsigned char key[32], const struct delivery_reuse_record *record,
    const char *union_digest, const char *template_digest, const char *artifact_sha256, char output[65]) {
    struct reuse_frame frame = {NULL,0,0};
    const char *fields[15];
    char actual[65];
    size_t i;
    int ok = 0;
    if (!output) return 0;
    output[0] = 0;
    if (!key || !record || !mutation_hex(union_digest,64) || !mutation_hex(template_digest,64) ||
        !mutation_hex(artifact_sha256,64) || !delivery_projection_union_digest(record,actual) ||
        strcmp(actual,union_digest) || !mutation_hex(record->context[0],32) || !mutation_visible(record->context[1]) ||
        !delivery_selection_scope_valid(record->context[2])) return 0;
    for (i = 3; i < 12; ++i) if (!mutation_hex(record->context[i],64)) return 0;
    if (strcmp(record->context[11],record->recipe->digest)) return 0;
    for (i = 0; i < 9; ++i) fields[i] = record->context[i];
    fields[9] = record->context[10]; fields[10] = record->context[11]; fields[11] = record->binding;
    fields[12] = union_digest; fields[13] = template_digest; fields[14] = artifact_sha256;
    if (!reuse_lp_string(&frame,"ultracache-projection-artifact-object-v1")) goto done;
    for (i = 0; i < 15; ++i) if (!reuse_lp_string(&frame,fields[i])) goto done;
    ok = delivery_hmac_sha256(key,32,frame.bytes,frame.length,output);
done:
    delivery_reuse_frame_free(frame.bytes,frame.length); return ok;
}
