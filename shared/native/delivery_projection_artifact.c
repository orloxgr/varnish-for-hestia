/* SPDX-License-Identifier: GPL-3.0-or-later
 * Typed frame-neutral collection from already bound COPY ledgers. Included
 * after the existing portable codecs; no native store, wire support or grant.
 */
#include "delivery_projection_artifact.h"
#include <stdio.h>
static int artifact_hex(const char *text) {
    size_t i;
    if (!text) return 0;
    for (i = 0; i < 64; ++i) if (!text[i] || !strchr("0123456789abcdef",text[i])) return 0;
    return !text[64];
}
static int artifact_hash(const void *body, size_t length, const char *expected) {
    char digest[65];
    return (!length || body) && artifact_hex(expected) &&
        delivery_selection_digest(body,length,digest) && !strcmp(digest,expected);
}
/* Temporary validation bytes are cleared immediately. They are never part of
 * the artifact or a retained expanded document. Native currentness remains
 * separately owned by the existing binding kernel. */
static int artifact_program(const struct delivery_copy_program *p, const char *expected) {
    struct reuse_frame stream = {NULL,0,0};
    size_t i;
    int ok = 0;
    if (!p || !p->sealed || !p->unit_count || !p->units || (p->step_count && !p->steps) ||
        p->unit_count > UINT32_MAX || p->step_count > UINT32_MAX) return 0;
    for (i = 0; i < p->unit_count; ++i) {
        const struct delivery_copy_unit *u = &p->units[i];
        if (!u->body || u->private_unit > 1 || !artifact_hex(u->generation) || !artifact_hex(u->authority) ||
            !artifact_hash(u->body,u->length,u->sha256)) goto done;
        for (size_t j = 0; j < i; ++j) if (p->units[j].occurrence == u->occurrence) goto done;
    }
    for (i = 0; i < p->step_count; ++i) {
        const struct delivery_copy_step *s = &p->steps[i];
        const struct delivery_copy_unit *u;
        if (s->unit >= p->unit_count) goto done;
        u = &p->units[s->unit];
        if (s->offset > u->length || s->length > u->length-s->offset ||
            !artifact_hash(u->body+s->offset,s->length,s->sha256) ||
            !reuse_append(&stream,u->body+s->offset,s->length)) goto done;
    }
    ok = stream.length == p->length && artifact_hash(stream.bytes,stream.length,expected);
done:
    delivery_reuse_frame_free(stream.bytes,stream.length); return ok;
}
static int artifact_original_span(const struct delivery_copy_program *p,
    const struct delivery_projection_reference *refs, const struct delivery_script_span *s, size_t *unit) {
    size_t i;
    const struct delivery_copy_unit *u;
    if (!s || !s->unit || !s->occurrence || !s->length) return 0;
    for (i = 0; i < p->unit_count; ++i)
        if (!strcmp(refs[i].unit,s->unit) && !strcmp(refs[i].occurrence,s->occurrence)) break;
    if (i == p->unit_count) return 0;
    u = &p->units[i];
    if (u->private_unit != s->private_unit || strcmp(u->generation,s->generation) ||
        strcmp(u->sha256,s->body_sha256) || s->offset > u->length || s->length > u->length-s->offset ||
        !artifact_hash(u->body+(size_t)s->offset,(size_t)s->length,s->sha256)) return 0;
    *unit = i; return 1;
}
static int artifact_span(struct reuse_frame *f, size_t unit, size_t offset, size_t length, const char *sha256) {
    return length && reuse_u32(f,unit) && reuse_u64(f,offset) && reuse_u64(f,length) && reuse_lp_string(f,sha256);
}
static int artifact_visible(const struct delivery_copy_program *p, size_t unit, size_t offset, size_t length) {
    for (size_t i = 0; i < p->step_count && length; ++i) {
        const struct delivery_copy_step *s = &p->steps[i];
        size_t count;
        if (s->unit != unit || offset < s->offset || offset-s->offset >= s->length) continue;
        count = s->length-(offset-s->offset); if (count > length) count = length;
        offset += count; length -= count;
    }
    return !length;
}
/* One actual contiguous interval in the original composed output. References
 * never resolve through derived units, URLs or an omitted/unproven range. */
