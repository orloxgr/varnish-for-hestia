/* SPDX-License-Identifier: GPL-3.0-or-later
 * Portable v2 context/candidate/leaf codec. The owning source-body runtime
 * supplies all native facts. No VCC entry, source acquisition, scheduling,
 * artifact retention or cache-admission grant is created by parsing.
 */
#include "delivery_projected_reuse_wire.h"
static int projected_hash_frame(const char *domain, const char *const *values, size_t count, char result[65]) {
    struct reuse_frame frame = {NULL,0,0};
    size_t i;
    int ok = 0;
    if (!result || !reuse_lp_string(&frame,domain)) goto done;
    for (i = 0; i < count; ++i)
        if (!values[i] || !reuse_lp_string(&frame,values[i])) goto done;
    ok = delivery_selection_digest(frame.bytes,frame.length,result);
done:
    delivery_reuse_frame_free(frame.bytes,frame.length); return ok;
}
int delivery_projected_reuse_representation(const char *policy, const char *semantic, const char *native, char result[65]) {
    const char *values[] = {DELIVERY_SOURCE_BODY_FORMAT,policy,semantic,native};
    if (!mutation_hex(policy,64) || !mutation_hex(semantic,64) || !mutation_hex(native,64)) return 0;
    return projected_hash_frame("ultracache-projected-representation-v1",values,4,result);
}
int delivery_projected_reuse_combined(const char *body, const char *fast, const char *plan, char result[65]) {
    const char *values[] = {body,fast,plan};
    if (!mutation_hex(body,64) || !mutation_hex(fast,64) || !mutation_hex(plan,64)) return 0;
    return projected_hash_frame("ultracache-source-combined-finalizer-v1",values,3,result);
}
int delivery_projected_reuse_context_equal(const struct delivery_projected_reuse_context *a,
    const struct delivery_projected_reuse_context *b) {
    return a && b && !strcmp(a->javascript_policy,b->javascript_policy) &&
        !strcmp(a->semantic_context,b->semantic_context) && !strcmp(a->publication,b->publication) &&
        !strcmp(a->native_representation,b->native_representation) && !strcmp(a->representation,b->representation);
}
static int projected_context_read(struct reader *r, struct delivery_projected_reuse_context *c) {
    unsigned seen = 0;
    char expected[65];
    if (!take(r,'{')) return 0;
    for (;;) {
        struct text key, value;
        unsigned bit;
        char *to = NULL;
        if (!string(r,&key) || !take(r,':')) return 0;
        if (equal(key,"version")) bit = 1;
        else if (equal(key,"role")) bit = 2;
        else if (equal(key,"scriptSourceFormat")) bit = 4;
        else if (equal(key,"javascriptPolicy")) { bit = 8; to = c->javascript_policy; }
        else if (equal(key,"publicSemanticContext")) { bit = 16; to = c->semantic_context; }
        else if (equal(key,"publicationDigest")) { bit = 32; to = c->publication; }
        else if (equal(key,"baseRepresentation")) { bit = 64; to = c->native_representation; }
        else if (equal(key,"representation")) { bit = 128; to = c->representation; }
        else return 0;
        if (seen & bit) return 0;
        seen |= bit;
        if (bit == 1) { uint64_t version; if (!number(r,&version) || version != 1) return 0; }
        else {
            if (!string(r,&value)) return 0;
            if (to) { if (!reuse_hex64(value)) return 0; memcpy(to,value.data,64); }
            else if (!equal(value,bit == 2 ? DELIVERY_PROJECTED_REUSE_ROLE : DELIVERY_SOURCE_BODY_FORMAT)) return 0;
        }
        if (take(r,'}')) break;
        if (!take(r,',')) return 0;
    }
    return seen == 255 && delivery_projected_reuse_representation(c->javascript_policy,
        c->semantic_context,c->native_representation,expected) && !strcmp(c->representation,expected);
}
int delivery_projected_reuse_context_parse(const char *body, size_t length,
    struct delivery_projected_reuse_context *out) {
    struct reader r;
    int ok;
    if (!out) return 0;
    memset(out,0,sizeof(*out));
    if (!reuse_reader(body,length,&r)) return 0;
    ok = projected_context_read(&r,out); whitespace(&r);
    ok = ok && r.offset == length;
    free(r.buffer);
    if (!ok) memset(out,0,sizeof(*out));
    return ok;
}
static int projected_boolean(struct reader *r, unsigned *out) {
    if (literal_true(r)) { *out = 1; return 1; }
    whitespace(r);
    if (r->length-r->offset < 5 || memcmp(r->buffer+r->offset,"false",5)) return 0;
    r->offset += 5; *out = 0; return 1;
}
static int projected_cookie_work(struct reader *r, uint64_t *until, unsigned *present) {
    unsigned seen = 0;
    whitespace(r);
    if (r->length-r->offset >= 4 && !memcmp(r->buffer+r->offset,"null",4)) {
        r->offset += 4; *present = 0; return 1;
    }
    if (!take(r,'{')) return 0;
    for (;;) {
        struct text key, value;
        unsigned bit;
        if (!string(r,&key) || !take(r,':')) return 0;
        if (equal(key,"state")) bit = 1;
        else if (equal(key,"validUntil")) bit = 2;
        else return 0;
        if (seen & bit) return 0;
        seen |= bit;
        if (bit == 1) { if (!string(r,&value) || !equal(value,"none")) return 0; }
        else if (!number(r,until) || !*until) return 0;
        if (take(r,'}')) break;
        if (!take(r,',')) return 0;
    }
    *present = seen == 3; return *present;
}
static int projected_nested_candidate(struct reader *r, struct delivery_projected_reuse_candidate *p) {
    unsigned seen = 0, work = 0;
    if (!take(r,'{')) return 0;
    for (;;) {
        struct text key, value;
        unsigned bit;
        if (!string(r,&key) || !take(r,':')) return 0;
        if (equal(key,"version")) bit = 1;
        else if (equal(key,"context")) bit = 2;
        else if (equal(key,"planDigest")) bit = 4;
        else if (equal(key,"inputBinding")) bit = 8;
        else if (equal(key,"eligible")) bit = 16;
        else if (equal(key,"cookieWork")) bit = 32;
        else return 0;
        if (seen & bit) return 0;
        seen |= bit;
        if (bit == 1) { uint64_t version; if (!number(r,&version) || version != 1) return 0; }
        else if (bit == 2) { if (!projected_context_read(r,&p->fast)) return 0; }
        else if (bit == 16) { if (!projected_boolean(r,&p->eligible)) return 0; }
        else if (bit == 32) { if (!projected_cookie_work(r,&p->cookie_valid_until,&work)) return 0; }
        else {
            if (!string(r,&value) || !reuse_hex64(value)) return 0;
            memcpy(bit == 4 ? p->plan_digest : p->fast_binding,value.data,64);
        }
        if (take(r,'}')) break;
        if (!take(r,',')) return 0;
    }
    return seen == 63 && p->eligible == work;
}
void delivery_projected_reuse_candidate_free(struct delivery_projected_reuse_candidate *p) {
    if (!p) return;
    delivery_reuse_candidate_free(p->candidate); free(p);
}
int delivery_projected_reuse_candidate_parse(const char *body, size_t length,
    struct delivery_projected_reuse_candidate **out) {
    struct reader r;
    struct delivery_projected_reuse_candidate *p;
    char expected[65];
    unsigned seen = 0;
    int ok = 0;
    if (!out) return 0;
    *out = NULL;
    if (!reuse_reader(body,length,&r)) return 0;
    p = calloc(1,sizeof(*p));
    if (!p || !take(&r,'{')) goto done;
    for (;;) {
        struct text key;
        unsigned bit;
        if (!string(&r,&key) || !take(&r,':')) goto done;
        if (equal(key,"version")) bit = 1;
        else if (equal(key,"context")) bit = 2;
        else if (equal(key,"candidate")) bit = 4;
        else if (equal(key,"projectionReuse")) bit = 8;
        else goto done;
        if (seen & bit) goto done;
        seen |= bit;
        if (bit == 1) { uint64_t version; if (!number(&r,&version) || version != 2) goto done; }
        else if (bit == 2) { if (!source_body_context_read(&r,&p->body)) goto done; }
        else if (bit == 8) { if (!projected_nested_candidate(&r,p)) goto done; }
        else {
            size_t start;
            whitespace(&r); start = r.offset;
            if (!reuse_skip_value(&r) || !reuse_candidate_parse(body+start,r.offset-start,NULL,&p->candidate) ||
                !p->candidate->recipe->occurrences) goto done;
        }
        if (take(&r,'}')) break;
        if (!take(&r,',')) goto done;
    }
    whitespace(&r);
    if (seen != 15 || r.offset != length || strcmp(p->body.javascript_policy,p->fast.javascript_policy) ||
        strcmp(p->body.publication,p->fast.publication) ||
        !delivery_source_body_representation(p->body.javascript_policy,p->body.public_context,
            p->fast.native_representation,expected) || strcmp(p->body.representation,expected)) goto done;
    *out = p; p = NULL; ok = 1;
done:
    delivery_projected_reuse_candidate_free(p); free(r.buffer); return ok;
}
int delivery_projected_reuse_candidate_matches(const struct delivery_projected_reuse_candidate *p,
    const struct delivery_source_body_context *body, const struct delivery_projected_reuse_context *fast,
    const char *plan, const char *binding, const char *request, const char *challenge, const char *recipe) {
    return p && p->candidate && delivery_source_body_context_equal(&p->body,body) &&
        delivery_projected_reuse_context_equal(&p->fast,fast) && plan && binding && request && challenge && recipe &&
        !strcmp(p->plan_digest,plan) && !strcmp(p->fast_binding,binding) &&
        !strcmp(p->candidate->request_id,request) && !strcmp(p->candidate->challenge,challenge) &&
        !strcmp(p->candidate->recipe->digest,recipe);
}

