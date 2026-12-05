/* SPDX-License-Identifier: GPL-3.0-or-later
 * Same TOP owner, original complete private rows and existing native objects.
 * Individual original BODY admission stays independent from typed artifacts.
 */
#if defined(UC_NATIVE_PUBLIC_PROBE) && defined(UC_NATIVE_PRIVATE_REUSE)
#include "delivery_projection_artifact.h"
#include "delivery_projection_grant.h"
struct source_body_admission {
    struct delivery_source_body_context context;
    char native_representation[65];
    struct delivery_source_body_candidate *proposal;
    struct delivery_projected_reuse_candidate *projected;
    char combined_representation[65], body_binding[65], fast_binding[65];
    struct delivery_reuse_record *record;
    struct delivery_reuse_record *full_record; /* current FULL leaf; never sufficient without native object proof */
    struct delivery_projection_artifact *artifact;
    struct fields *artifact_headers; /* effective selected HTML owner, not prepare JSON */
    char *artifact_content_type;
    struct fields *prepare_headers; /* observed transport; never forwarded as HTML headers */
    char *prepare_content_type;
    unsigned prepare_context_captured, prepare_cookie_work;
    char *full_wire;
    size_t full_wire_length;
    struct delivery_fragment *artifact_source, *commit_source;
    struct delivery_reuse_plan *artifact_pins;
    struct objcore *artifact_object, *commit_object;
    char metadata_key[65], prepare_digest[65];
    double artifact_deadline;
    unsigned artifact_attempted, artifact_stage, retained;
    char artifact_union[65], artifact_key[65];
    struct delivery_reuse_admitted_fragment *cursor;
    const char *resume_uri; /* owned by this continuation's record/metadata URI */
    unsigned attempted, restart;
};
static void source_body_free(VRT_CTX, struct source_body_admission *s) {
    if (!s) return;
    delivery_source_body_candidate_free(s->proposal);
    delivery_projected_reuse_candidate_free(s->projected);
    delivery_projection_artifact_free(s->artifact);
    delivery_reuse_record_free(s->full_record);
    clear_fields(s->artifact_headers); free(s->artifact_content_type);
    clear_fields(s->prepare_headers); free(s->prepare_content_type);
    free(s->full_wire);
    delivery_free_fragments(s->artifact_source); delivery_free_fragments(s->commit_source);
    delivery_reuse_release(ctx,s->artifact_pins);
    if (s->artifact_object) (void)HSH_DerefObjCore(ctx->req->wrk,&s->artifact_object);
    if (s->commit_object) (void)HSH_DerefObjCore(ctx->req->wrk,&s->commit_object);
    delivery_reuse_record_free(s->record); free(s);
}
/* Only the real original-root frontend calls this after its actual binding
 * kernel succeeds. The internal finalizer URI cannot recreate that context.
 * This is request-owned pending data, not persistent/replay permission. */