static int artifact_origin(const struct delivery_copy_program *p,
    const struct delivery_projection_reference *refs, const struct delivery_script_derived *d,
    struct reuse_frame *frame) {
    struct reuse_frame bytes = {NULL,0,0};
    const struct delivery_script_span *s;
    size_t position = SIZE_MAX, inside = 0, count = 0;
    int ok = 0;
    if (!d->origin || !d->origin_count || d->origin_count > UINT32_MAX ||
        !reuse_lp_string(frame,d->origin_sha256) || !reuse_u32(frame,d->origin_count)) goto done;
    for (s = d->origin; s; s = s->next) {
        size_t unit, offset, remaining;
        if (++count > d->origin_count || !artifact_original_span(p,refs,s,&unit) ||
            !artifact_span(frame,unit,(size_t)s->offset,(size_t)s->length,s->sha256)) goto done;
        offset = (size_t)s->offset; remaining = (size_t)s->length;
        if (position == SIZE_MAX) for (position = 0; position < p->step_count; ++position) {
            const struct delivery_copy_step *step = &p->steps[position];
            if (step->unit == unit && offset >= step->offset && offset-step->offset < step->length) {
                inside = offset-step->offset; break;
            }
        }
        while (remaining) {
            const struct delivery_copy_step *step;
            size_t n;
            while (position < p->step_count && inside == p->steps[position].length) { ++position; inside = 0; }
            if (position >= p->step_count) goto done;
            step = &p->steps[position];
            if (step->unit != unit || offset != step->offset+inside) goto done;
            n = step->length-inside; if (n > remaining) n = remaining;
            inside += n; offset += n; remaining -= n;
        }
        if (!reuse_append(&bytes,p->units[unit].body+(size_t)s->offset,(size_t)s->length)) goto done;
    }
    ok = count == d->origin_count && artifact_hash(bytes.bytes,bytes.length,d->origin_sha256);
done:
    delivery_reuse_frame_free(bytes.bytes,bytes.length); return ok;
}
void delivery_projection_artifact_free(struct delivery_projection_artifact *a) {
    if (!a) return;
    delivery_reuse_frame_free(a->template_bytes,a->template_length);
    delivery_reuse_frame_free(a->body,a->length); free(a);
}
int delivery_projection_artifact_collect(const struct delivery_copy_program *original,
    const struct delivery_copy_program *projected, const struct delivery_projection_reference *refs, size_t count,
    const struct delivery_script_projection *p, const char *semantic, struct delivery_projection_artifact **output) {
    struct reuse_frame frame = {NULL,0,0}, payload = {NULL,0,0};
    struct delivery_projection_artifact *a = NULL;
    const struct delivery_script_derived **derived = NULL, *row;
    const struct delivery_script_span *span;
    size_t *indices = NULL, *order = NULL, used = 0, steps = 0, i, j;
    unsigned char *plan = NULL;
    size_t plan_length = 0;
    int ok = 0;
    if (!output) return 0;
    *output = NULL;
    if (!original || !projected || !refs || !p || count != original->unit_count || !count ||
        !artifact_hex(semantic) || !p->entry_mode || strcmp(p->entry_mode,"initial-document") ||
        !delivery_selection_scope_valid(p->application_scope) || !artifact_hex(p->javascript_policy) ||
        strcmp(original->policy,p->javascript_policy) || strcmp(projected->policy,p->javascript_policy) ||
        strcmp(original->context,p->context) || strcmp(projected->context,p->context) ||
        !artifact_program(original,p->source_sha256) || !artifact_program(projected,p->sha256) ||
        projected->unit_count < count || projected->unit_count-count != p->derived_count ||
        p->derived_count > UINT32_MAX || p->derived_count > SIZE_MAX/sizeof(*derived) ||
        p->derived_count > SIZE_MAX/sizeof(*indices) ||
        !delivery_script_projection_frame(p,&plan,&plan_length) || !artifact_hash(plan,plan_length,p->digest)) goto done;
    for (i = 0; i < count; ++i) {
        const struct delivery_copy_unit *u = &original->units[i], *v = &projected->units[i];
        if (!refs[i].unit || !*refs[i].unit || !refs[i].occurrence || !*refs[i].occurrence ||
            u->occurrence != v->occurrence || u->private_unit != v->private_unit || u->length != v->length ||
            strcmp(u->generation,v->generation) || strcmp(u->authority,v->authority) ||
            strcmp(u->sha256,v->sha256) || (u->length && memcmp(u->body,v->body,u->length))) goto done;
        for (j = 0; j < i; ++j) if (!strcmp(refs[i].unit,refs[j].unit) ||
            !strcmp(refs[i].occurrence,refs[j].occurrence)) goto done;
    }
    if (p->derived_count) {
        derived = calloc(p->derived_count,sizeof(*derived));
        indices = malloc(p->derived_count*sizeof(*indices)); order = malloc(p->derived_count*sizeof(*order));
        if (!derived || !indices || !order) goto done;
    }
    for (row = p->derived, i = 0; row; row = row->next, ++i) {
        const struct delivery_copy_unit *u;
        if (i >= p->derived_count || !row->unit || !row->length || !row->body) goto done;
        u = &projected->units[count+i];
        if (!u->private_unit || u->occurrence != count+i || u->length != row->length ||
            strcmp(u->generation,row->generation) || strcmp(u->sha256,row->body_sha256) ||
            memcmp(u->body,row->body,row->length)) goto done;
        for (j = 0; j < count; ++j) if (!strcmp(row->unit,refs[j].unit) || !strcmp(row->unit,refs[j].occurrence)) goto done;
        for (j = 0; j < i; ++j) if (!strcmp(row->unit,derived[j]->unit)) goto done;
        derived[i] = row; indices[i] = SIZE_MAX;
    }
    if (i != p->derived_count) goto done;
    /* Remap derived indices by actual accepted output first-use. Zero COPY
     * steps stay valid internal ledger facts but are absent from this wire. */
    span = p->segments;
    for (i = 0; i < projected->step_count; ++i) {
        const struct delivery_copy_step *s = &projected->steps[i];
        size_t unit;
        if (!s->length) continue;
        if (!span) goto done;
        if (s->unit >= count) {
            j = s->unit-count; row = derived[j];
            if (strcmp(span->unit,row->unit) || strcmp(span->occurrence,row->unit) || !span->private_unit ||
                strcmp(span->generation,row->generation) || strcmp(span->body_sha256,row->body_sha256) ||
                span->offset || span->length != row->length) goto done;
            if (indices[j] == SIZE_MAX) { indices[j] = count+used; order[used++] = j; }
        } else if (!artifact_original_span(original,refs,span,&unit) || unit != s->unit ||
            !artifact_visible(original,unit,s->offset,s->length)) goto done;
        if (s->offset != span->offset || s->length != span->length || strcmp(s->sha256,span->sha256)) goto done;
        ++steps; span = span->next;
    }
    if (span || steps != p->segment_count || used != p->derived_count ||
        !reuse_lp_string(&frame,"ultracache-initial-script-template-v1") || !reuse_u32(&frame,1) ||
        !reuse_lp_string(&frame,"complete-private-script-source-v1") || !reuse_lp_string(&frame,p->javascript_policy) ||
        !reuse_lp_string(&frame,semantic) || !reuse_lp_string(&frame,p->application_scope) ||
        !reuse_lp_string(&frame,p->source_sha256) || !reuse_lp_string(&frame,p->sha256) || !reuse_u32(&frame,count)) goto done;
    for (i = 0; i < count; ++i) {
        const struct delivery_copy_unit *u = &original->units[i];
        if (!reuse_lp_string(&frame,u->private_unit ? "private" : "public") ||
            !reuse_lp_string(&frame,u->sha256) || !reuse_u64(&frame,u->length)) goto done;
    }
    if (!reuse_u32(&frame,p->derived_count)) goto done;
    for (i = 0; i < used; ++i) {
        row = derived[order[i]];
        if (!reuse_lp_string(&frame,row->body_sha256) || !reuse_u64(&frame,row->length) ||
            !artifact_origin(original,refs,row,&frame)) goto done;
    }
    if (!reuse_u32(&frame,steps)) goto done;
    for (i = 0; i < projected->step_count; ++i) {
        const struct delivery_copy_step *s = &projected->steps[i];
        if (s->length && !artifact_span(&frame,s->unit < count ? s->unit : indices[s->unit-count],s->offset,s->length,s->sha256)) goto done;
    }
    if (!reuse_lp_string(&payload,"ultracache-initial-script-artifact-v1") || !reuse_u64(&payload,frame.length) ||
        !reuse_append(&payload,frame.bytes,frame.length) || !reuse_u32(&payload,used)) goto done;
    for (i = 0; i < used; ++i) {
        row = derived[order[i]];
        if (!reuse_u64(&payload,row->length) || !reuse_append(&payload,row->body,row->length)) goto done;
    }
    a = calloc(1,sizeof(*a));
    if (!a || !delivery_selection_digest(frame.bytes,frame.length,a->template_digest) ||
        !delivery_selection_digest(payload.bytes,payload.length,a->sha256)) goto done;
    a->template_bytes = frame.bytes; a->template_length = frame.length; frame.bytes = NULL;
    a->body = payload.bytes; a->length = payload.length; payload.bytes = NULL;
    *output = a; a = NULL; ok = 1;
done:
    free(derived); free(indices); free(order); delivery_projection_artifact_free(a);
    delivery_reuse_frame_free(plan,plan_length); delivery_reuse_frame_free(frame.bytes,frame.length);
    delivery_reuse_frame_free(payload.bytes,payload.length); return ok;
}