struct projected_leaf_view { const char *bytes; size_t length; };
static int projected_record_read(struct reader *r, const char *body,
    struct delivery_projected_reuse_record *p, struct projected_leaf_view *original,
    struct projected_leaf_view *full) {
    unsigned seen = 0;
    if (!take(r,'{')) return 0;
    for (;;) {
        struct text key, value;
        unsigned bit;
        if (!string(r,&key) || !take(r,':')) return 0;
        if (equal(key,"version")) bit = 1;
        else if (equal(key,"context")) bit = 2;
        else if (equal(key,"projectionContext")) bit = 4;
        else if (equal(key,"planDigest")) bit = 8;
        else if (equal(key,"body")) bit = 16;
        else if (equal(key,"projection")) bit = 32;
        else return 0;
        if (seen & bit) return 0;
        seen |= bit;
        if (bit == 1) { uint64_t version; if (!number(r,&version) || version != 2) return 0; }
        else if (bit == 2) { if (!source_body_context_read(r,&p->body_context)) return 0; }
        else if (bit == 4) { if (!projected_context_read(r,&p->fast_context)) return 0; }
        else if (bit == 8) {
            if (!string(r,&value) || !reuse_hex64(value)) return 0;
            memcpy(p->plan_digest,value.data,64);
        } else {
            struct projected_leaf_view *leaf = bit == 16 ? original : full;
            size_t start;
            whitespace(r); start = r->offset;
            if (bit == 32 && r->length-start >= 4 && !memcmp(r->buffer+start,"null",4)) r->offset += 4;
            else {
                if (!reuse_skip_value(r)) return 0;
                leaf->bytes = body+start; leaf->length = r->offset-start;
            }
        }
        if (take(r,'}')) break;
        if (!take(r,',')) return 0;
    }
    return seen == 63 && original->bytes;
}
static int projected_leaf_parse(const struct reuse_frame *base, const struct projected_leaf_view *leaf,
    enum reuse_metadata_purpose purpose, struct delivery_reuse_record **out) {
    struct reuse_frame wire = {NULL,0,0};
    int ok = reuse_append(&wire,base->bytes,base->length) && reuse_append(&wire,",\"reuse\":",9) &&
        reuse_append(&wire,leaf->bytes,leaf->length) && reuse_append(&wire,"}",1) &&
        reuse_record_parse_purpose((const char *)wire.bytes,wire.length,out,purpose);
    delivery_reuse_frame_free(wire.bytes,wire.length); return ok;
}
void delivery_projected_reuse_record_free(struct delivery_projected_reuse_record *p) {
    if (!p) return;
    delivery_reuse_record_free(p->body); delivery_reuse_record_free(p->projection); free(p);
}
int delivery_projected_reuse_record_parse(const char *body, size_t length,
    struct delivery_projected_reuse_record **out) {
    struct reader r;
    struct reuse_frame base = {NULL,0,0};
    struct projected_leaf_view original = {NULL,0}, full = {NULL,0};
    struct delivery_projected_reuse_record *p;
    unsigned seen = 0;
    size_t i;
    char expected[65];
    int ok = 0;
    if (!out) return 0;
    *out = NULL;
    if (!reuse_reader(body,length,&r)) return 0;
    p = calloc(1,sizeof(*p));
    if (!p || !take(&r,'{') || !reuse_append(&base,"{\"schemaVersion\":1",18)) goto done;
    for (;;) {
        struct text key;
        unsigned bit;
        size_t start;
        whitespace(&r); start = r.offset;
        if (!string(&r,&key) || !take(&r,':')) goto done;
        if (equal(key,"schemaVersion")) bit = 1;
        else if (equal(key,"requestId")) bit = 2;
        else if (equal(key,"originalUrl")) bit = 4;
        else if (equal(key,"sourceBodyAdmission")) bit = 8;
        else goto done;
        if (seen & bit) goto done;
        seen |= bit;
        if (bit == 1) { uint64_t version; if (!number(&r,&version) || version != 1) goto done; }
        else if (bit == 8) { if (!projected_record_read(&r,body,p,&original,&full)) goto done; }
        else if (!reuse_skip_value(&r) || !reuse_append(&base,",",1) || !reuse_append(&base,body+start,r.offset-start)) goto done;
        if (take(&r,'}')) break;
        if (!take(&r,',')) goto done;
    }
    whitespace(&r);
    if (seen != 15 || r.offset != length ||
        strcmp(p->body_context.javascript_policy,p->fast_context.javascript_policy) ||
        strcmp(p->body_context.publication,p->fast_context.publication) ||
        !delivery_source_body_representation(p->body_context.javascript_policy,p->body_context.public_context,
            p->fast_context.native_representation,expected) || strcmp(p->body_context.representation,expected) ||
        !projected_leaf_parse(&base,&original,REUSE_METADATA_BODY,&p->body) ||
        strcmp(p->body->context[9],p->body_context.publication) ||
        strcmp(p->body->context[10],p->body_context.representation) || !p->body->recipe->occurrences) goto done;
    if (full.bytes) {
        struct delivery_reuse_admitted_fragment *f, *b;
        if (!projected_leaf_parse(&base,&full,REUSE_METADATA_PROJECTED,&p->projection) ||
            strcmp(p->projection->context[10],p->fast_context.representation) ||
            p->projection->valid_until > p->body->valid_until) goto done;
        for (i = 0; i < 12; ++i)
            if (i != 10 && strcmp(p->body->context[i],p->projection->context[i])) goto done;
        for (f = p->projection->fragments; f; f = f->next) {
            for (b = p->body->fragments; b && strcmp(b->descriptor,f->descriptor); b = b->next) {}
            if (!b || strcmp(b->source_body_sha256,f->source_body_sha256) ||
                b->source_byte_length != f->source_byte_length) goto done;
        }
    }
    *out = p; p = NULL; ok = 1;
done:
    free(r.buffer); delivery_reuse_frame_free(base.bytes,base.length); delivery_projected_reuse_record_free(p); return ok;
}
int delivery_projected_reuse_record_matches(const struct delivery_projected_reuse_record *p,
    const struct delivery_projected_reuse_candidate *candidate, const char *body_binding,
    const char *delivery_request, const char *original_url) {
    if (!p || !candidate || !candidate->candidate || !p->body || !body_binding || !delivery_request || !original_url ||
        !delivery_source_body_context_equal(&p->body_context,&candidate->body) ||
        !delivery_projected_reuse_context_equal(&p->fast_context,&candidate->fast) ||
        strcmp(p->plan_digest,candidate->plan_digest) || strcmp(p->body->binding,body_binding) ||
        strcmp(p->body->request_id,delivery_request) || strcmp(p->body->original_url,original_url) ||
        strcmp(p->body->recipe->digest,candidate->candidate->recipe->digest)) return 0;
    /* A refused proposal cannot acquire full authority through a later reply. */
    return !p->projection || (candidate->eligible && !strcmp(p->projection->binding,candidate->fast_binding) &&
        p->projection->cookie_valid_until <= candidate->cookie_valid_until);
}