static void source_body_artifact_capture(VRT_CTX, struct continuation *d) {
    struct source_body_admission *s = d ? d->source_body : NULL;
    const struct delivery_copy_state *copy = d ? d->copy_state : NULL;
    const struct delivery_source_frame *frame = d ? d->source_frame : NULL;
    const struct delivery_copy_program *original = copy && copy->original ? copy->original->program : NULL;
    struct delivery_projection_reference *refs = NULL;
    struct delivery_projection_artifact *artifact = NULL;
    struct fields *headers = NULL;
    const char *content_type = NULL;
    char *type = NULL;
    struct delivery_source_frame observed;
    size_t i;
    if (!s || s->artifact || !s->projected || !s->projected->eligible ||
        !s->prepare_context_captured || s->prepare_cookie_work ||
        !d->script_source_complete || !original || !copy->projection || !frame ||
        !public_policy(frame->semantic_context) || strcmp(copy->projection_digest,s->projected->plan_digest) ||
        original->unit_count != frame->count || original->unit_count > SIZE_MAX/sizeof(*refs) ||
        !delivery_copy_current(ctx,d) || !(refs = calloc(original->unit_count,sizeof(*refs)))) goto done;
    /* Bind the effective HTML owner at this actual root, independently from
     * the JSON transport. A per-response nonce/header change cannot inherit
     * the earlier public semantic digest merely because its body is equal. */
    observed = *frame;
    if (!source_frame_semantic_context(ctx,d,&observed) || strcmp(observed.semantic_context,frame->semantic_context)) goto done;
    for (i = 0; i < original->unit_count; ++i) {
        size_t occurrence = original->units[i].occurrence;
        if (occurrence >= frame->count || original->units[i].private_unit != frame->units[occurrence].private_unit ||
            strcmp(original->units[i].generation,frame->units[occurrence].generation)) goto done;
        refs[i].unit = frame->units[occurrence].unit_ref;
        refs[i].occurrence = frame->units[occurrence].occurrence_ref;
    }
    if (http_CountHdr(ctx->http_resp,H_Content_Type) > 1 ||
        !delivery_document_headers(ctx->http_resp,&headers,0)) goto done;
    http_GetHdr(ctx->http_resp,H_Content_Type,&content_type);
    type = strdup(content_type ? content_type : "");
    if (!type || !delivery_projection_artifact_collect(original,copy->program,refs,original->unit_count,
        copy->projection,frame->semantic_context,&artifact) || !delivery_copy_current(ctx,d)) goto done;
    s->artifact = artifact; artifact = NULL; s->artifact_headers = headers; headers = NULL;
    s->artifact_content_type = type; type = NULL;
    VSLb(ctx->vsl,SLT_Debug,"uc-projection artifact=captured");
done:
    free(refs); free(type); clear_fields(headers); delivery_projection_artifact_free(artifact);
}
/* Actor lock held. No HSH/native lookup from a control worker. */
static int source_body_context_locked(const struct continuation *d, struct delivery_source_body_context *c) {
    const struct delivery_source_frame *f = d ? d->source_frame : NULL;
    const struct reuse_scope *scope = delivery_reuse_current_scope(d);
    const char *representation = d && d->source_body ? d->source_body->native_representation : d ? d->reuse_representation : NULL;
    if (!f || !scope || !scope->fragment_route || scope->fragment_cache_disabled ||
        !source_frame_registry_current_locked(d) || !*d->reuse_publication ||
        !public_policy(representation) || strcmp(f->javascript_policy,d->inventory_manifest->javascript_policy)) return 0;
    memset(c,0,sizeof(*c));
    memcpy(c->javascript_policy,f->javascript_policy,65); memcpy(c->public_context,f->context,65);
    memcpy(c->publication,d->reuse_publication,65);
    return delivery_source_body_representation(f->javascript_policy,f->context,representation,c->representation);
}
/* Only the separately registered owning source operation negotiates v2.
 * Its actual candidate/FULL settlement and native object proofs are separate. */