struct artifact_reader { const unsigned char *bytes; size_t length, offset; };
static int artifact_read_bytes(struct artifact_reader *r, size_t n, const unsigned char **bytes) {
    if (r->offset > r->length || n > r->length-r->offset) return 0;
    *bytes = r->bytes+r->offset; r->offset += n; return 1;
}
static int artifact_read_number(struct artifact_reader *r, size_t n, uint64_t *value) {
    const unsigned char *bytes;
    uint64_t result = 0;
    if (!artifact_read_bytes(r,n,&bytes)) return 0;
    for (size_t i = 0; i < n; ++i) result = (result<<8)|bytes[i];
    *value = result; return 1;
}
static int artifact_read_lp(struct artifact_reader *r, const unsigned char **bytes, size_t *length) {
    uint64_t n;
    if (!artifact_read_number(r,4,&n) || n > SIZE_MAX || !artifact_read_bytes(r,(size_t)n,bytes)) return 0;
    *length = (size_t)n; return 1;
}
static int artifact_read_literal(struct artifact_reader *r, const char *expected) {
    const unsigned char *bytes;
    size_t n;
    return expected && artifact_read_lp(r,&bytes,&n) && n == strlen(expected) && !memcmp(bytes,expected,n);
}
static int artifact_read_hex(struct artifact_reader *r, char value[65]) {
    const unsigned char *bytes;
    size_t n;
    if (!artifact_read_lp(r,&bytes,&n) || n != 64) return 0;
    memcpy(value,bytes,64); value[64] = 0; return artifact_hex(value);
}
static char *artifact_string(const char *text) {
    return text ? copy((struct text){text,strlen(text)}) : NULL;
}
/* Bind an original template index to THIS ledger's owned byte facts. */
static struct delivery_script_span *artifact_new_original(const struct delivery_copy_program *original,
    const struct delivery_projection_reference *refs, size_t index) {
    const struct delivery_copy_unit *u;
    struct delivery_script_span *s;
    if (index >= original->unit_count || !(s = calloc(1,sizeof(*s)))) return NULL;
    u = &original->units[index];
    s->unit = artifact_string(refs[index].unit); s->occurrence = artifact_string(refs[index].occurrence);
    if (!s->unit || !s->occurrence) { script_spans_free(s); return NULL; }
    memcpy(s->generation,u->generation,65); memcpy(s->body_sha256,u->sha256,65);
    s->private_unit = u->private_unit; return s;
}
static int artifact_read_span(struct artifact_reader *r, struct delivery_script_span *s) {
    return artifact_read_number(r,8,&s->offset) && artifact_read_number(r,8,&s->length) &&
        s->length && s->offset <= SIZE_MAX && s->length <= SIZE_MAX && s->length <= UINT64_MAX-s->offset &&
        artifact_read_hex(r,s->sha256);
}
static int artifact_rebound_bytes(const struct delivery_copy_program *original,
    const struct delivery_projection_reference *refs, const struct delivery_script_projection *p) {
    const struct delivery_script_derived *row;
    const struct delivery_script_span *s;
    struct reuse_frame stream = {NULL,0,0};
    int ok = 0;
    for (row = p->derived; row; row = row->next) {
        struct reuse_frame origin = {NULL,0,0};
        int valid = artifact_origin(original,refs,row,&origin);
        delivery_reuse_frame_free(origin.bytes,origin.length);
        if (!valid) goto done;
    }
    for (s = p->segments; s; s = s->next) {
        const unsigned char *body;
        size_t unit;
        for (row = p->derived; row && strcmp(row->unit,s->unit); row = row->next) {}
        if (row) {
            if (s->offset || s->length != row->length || !s->private_unit ||
                strcmp(s->occurrence,row->unit) || strcmp(s->generation,row->generation) ||
                strcmp(s->body_sha256,row->body_sha256) || strcmp(s->sha256,row->body_sha256)) goto done;
            body = row->body;
        } else {
            if (!artifact_original_span(original,refs,s,&unit) ||
                !artifact_visible(original,unit,(size_t)s->offset,(size_t)s->length)) goto done;
            body = original->units[unit].body+(size_t)s->offset;
        }
        if (!reuse_append(&stream,body,(size_t)s->length)) goto done;
    }
    ok = artifact_hash(stream.bytes,stream.length,p->sha256);
done:
    delivery_reuse_frame_free(stream.bytes,stream.length); return ok;
}
int delivery_projection_artifact_rebind(const struct delivery_copy_program *original,
    const struct delivery_projection_reference *refs, size_t count, const struct delivery_projection_rebind_context *c,
    const void *body, size_t length, const char *sha256, const char *template_digest,
    struct delivery_script_projection **output) {
    struct artifact_reader payload = {body,length,0}, frame;
    struct delivery_script_projection *p = NULL;
    struct delivery_script_derived **rows = NULL, **tail;
    struct delivery_script_span **spans;
    const unsigned char *template_bytes, *data;
    unsigned char *plan = NULL;
    uint64_t n, index, origins;
    size_t i, j, next_derived = 0, template_length, plan_length = 0;
    char digest[65];
    int ok = 0;
    if (!output) return 0;
    *output = NULL;
    if (!original || !refs || !count || count != original->unit_count || !c ||
        !artifact_hex(c->frame_id) || !artifact_hex(c->context) || !artifact_hex(c->manifest) ||
        !artifact_hex(c->javascript_policy) || !artifact_hex(c->semantic_context) ||
        !delivery_selection_scope_valid(c->application_scope) ||
        strcmp(original->context,c->context) || strcmp(original->policy,c->javascript_policy) ||
        !artifact_hash(body,length,sha256) ||
        !artifact_read_literal(&payload,"ultracache-initial-script-artifact-v1") ||
        !artifact_read_number(&payload,8,&n) || n > SIZE_MAX ||
        !artifact_read_bytes(&payload,(size_t)n,&template_bytes)) goto done;
    template_length = (size_t)n;
    if (!artifact_hash(template_bytes,template_length,template_digest)) goto done;
    frame = (struct artifact_reader){template_bytes,template_length,0};
    if (!artifact_read_literal(&frame,"ultracache-initial-script-template-v1") ||
        !artifact_read_number(&frame,4,&n) || n != 1 ||
        !artifact_read_literal(&frame,"complete-private-script-source-v1") ||
        !artifact_read_literal(&frame,c->javascript_policy) || !artifact_read_literal(&frame,c->semantic_context) ||
        !artifact_read_literal(&frame,c->application_scope) || !(p = calloc(1,sizeof(*p)))) goto done;
    memcpy(p->frame_id,c->frame_id,65); memcpy(p->context,c->context,65);
    memcpy(p->manifest,c->manifest,65); memcpy(p->javascript_policy,c->javascript_policy,65);
    p->entry_mode = artifact_string("initial-document"); p->application_scope = artifact_string(c->application_scope);
    if (!p->entry_mode || !p->application_scope || !artifact_read_hex(&frame,p->source_sha256) ||
        !artifact_read_hex(&frame,p->sha256) || !artifact_program(original,p->source_sha256) ||
        !artifact_read_number(&frame,4,&n) || n != count) goto done;
    for (i = 0; i < count; ++i) {
        const struct delivery_copy_unit *u = &original->units[i];
        if (!refs[i].unit || !*refs[i].unit || !refs[i].occurrence || !*refs[i].occurrence ||
            !artifact_read_literal(&frame,u->private_unit ? "private" : "public") ||
            !artifact_read_hex(&frame,digest) || strcmp(digest,u->sha256) ||
            !artifact_read_number(&frame,8,&n) || n != u->length) goto done;
        for (j = 0; j < i; ++j) if (!strcmp(refs[i].unit,refs[j].unit) ||
            !strcmp(refs[i].occurrence,refs[j].occurrence)) goto done;
    }
    /* Each derived record needs its two hashes, length and at least one full
     * original span. Bound allocation by actual remaining framing bytes. */
    if (!artifact_read_number(&frame,4,&n) || n > (frame.length-frame.offset)/236 ||
        n > SIZE_MAX/sizeof(*rows)) goto done;
    p->derived_count = (size_t)n;
    if (count > UINT32_MAX || p->derived_count > UINT32_MAX-count) goto done;
    if (p->derived_count && !(rows = calloc(p->derived_count,sizeof(*rows)))) goto done;
    tail = &p->derived;
    for (i = 0; i < p->derived_count; ++i) {
        struct delivery_script_derived *row = calloc(1,sizeof(*row));
        char name[96];
        if (!row) goto done;
        *tail = row; tail = &row->next; rows[i] = row;
        snprintf(name,sizeof(name),"retained-%s-%08x",c->frame_id,(unsigned)i);
        row->unit = artifact_string(name);
        if (!row->unit || !artifact_read_hex(&frame,row->body_sha256) ||
            !artifact_read_number(&frame,8,&n) || !n || n > SIZE_MAX ||
            !artifact_read_hex(&frame,row->origin_sha256) || !artifact_read_number(&frame,4,&origins) ||
            !origins || origins > (frame.length-frame.offset)/88) goto done;
        row->length = (size_t)n; row->origin_count = (size_t)origins;
        memcpy(row->generation,row->body_sha256,65);
        for (j = 0; j < count; ++j) if (!strcmp(name,refs[j].unit) || !strcmp(name,refs[j].occurrence)) goto done;
        spans = &row->origin;
        for (j = 0; j < row->origin_count; ++j) {
            struct delivery_script_span *s;
            if (!artifact_read_number(&frame,4,&index) || index >= count ||
                !(s = artifact_new_original(original,refs,(size_t)index))) goto done;
            *spans = s; spans = &s->next;
            if (!artifact_read_span(&frame,s)) goto done;
        }
    }
    if (!artifact_read_number(&frame,4,&n) || n > (frame.length-frame.offset)/88) goto done;
    p->segment_count = (size_t)n; spans = &p->segments;
    for (i = 0; i < p->segment_count; ++i) {
        struct delivery_script_span *s;
        if (!artifact_read_number(&frame,4,&index) || index >= count+p->derived_count) goto done;
        if (index < count) s = artifact_new_original(original,refs,(size_t)index);
        else {
            struct delivery_script_derived *row = rows[(size_t)index-count];
            if (index-count > next_derived) goto done;
            if (index-count == next_derived) ++next_derived;
            s = calloc(1,sizeof(*s));
            if (!s) goto done;
            s->unit = artifact_string(row->unit); s->occurrence = artifact_string(row->unit);
            if (!s->unit || !s->occurrence) { script_spans_free(s); goto done; }
            s->private_unit = 1; memcpy(s->generation,row->generation,65); memcpy(s->body_sha256,row->body_sha256,65);
        }
        if (!s) goto done;
        *spans = s; spans = &s->next;
        if (!artifact_read_span(&frame,s)) goto done;
    }
    if (frame.offset != frame.length || next_derived != p->derived_count ||
        !artifact_read_number(&payload,4,&n) || n != p->derived_count) goto done;
    for (i = 0; i < p->derived_count; ++i) {
        struct delivery_script_derived *row = rows[i];
        if (!artifact_read_number(&payload,8,&n) || n != row->length ||
            !artifact_read_bytes(&payload,row->length,&data) || !artifact_hash(data,row->length,row->body_sha256) ||
            !(row->body = malloc(row->length))) goto done;
        memcpy(row->body,data,row->length);
    }
    if (payload.offset != payload.length || !script_derived_references(p) ||
        !artifact_rebound_bytes(original,refs,p) || !delivery_script_projection_frame(p,&plan,&plan_length) ||
        !delivery_selection_digest(plan,plan_length,p->digest)) goto done;
    *output = p; p = NULL; ok = 1;
done:
    free(rows); delivery_reuse_frame_free(plan,plan_length); delivery_script_projection_free(p); return ok;
}