static int source_body_projected_context_locked(const struct continuation *d, struct delivery_projected_reuse_context *c) {
    struct delivery_source_body_context body;
    const struct delivery_source_frame *f = d ? d->source_frame : NULL;
    const char *base = d && d->source_body ? d->source_body->native_representation : d ? d->reuse_representation : NULL;
    if (!f || !public_policy(f->semantic_context) || !source_body_context_locked(d,&body)) return 0;
    memset(c,0,sizeof(*c));
    memcpy(c->javascript_policy,body.javascript_policy,65); memcpy(c->semantic_context,f->semantic_context,65);
    memcpy(c->publication,body.publication,65); memcpy(c->native_representation,base,65);
    return delivery_projected_reuse_representation(c->javascript_policy,c->semantic_context,base,c->representation);
}
static int source_body_context_json(struct vsb *json, const struct continuation *d) {
    struct delivery_source_body_context c;
    if (!source_body_context_locked(d,&c)) return 1;
    VSB_cat(json,",\"sourceBodyAdmissionVersion\":1");
    reuse_json_field(json,"sourceBodyAdmissionBaseRepresentation",d->reuse_representation);
    VSB_cat(json,",\"sourceBodyAdmissionContext\":{\"version\":1");
    reuse_json_field(json,"role",DELIVERY_SOURCE_BODY_ROLE);
    reuse_json_field(json,"scriptSourceFormat",DELIVERY_SOURCE_BODY_FORMAT);
    reuse_json_field(json,"javascriptPolicy",c.javascript_policy);
    reuse_json_field(json,"publicSourceContext",c.public_context);
    reuse_json_field(json,"publicationDigest",c.publication);
    reuse_json_field(json,"representation",c.representation); VSB_putc(json,'}');
    {
        struct delivery_projected_reuse_context fast;
        if (source_body_projected_context_locked(d,&fast)) {
            VSB_cat(json,",\"projectionReuseVersion\":1,\"projectionReuseContext\":{\"version\":1");
            reuse_json_field(json,"role",DELIVERY_PROJECTED_REUSE_ROLE);
            reuse_json_field(json,"scriptSourceFormat",DELIVERY_SOURCE_BODY_FORMAT);
            reuse_json_field(json,"javascriptPolicy",fast.javascript_policy);
            reuse_json_field(json,"publicSemanticContext",fast.semantic_context);
            reuse_json_field(json,"publicationDigest",fast.publication);
            reuse_json_field(json,"baseRepresentation",fast.native_representation);
            reuse_json_field(json,"representation",fast.representation); VSB_putc(json,'}');
        }
    }
    return 1;
}
static const struct delivery_reuse_candidate *source_body_candidate(const struct continuation *d) {
    const struct source_body_admission *s = d ? d->source_body : NULL;
    return s ? s->projected ? s->projected->candidate : s->proposal ? s->proposal->candidate : NULL : NULL;
}
static const char *source_body_representation(const struct continuation *d) {
    return source_body_candidate(d) ? d->source_body->context.representation : d ? d->reuse_representation : NULL;
}
static const char *source_body_finalize_representation(const struct continuation *d) {
    return d && d->source_body && d->source_body->projected ? d->source_body->combined_representation : source_body_representation(d);
}
static const char *source_body_binding(const struct continuation *d) {
    return d && d->source_body && d->source_body->projected ? d->source_body->body_binding : d ? d->reuse_binding : NULL;
}
static int source_body_selected(const struct continuation *d, const struct delivery_fragment *fragment) {
    const struct delivery_reuse_candidate *p = source_body_candidate(d);
    const struct delivery_reuse_descriptor *row;
    for (row = p ? p->recipe->fragments : NULL; row; row = row->next)
        if (fragment && !strcmp(row->url,fragment->url)) return 1;
    return 0;
}
static uint64_t source_body_occurrences(const struct continuation *d) {
    const struct delivery_reuse_candidate *p = source_body_candidate(d);
    return p ? p->recipe->occurrences : d ? d->occurrences : 0;
}
static int source_body_current_locked(const struct continuation *d) {
    struct delivery_source_body_context c;
    const struct source_body_admission *s = d ? d->source_body : NULL;
    int current = source_body_candidate(d) && d->source_frame && d->script_source_complete &&
        d->source_frame->phase == SOURCE_FRAME_CAPTURED && source_body_context_locked(d,&c) &&
        delivery_source_body_context_equal(&c,&s->context);
    if (current && s->projected) {
        struct delivery_projected_reuse_context fast;
        const char *plan = d->copy_state && d->copy_state->projection ? d->copy_state->projection_digest :
            d->script_projection_pending ? d->script_projection_pending->digest : NULL;
        current = plan && source_body_projected_context_locked(d,&fast) &&
            delivery_source_body_context_equal(&c,&s->projected->body) &&
            delivery_projected_reuse_context_equal(&fast,&s->projected->fast) && !strcmp(plan,s->projected->plan_digest);
    } else if (current) current = delivery_source_body_context_equal(&c,&s->proposal->context);
    return current;
}
static void source_body_capture(VRT_CTX, struct continuation *d, const char *wire, size_t length) {
    struct delivery_source_body_candidate *p = NULL;
    struct delivery_projected_reuse_candidate *projected = NULL;
    const struct delivery_reuse_candidate *candidate;
    const struct delivery_source_body_context *proposed_context;
    struct source_body_admission *s = NULL;
    struct delivery_source_body_context context;
    const struct delivery_reuse_descriptor *row;
    struct reuse_scope *scope;
    unsigned char *frame = NULL;
    size_t frame_length = 0;
    char evidence[65];
    int valid = 0;
    if (d->source_body || !d->script_source_complete || !d->script_projection_pending) goto done;
    if (delivery_source_body_candidate_parse(wire,length,&p)) {
        candidate = p->candidate; proposed_context = &p->context;
    } else if (delivery_projected_reuse_candidate_parse(wire,length,&projected)) {
        candidate = projected->candidate; proposed_context = &projected->body;
        /* A v2 proposal covers every actual original occurrence, including
         * original units omitted from the accepted projection. */
        if (candidate->recipe->occurrences != d->occurrences ||
            strcmp(projected->plan_digest,d->script_projection_pending->digest)) goto done;
    } else goto done;
    if (strcmp(candidate->request_id,d->reuse_origin_request) || strcmp(candidate->challenge,d->reuse_origin_challenge)) goto done;
    for (row = candidate->recipe->fragments; row; row = row->next) {
        const struct delivery_fragment *body = delivery_fragment_named(d,row->url);
        const struct inventory_boundary_descriptor *boundary;
        for (boundary = d->inventory_manifest->boundaries; boundary && strcmp(boundary->url,row->url); boundary = boundary->next) {}
        if (!boundary || strcmp(boundary->descriptor,row->descriptor) || boundary->occurrences != row->occurrences ||
            !body || body->occurrences != row->occurrences || !body->cache_key || !body->cache_tags || !body->cache_ttl) goto done;
    }
    if (delivery_reuse_input_projection(candidate->recipe->inputs,
        (const unsigned char *)delivery_personal_cookie(d),strlen(delivery_personal_cookie(d)),&frame,&frame_length) != DELIVERY_REUSE_INPUT_OK ||
        !(s = calloc(1,sizeof(*s)))) goto done;
    /* Observe the actual owning prepare response. A producer's cookie-work
     * assertion alone cannot authorize skipping a future prepare. Header
     * allocation failure declines only the optional projected artifact. */
    if (http_CountHdr(ctx->http_resp,H_Content_Type) <= 1 &&
        delivery_document_headers(ctx->http_resp,&s->prepare_headers,0)) {
        const char *type = NULL;
        http_GetHdr(ctx->http_resp,H_Content_Type,&type);
        s->prepare_content_type = strdup(type ? type : "");
        s->prepare_context_captured = s->prepare_content_type != NULL;
    }
    pthread_mutex_lock(&lock);
    if (!d->association.owner || d->association.owner->delivery != d) s->prepare_context_captured = 0;
    else {
        const struct fields *field;
        s->prepare_cookie_work = http_CountHdr(ctx->http_resp,H_Set_Cookie) ||
            http_CountHdr(ctx->http_resp,h_set_cookie2);
        /* Backend handoff has already removed issuers from http_resp. Their
         * real request-owned fields remain authoritative until final output. */
        for (field = d->association.owner->fields; field; field = field->next)
            if (delivery_header_name(field->line,"Set-Cookie") || delivery_header_name(field->line,"Set-Cookie2"))
                s->prepare_cookie_work = 1;
    }
    scope = delivery_reuse_current_scope(d);
    if (scope && source_body_context_locked(d,&context) && delivery_source_body_context_equal(&context,proposed_context)) {
        struct delivery_reuse_context page = {d->site,d->host,scope->scope,public_registry_epoch,
            scope->native_policy,scope->wordpress_policy,scope->policy,context.publication,context.representation,candidate->recipe->digest};
        valid = delivery_reuse_identity_mac(scope->reuse_key,&page,frame,frame_length,evidence) &&
            !strcmp(evidence,candidate->input_evidence);
        if (valid && projected) {
            struct delivery_projected_reuse_context fast;
            valid = source_body_projected_context_locked(d,&fast) &&
                delivery_projected_reuse_context_equal(&fast,&projected->fast) &&
                delivery_reuse_input_mac(scope->reuse_key,&page,frame,frame_length,s->body_binding);
            page.representation = fast.representation;
            valid = valid && delivery_reuse_input_mac(scope->reuse_key,&page,frame,frame_length,s->fast_binding) &&
                !strcmp(s->fast_binding,projected->fast_binding) &&
                delivery_projected_reuse_combined(context.representation,fast.representation,
                    projected->plan_digest,s->combined_representation);
        }
        if (valid) {
            s->context = context; memcpy(s->native_representation,d->reuse_representation,65);
            s->proposal = p; p = NULL; s->projected = projected; projected = NULL; d->source_body = s; s = NULL;
            memcpy(d->reuse_recipe,source_body_candidate(d)->recipe->digest,65);
        }
    }
    pthread_mutex_unlock(&lock);
done:
    source_body_free(ctx,s); delivery_source_body_candidate_free(p); delivery_projected_reuse_candidate_free(projected);
    delivery_reuse_frame_free(frame,frame_length);
}
static int source_body_schedule(VRT_CTX, struct vmod_priv *priv, struct continuation *d) {
    struct source_body_admission *s = d ? d->source_body : NULL;
    size_t rows = 0;
    const struct delivery_reuse_descriptor *row;
    int sealed, current;
    if (!s || !source_body_candidate(d) || s->attempted) return 0;
    s->attempted = 1;
    /* A real complete-source native binding precedes any persistence. This
     * seals the original ledger/plan but installs no output filter yet. */
    d->phase = D_DELIVERED; sealed = source_composition_seal(ctx,d);
    if (sealed == 1) source_body_artifact_capture(ctx,d);
    d->phase = D_READY;
    if (sealed != 1) return -1;
    pthread_mutex_lock(&lock); current = source_body_current_locked(d); pthread_mutex_unlock(&lock);
    if (!current) return 0;
    for (row = source_body_candidate(d)->recipe->fragments; row; row = row->next) ++rows;
    /* One extra native object lookup per real eligible row; the existing
     * finalizer reserves its own metadata/parent transitions below. */
    if (ctx->req->max_restarts > UINT_MAX-4 || rows > UINT_MAX-ctx->req->max_restarts-4 ||
        !delivery_request_restarts(ctx,ctx->req->max_restarts+(unsigned)rows+2)) return 0;
    return delivery_reuse_schedule(ctx,priv,d);
}
static int source_body_record_bytes(const struct continuation *d, const struct delivery_reuse_record *record) {
    const struct delivery_reuse_admitted_fragment *row;
    char digest[65];
    if (!record) return 0;
    for (row = record->fragments; row; row = row->next) {
        const struct delivery_fragment *f = delivery_fragment_named(d,row->url);
        if (!f || f->length != row->source_byte_length || (source_body_candidate(d) && !source_body_selected(d,f)) ||
            !delivery_selection_digest((const unsigned char *)f->html,f->length,digest) || strcmp(digest,row->source_body_sha256)) return 0;
    }
    return 1;
}
static int source_body_record_current_locked(const struct continuation *d) {
    const struct source_body_admission *s = d ? d->source_body : NULL;
    return s && s->record && source_body_current_locked(d) &&
        delivery_reuse_record_current(d,s->record,delivery_reuse_current_scope(d),1) && source_body_record_bytes(d,s->record);
}
/* The next finite operation uses the same TOP association. Never emit its body. */
static int source_body_next(VRT_CTX, struct continuation *d) {
    struct source_body_admission *s = d->source_body;
    int current;
    char context[65];
    pthread_mutex_lock(&lock); current = source_body_record_current_locked(d); pthread_mutex_unlock(&lock);
    if (current) current = delivery_inventory_manifest_context(ctx,d,context) && !strcmp(context,s->context.public_context);
    if (s->cursor && current && ctx->req->restarts < UINT_MAX) {
        s->restart = ctx->req->restarts+1; d->phase = D_SOURCE_BODY_OBJECT; return 1;
    }
    if (current && !s->cursor && projected_artifact_schedule(ctx,d)) return 1;
    s->cursor = NULL; d->phase = D_FINALIZE_RETURN;
    d->reuse_final_restart = ctx->req->restarts+1; return 1;
}
static int source_body_finish(VRT_CTX, struct continuation *d) {
    struct source_body_admission *s = d->source_body;
    struct delivery_source_body_context c;
    struct delivery_reuse_record *record = NULL;
    struct delivery_projected_reuse_record *projected = NULL;
    int accepted = 0;
    int parsed = 0;
    double deadline = ctx->req->objcore ? fmin(d->public_deadline,ctx->req->objcore->t_origin+ctx->req->objcore->ttl) : 0;
    s->resume_uri = d->reuse_metadata_uri;
    if (!d->reuse_failed && d->reuse_fetched && d->complete && ctx->req->objcore && http_GetStatus(ctx->http_resp) == 200) {
        if (s->projected) {
            parsed = delivery_projected_reuse_record_parse(d->body,d->length,&projected) &&
                delivery_projected_reuse_record_matches(projected,s->projected,s->body_binding,d->request_id,d->url);
            if (parsed) {
                int full_valid = 0;
                c = projected->body_context; record = projected->body; projected->body = NULL;
                if (projected->projection && delivery_reuse_bound_record(d,projected->projection,deadline,1)) {
                    pthread_mutex_lock(&lock);
                    full_valid = source_body_current_locked(d) &&
                        delivery_reuse_record_current_for(d,projected->projection,delivery_reuse_current_scope(d),1,NULL,
                            s->projected->fast.representation,s->fast_binding) && source_body_record_bytes(d,projected->projection);
                    if (full_valid && s->artifact) {
                        const struct reuse_scope *scope = delivery_reuse_current_scope(d);
                        if (scope && delivery_projection_union_digest(projected->projection,s->artifact_union) &&
                            delivery_projection_artifact_key(scope->reuse_key,projected->projection,s->artifact_union,
                                s->artifact->template_digest,s->artifact->sha256,s->artifact_key)) {
                            delivery_reuse_record_free(s->full_record);
                            s->full_record = projected->projection; projected->projection = NULL;
                            s->full_wire = malloc(d->length);
                            if (s->full_wire) { memcpy(s->full_wire,d->body,d->length); s->full_wire_length = d->length; }
                        }
                    }
                    pthread_mutex_unlock(&lock);
                }
                /* This pending FULL is not a commit. All original objects and
                 * the typed artifact must still qualify in the native store;
                 * optional failure preserves BODY and ordinary output. */
                VSLb(ctx->vsl,SLT_Debug,"uc-source-projected full=%s",s->full_record ? "validated-pending" :
                    !projected->projection ? "absent" : full_valid ? "validated-unused" : "declined-unused");
                if (s->full_record) VSLb(ctx->vsl,SLT_Debug,"uc-projection grant=pending");
            }
        } else parsed = delivery_source_body_record_parse(d->body,d->length,&c,&record);
    }
    if (parsed && record &&
        !strcmp(record->request_id,d->request_id) && !strcmp(record->original_url,d->url) &&
        delivery_source_body_context_equal(&c,&s->context) &&
        delivery_reuse_bound_record(d,record,deadline,1)) {
        s->record = record; record = NULL;
        pthread_mutex_lock(&lock); accepted = source_body_record_current_locked(d); pthread_mutex_unlock(&lock);
        if (accepted) s->cursor = s->record->fragments;
    }
    VSLb(ctx->vsl,SLT_Debug,"uc-source-body admission=%s",accepted ? "accepted" : "declined");
    delivery_projected_reuse_record_free(projected);
    delivery_reuse_record_free(record);
    free(d->body); d->body = NULL; d->length = d->capacity = 0;
    return source_body_next(ctx,d);
}
static int source_body_resume(VRT_CTX, const struct continuation *d) {
    const struct source_body_admission *s = d ? d->source_body : NULL;
    const char *url = ctx->http_req->hd[HTTP_HDR_URL].b;
    return s && s->cursor && d->phase == D_SOURCE_BODY_OBJECT && !d->failed && !ctx->req->esi_level &&
        ctx->req->restarts == s->restart && !strcmp(ctx->http_req->hd[HTTP_HDR_METHOD].b,"GET") &&
        delivery_header_equals(ctx->http_req,H_Host,d->host) &&
        delivery_header_equals(ctx->http_req,h_adapter_site,d->site) &&
        ((s->resume_uri && !strcmp(s->resume_uri,url)) || !strcmp(s->cursor->url,url));
}
static int source_body_return_uri(const struct continuation *d, const char *url) {
    return d && d->source_body && d->source_body->resume_uri && url && !strcmp(d->source_body->resume_uri,url);
}
static int source_body_object(VRT_CTX, const struct continuation *d) {
    return source_body_resume(ctx,d) && !strcmp(ctx->http_req->hd[HTTP_HDR_URL].b,d->source_body->cursor->url);
}
static int source_body_recv(VRT_CTX, struct continuation *d) {
    struct source_body_admission *s = d->source_body;
    const struct delivery_fragment *f;
    if (!source_body_resume(ctx,d) || !(f = delivery_fragment_named(d,s->cursor->url))) return -1;
    delivery_request_url(ctx,f->url);
    http_ForceHeader(ctx->http_req,h_private_key,f->cache_key);
    http_ForceHeader(ctx->http_req,h_key,d->request_id);
    http_Unset(ctx->http_req,H_Cookie); http_Unset(ctx->http_req,H_Authorization);
    http_Unset(ctx->http_req,H_Accept_Encoding);
    return WS_Overflowed(ctx->ws) ? -1 : 3;
}
static int source_body_source_owned(const struct continuation *d, const char *url, const char *key) {
    return d && d->source_body && d->source_body->cursor && d->phase == D_SOURCE_BODY_OBJECT && url && key &&
        !strcmp(d->source_body->cursor->url,url) && !strcmp(d->source_body->cursor->cache_key,key) &&
        source_body_record_current_locked(d);
}
static int source_body_deliver(VRT_CTX, struct continuation *d) {
    struct source_body_admission *s = d->source_body;
    struct delivery_reuse_pin wire = {0};
    struct boc *busy;
    char digest[65];
    int stored = 0;
    if (!source_body_object(ctx,d)) return -1;
    busy = ctx->req->objcore ? HSH_RefBoc(ctx->req->objcore) : NULL;
    if (busy) HSH_DerefBoc(ctx->req->wrk,ctx->req->objcore);
    if (!busy && ctx->req->objcore && http_GetStatus(ctx->http_resp) == 200 &&
        HTTP_GetHdrPack(ctx->req->wrk,ctx->req->objcore,HDR("X-SCP-Private-Object")) &&
        !strcmp(HTTP_GetHdrPack(ctx->req->wrk,ctx->req->objcore,HDR("X-SCP-Private-Object")),"1") && VRT_r_obj_ttl(ctx) > 0 &&
        !HTTP_GetHdrPack(ctx->req->wrk,ctx->req->objcore,H_Set_Cookie) &&
        !HTTP_GetHdrPack(ctx->req->wrk,ctx->req->objcore,h_set_cookie2) &&
        ObjGetLen(ctx->req->wrk,ctx->req->objcore) == s->cursor->source_byte_length &&
        !ObjIterate(ctx->req->wrk,ctx->req->objcore,&wire,delivery_reuse_chunk,1) &&
        delivery_selection_digest((const unsigned char *)(wire.copy ? wire.copy : ""),wire.length,digest) &&
        !strcmp(digest,s->cursor->source_body_sha256)) stored = 1;
    free(wire.copy);
    pthread_mutex_lock(&lock);
    stored = stored && source_body_record_current_locked(d);
    pthread_mutex_unlock(&lock);
    VSLb(ctx->vsl,SLT_Debug,"uc-source-body object=%s",stored ? "stored" : "unavailable");
    s->resume_uri = s->cursor->url; s->cursor = s->cursor->next;
    return source_body_next(ctx,d);
}
#else
static inline void source_body_free(VRT_CTX, struct source_body_admission *s) { (void)ctx; (void)s; }
static inline int source_body_context_json(struct vsb *j, const struct continuation *d) { (void)j; (void)d; return 1; }
static inline void source_body_capture(VRT_CTX, struct continuation *d, const char *w, size_t n) { (void)ctx; (void)d; (void)w; (void)n; }
static inline const struct delivery_reuse_candidate *source_body_candidate(const struct continuation *d) { (void)d; return NULL; }
static inline const char *source_body_representation(const struct continuation *d) { return d ? d->reuse_representation : NULL; }
static inline const char *source_body_finalize_representation(const struct continuation *d) { return source_body_representation(d); }
static inline const char *source_body_binding(const struct continuation *d) { return d ? d->reuse_binding : NULL; }
static inline int source_body_current_locked(const struct continuation *d) { (void)d; return 0; }
static inline int source_body_selected(const struct continuation *d, const struct delivery_fragment *f) { (void)d; (void)f; return 0; }
static inline uint64_t source_body_occurrences(const struct continuation *d) { return d ? d->occurrences : 0; }
static inline int source_body_schedule(VRT_CTX, struct vmod_priv *p, struct continuation *d) { (void)ctx; (void)p; (void)d; return 0; }
static inline int source_body_finish(VRT_CTX, struct continuation *d) { (void)ctx; (void)d; return -1; }
static inline int source_body_recv(VRT_CTX, struct continuation *d) { (void)ctx; (void)d; return -1; }
static inline int source_body_deliver(VRT_CTX, struct continuation *d) { (void)ctx; (void)d; return -1; }
static inline int source_body_object(VRT_CTX, const struct continuation *d) { (void)ctx; (void)d; return 0; }
static inline int source_body_resume(VRT_CTX, const struct continuation *d) { (void)ctx; (void)d; return 0; }
static inline int source_body_return_uri(const struct continuation *d, const char *u) { (void)d; (void)u; return 0; }
static inline int source_body_source_owned(const struct continuation *d, const char *u, const char *k) { (void)d; (void)u; (void)k; return 0; }
#endif
