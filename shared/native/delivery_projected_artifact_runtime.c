/* SPDX-License-Identifier: GPL-3.0-or-later
 * Typed initial-script objects in the existing private HSH namespace.
 * Every operation belongs to the original TOP. No expanded page is stored.
 */
#if defined(UC_NATIVE_PUBLIC_PROBE) && defined(UC_NATIVE_PRIVATE_REUSE)
static const hdr_t projection_object_marker = HDR("X-SCP-Projection-Object");
static int projection_number(struct vsb *b, uint64_t value, unsigned width) {
    unsigned char bytes[8]; unsigned i;
    for (i = 0; i < width; ++i) bytes[width-i-1] = (unsigned char)(value>>(8*i));
    return VSB_bcat(b,bytes,width) == 0;
}
static int projection_lp(struct vsb *b, const void *value, size_t length) {
    return length <= UINT32_MAX && projection_number(b,length,4) && VSB_bcat(b,value,length) == 0;
}
static int projection_string(struct vsb *b, const char *value) {
    return value && projection_lp(b,value,strlen(value));
}
struct projection_reader { const unsigned char *body; size_t length, offset; };
static int projection_read_number(struct projection_reader *r, unsigned width, uint64_t *value) {
    unsigned i;
    if (r->offset > r->length || width > r->length-r->offset) return 0;
    *value = 0;
    for (i = 0; i < width; ++i) *value = (*value<<8)|r->body[r->offset++];
    return 1;
}
static int projection_read_lp(struct projection_reader *r, const unsigned char **bytes, size_t *length) {
    uint64_t n;
    if (!projection_read_number(r,4,&n) || n > r->length-r->offset) return 0;
    *bytes = r->body+r->offset; *length = (size_t)n; r->offset += (size_t)n; return 1;
}
static int projection_read_hex(struct projection_reader *r, char value[65]) {
    const unsigned char *bytes; size_t length;
    if (!projection_read_lp(r,&bytes,&length) || length != 64 || memchr(bytes,0,length)) return 0;
    memcpy(value,bytes,64); value[64] = 0; return public_policy(value);
}
/* Fixed scope + FAST input key, not a publication- or plan-local finalizer key.
 * The declaration registry selects a recipe, never a visitor's artifact. */
static int projection_metadata_key(const struct reuse_scope *scope, const struct continuation *d,
    const char *representation, const char *recipe, const char *binding, char output[65]) {
    struct vsb *b = VSB_new_auto();
    const char *fields[] = {d->site,d->host,scope->scope,public_registry_epoch,scope->incarnation,scope->revision,
        scope->native_policy,scope->wordpress_policy,scope->policy,representation,recipe,binding};
    size_t i; int ok = b && projection_string(b,"ultracache-projection-metadata-object-v1");
    for (i = 0; ok && i < sizeof(fields)/sizeof(*fields); ++i) ok = projection_string(b,fields[i]);
    ok = ok && VSB_finish(b) == 0 && delivery_hmac_sha256(scope->reuse_key,32,
        (const unsigned char *)VSB_data(b),(size_t)VSB_len(b),output);
    if (b) VSB_destroy(&b);
    return ok;
}
static struct delivery_fragment *projection_source(const char *kind, const char *key,
    const void *body, size_t length, double deadline) {
    struct delivery_fragment *f = calloc(1,sizeof(*f));
    size_t size = strlen(kind)+strlen(key)+sizeof("/__ultracache-native/projection-v1//");
    if (!f) return NULL;
    f->url = malloc(size); f->cache_key = strdup(key); f->cache_tags = strdup("uc-native-projection");
    f->html = malloc(length ? length : 1); f->cache_deadline = deadline; f->cache_ttl = 1;
    if (!f->url || !f->cache_key || !f->cache_tags || !f->html) { delivery_free_fragments(f); return NULL; }
    snprintf(f->url,size,"/__ultracache-native/projection-v1/%s/%s",kind,key);
    if (length) memcpy(f->html,body,length);
    f->length = length; return f;
}
static int projection_header_digest(struct source_body_admission *s) {
    const struct fields *f; const char **lines = NULL;
    size_t count = 0, i = 0; int ok;
    if (!s->prepare_context_captured || s->prepare_cookie_work || !s->prepare_content_type) return 0;
    for (f = s->prepare_headers; f; f = f->next) {
        if (count == SIZE_MAX/sizeof(*lines)) return 0;
        ++count;
    }
    if (count && !(lines = malloc(count*sizeof(*lines)))) return 0;
    for (f = s->prepare_headers; f; f = f->next) lines[i++] = f->line;
    ok = delivery_public_semantic_headers(s->prepare_content_type,lines,count,s->prepare_digest);
    free(lines); return ok;
}
static int projection_full_current_locked(const struct continuation *d, int original) {
    const struct source_body_admission *s = d ? d->source_body : NULL;
    const struct reuse_scope *scope = delivery_reuse_current_scope(d);
    if (!original && s && s->full_record && scope && d->source_frame) {
        const struct reuse_discovery *discovery = delivery_reuse_discovery_for((struct reuse_scope *)scope,
            d->source_frame->semantic_context,s->full_record->context[10]);
        if (!discovery || strcmp(discovery->revision,d->reuse_discovery_revision) ||
            strcmp(discovery->recipe->digest,s->full_record->recipe->digest)) return 0;
    }
    return s && s->full_record && d->source_frame && source_frame_registry_current_locked(d) &&
        delivery_reuse_record_current_for(d,s->full_record,delivery_reuse_current_scope(d),original,NULL,
            s->projected ? s->projected->fast.representation : s->full_record->context[10],s->fast_binding) &&
        source_body_record_bytes(d,s->full_record);
}
/* One complete immutable object. Missing/busy/expired objects do not fetch or
 * wait. ALL originals (even omitted or empty units) are pinned and checked. */
static int projection_pin(VRT_CTX, struct continuation *d, struct delivery_fragment *f,
    const char *sha256, size_t length, const char *marker, struct objcore **object, double *deadline) {
    struct delivery_reuse_pin wire = {0};
    const char *actual; char digest[65]; int ok = 0;
    *object = delivery_reuse_lookup(ctx,d,f);
    if (!*object) return 0;
    if (marker) {
        actual = HTTP_GetHdrPack(ctx->req->wrk,*object,projection_object_marker);
        if (!actual || strcmp(actual,marker)) goto done;
    }
    *deadline = fmin(*deadline,(*object)->t_origin+(*object)->ttl);
    if (*deadline <= VTIM_real() || ObjGetLen(ctx->req->wrk,*object) != length ||
        ObjIterate(ctx->req->wrk,*object,&wire,delivery_reuse_chunk,1) || wire.length != length ||
        !delivery_selection_digest((const unsigned char *)(wire.copy ? wire.copy : ""),length,digest) || strcmp(digest,sha256)) goto done;
    ok = 1;
done:
    free(wire.copy);
    if (!ok) (void)HSH_DerefObjCore(ctx->req->wrk,object);
    return ok;
}
static int projection_pin_originals(VRT_CTX, struct continuation *d) {
    struct source_body_admission *s = d->source_body;
    const struct delivery_reuse_admitted_fragment *row;
    struct delivery_reuse_pin **tail;
    if (s->artifact_pins) return 0;
    s->artifact_pins = calloc(1,sizeof(*s->artifact_pins));
    if (!s->artifact_pins) return 0;
    tail = &s->artifact_pins->pins;
    for (row = s->full_record->fragments; row; row = row->next) {
        struct delivery_fragment *f;
        struct delivery_reuse_pin *pin = calloc(1,sizeof(*pin));
        if (!pin) return 0;
        *tail = pin; tail = &pin->next;
        for (f = d->fragments; f && strcmp(f->url,row->url); f = f->next) {}
        if (!f || row->source_byte_length > SIZE_MAX) return 0;
        pin->fragment = f; pin->deadline = fmin(s->artifact_deadline,(double)row->body_valid_until);
        if (!projection_pin(ctx,d,f,row->source_body_sha256,(size_t)row->source_byte_length,NULL,&pin->object,&pin->deadline)) return 0;
        s->artifact_deadline = fmin(s->artifact_deadline,pin->deadline); pin->state = REUSE_HIT;
    }
    return 1;
}
static int projection_pins_current(VRT_CTX, struct continuation *d) {
    const struct source_body_admission *s = d->source_body;
    const struct delivery_reuse_pin *pin;
    struct objcore *current;
    int ok = s && s->artifact_pins && s->artifact_deadline > VTIM_real();
    for (pin = ok ? s->artifact_pins->pins : NULL; ok && pin; pin = pin->next) {
        current = delivery_reuse_lookup(ctx,d,pin->fragment);
        ok = current && current == pin->object && pin->deadline > VTIM_real();
        if (current) (void)HSH_DerefObjCore(ctx->req->wrk,&current);
    }
    if (ok && s->artifact_object) {
        current = delivery_reuse_lookup(ctx,d,s->artifact_source);
        ok = current && current == s->artifact_object;
        if (current) (void)HSH_DerefObjCore(ctx->req->wrk,&current);
    }
    if (ok && s->commit_object) {
        current = delivery_reuse_lookup(ctx,d,s->commit_source);
        ok = current && current == s->commit_object;
        if (current) (void)HSH_DerefObjCore(ctx->req->wrk,&current);
    }
    return ok;
}
static int projection_commit_payload(struct continuation *d) {
    struct source_body_admission *s = d->source_body;
    struct vsb *b = VSB_new_auto();
    int ok = b && s->artifact_deadline > VTIM_real() &&
        projection_string(b,"ultracache-initial-script-commit-v1") && projection_number(b,1,4) &&
        projection_number(b,(uint64_t)floor(s->artifact_deadline),8) &&
        projection_string(b,d->source_frame->semantic_context) && projection_string(b,s->prepare_digest) &&
        projection_number(b,1,4) && projection_string(b,"initial-script-artifact-v1") && projection_string(b,"native") &&
        projection_string(b,s->artifact_key) && projection_string(b,s->artifact->sha256) &&
        projection_number(b,s->artifact->length,8) && projection_string(b,s->artifact->template_digest) &&
        projection_string(b,s->artifact_union) && projection_lp(b,s->full_wire,s->full_wire_length) && VSB_finish(b) == 0;
    if (ok) {
        s->commit_source = projection_source("metadata",s->metadata_key,VSB_data(b),(size_t)VSB_len(b),s->artifact_deadline);
        ok = s->commit_source != NULL;
    }
    if (b) VSB_destroy(&b);
    return ok;
}
static int projection_full_fresh(struct continuation *d) {
    int current;
    pthread_mutex_lock(&lock); current = source_body_record_current_locked(d) && projection_full_current_locked(d,1); pthread_mutex_unlock(&lock);
    return current;
}
static int projected_artifact_schedule(VRT_CTX, struct continuation *d) {
    struct source_body_admission *s = d ? d->source_body : NULL;
    const struct reuse_scope *scope;
    int key = 0;
    if (!s || s->artifact_attempted || !s->full_record || !s->artifact || !s->full_wire) return 0;
    s->artifact_attempted = 1;
    if (!projection_full_fresh(d) || !projection_header_digest(s)) return 0;
    s->artifact_deadline = fmin(d->source_frame->deadline,fmin(d->public_deadline,(double)s->full_record->valid_until));
    if (!projection_pin_originals(ctx,d)) return 0;
    pthread_mutex_lock(&lock);
    scope = delivery_reuse_current_scope(d);
    if (scope && projection_full_current_locked(d,1)) key = projection_metadata_key(scope,d,s->full_record->context[10],
        s->full_record->recipe->digest,s->fast_binding,s->metadata_key);
    pthread_mutex_unlock(&lock);
    if (!key || !projection_pins_current(ctx,d) || !(s->artifact_source = projection_source("artifact",s->artifact_key,
        s->artifact->body,s->artifact->length,s->artifact_deadline))) return 0;
    s->artifact_stage = 1; s->restart = ctx->req->restarts+1;
    d->phase = D_SOURCE_PROJECTION_OBJECT; return 1;
}
static const struct delivery_fragment *projected_artifact_source(const struct continuation *d, const char *url) {
    const struct source_body_admission *s = d ? d->source_body : NULL;
    const struct delivery_fragment *f = s ? s->artifact_stage == 1 ? s->artifact_source : s->artifact_stage == 2 ? s->commit_source : NULL : NULL;
    return d && d->phase == D_SOURCE_PROJECTION_OBJECT && f && url && !strcmp(f->url,url) ? f : NULL;
}
static int projected_artifact_source_owned(const struct continuation *d, const char *url, const char *key) {
    const struct delivery_fragment *f = projected_artifact_source(d,url);
    const struct source_body_admission *s = d ? d->source_body : NULL;
    return f && key && !strcmp(f->cache_key,key) && s->artifact_deadline > VTIM_real() &&
        source_body_record_current_locked(d) && projection_full_current_locked(d,1);
}
static int projected_artifact_resume(VRT_CTX, const struct continuation *d) {
    const struct source_body_admission *s = d ? d->source_body : NULL;
    const char *url = ctx->http_req->hd[HTTP_HDR_URL].b;
    const struct delivery_fragment *f = s ? s->artifact_stage == 1 ? s->artifact_source : s->commit_source : NULL;
    return s && f && d->phase == D_SOURCE_PROJECTION_OBJECT && !d->failed && !ctx->req->esi_level &&
        ctx->req->restarts == s->restart && !strcmp(ctx->http_req->hd[HTTP_HDR_METHOD].b,"GET") &&
        delivery_header_equals(ctx->http_req,H_Host,d->host) && delivery_header_equals(ctx->http_req,h_adapter_site,d->site) &&
        ((s->resume_uri && !strcmp(s->resume_uri,url)) || !strcmp(f->url,url));
}
static int projected_artifact_return_uri(const struct continuation *d, const char *url) {
    const struct source_body_admission *s = d ? d->source_body : NULL;
    return s && url && ((s->artifact_source && !strcmp(s->artifact_source->url,url)) ||
        (s->commit_source && !strcmp(s->commit_source->url,url)));
}
static int projected_artifact_object(VRT_CTX, const struct continuation *d) {
    return projected_artifact_resume(ctx,d) && projected_artifact_source(d,ctx->http_req->hd[HTTP_HDR_URL].b) != NULL;
}
static int projected_artifact_recv(VRT_CTX, struct continuation *d) {
    struct source_body_admission *s = d->source_body;
    const struct delivery_fragment *f = s->artifact_stage == 1 ? s->artifact_source : s->commit_source;
    if (!projected_artifact_resume(ctx,d)) return -1;
    delivery_request_url(ctx,f->url); http_ForceHeader(ctx->http_req,h_private_key,f->cache_key);
    http_ForceHeader(ctx->http_req,h_key,d->request_id);
    http_Unset(ctx->http_req,H_Cookie); http_Unset(ctx->http_req,H_Authorization); http_Unset(ctx->http_req,H_Accept_Encoding);
    /* A commit is made by this qualified owner, never an old metadata HIT. */
    VRT_l_req_hash_always_miss(ctx,s->artifact_stage == 2);
    return WS_Overflowed(ctx->ws) ? -1 : 3;
}
static int projected_artifact_deliver(VRT_CTX, struct continuation *d) {
    struct source_body_admission *s = d->source_body;
    struct delivery_fragment *f = s->artifact_stage == 1 ? s->artifact_source : s->commit_source;
    struct objcore **object = s->artifact_stage == 1 ? &s->artifact_object : &s->commit_object;
    char sha[65]; int valid = 0;
    if (!projected_artifact_resume(ctx,d) || !f || strcmp(ctx->http_req->hd[HTTP_HDR_URL].b,f->url)) return -1;
    if (http_GetStatus(ctx->http_resp) == 200 && delivery_selection_digest((const unsigned char *)f->html,f->length,sha) &&
        projection_pin(ctx,d,f,sha,f->length,s->artifact_stage == 1 ? "artifact-v1" : "metadata-v1",object,&s->artifact_deadline) &&
        projection_full_fresh(d) && projection_pins_current(ctx,d)) valid = 1;
    s->resume_uri = f->url;
    if (valid && s->artifact_stage == 1 && projection_commit_payload(d)) {
        s->artifact_stage = 2; s->restart = ctx->req->restarts+1; return 1;
    }
    if (valid && s->artifact_stage == 2) {
        struct reuse_scope *scope;
        pthread_mutex_lock(&lock); scope = delivery_reuse_current_scope(d);
        valid = scope && projection_full_current_locked(d,1) && delivery_reuse_publish_recipe_for(
            d->source_frame->semantic_context,s->full_record->context[10],scope,s->full_record->recipe,s->artifact_deadline);
        pthread_mutex_unlock(&lock);
        if (valid) VSLb(ctx->vsl,SLT_Debug,"uc-projection artifact=committed");
    }
    VRT_l_req_hash_always_miss(ctx,0);
    d->phase = D_FINALIZE_RETURN; d->reuse_final_restart = ctx->req->restarts+1; return 1;
}
/* RETAINED is a native grant, not a pretend backend execution/CAPTURED lease. */
static int projected_artifact_retained_locked(const struct continuation *d) {
    const struct source_body_admission *s = d ? d->source_body : NULL;
    const struct delivery_reuse_pin *pin;
    if (!s || !s->retained || !s->artifact_object || !s->commit_object || !s->artifact_pins ||
        s->artifact_deadline <= VTIM_real() || !projection_full_current_locked(d,0)) return 0;
    for (pin = s->artifact_pins->pins; pin; pin = pin->next)
        if (!pin->object || pin->state != REUSE_HIT || pin->deadline <= VTIM_real()) return 0;
    return 1;
}
/* Strict private commit reader. Its bytes originate only in the native
 * virtual source above; current authority is independently checked below. */
static int projection_read_commit(const void *body, size_t length, struct source_body_admission *s,
    const char *semantic, struct delivery_projected_reuse_record **record) {
    struct projection_reader r = {body,length,0};
    const unsigned char *bytes; size_t n; uint64_t value;
    char actual[65];
    if (!projection_read_lp(&r,&bytes,&n) || n != strlen("ultracache-initial-script-commit-v1") ||
        memcmp(bytes,"ultracache-initial-script-commit-v1",n) || !projection_read_number(&r,4,&value) || value != 1 ||
        !projection_read_number(&r,8,&value) || value <= VTIM_real() || value > (uint64_t)INT64_MAX) return 0;
    s->artifact_deadline = (double)value;
    if (!projection_read_hex(&r,actual) || strcmp(actual,semantic) || !projection_read_hex(&r,s->prepare_digest) ||
        !projection_read_number(&r,4,&value) || value != 1 ||
        !projection_read_lp(&r,&bytes,&n) || n != strlen("initial-script-artifact-v1") || memcmp(bytes,"initial-script-artifact-v1",n) ||
        !projection_read_lp(&r,&bytes,&n) || n != 6 || memcmp(bytes,"native",6) ||
        !projection_read_hex(&r,s->artifact_key) || !projection_read_hex(&r,s->artifact->sha256) ||
        !projection_read_number(&r,8,&value) || value > SIZE_MAX) return 0;
    s->artifact->length = (size_t)value;
    return projection_read_hex(&r,s->artifact->template_digest) && projection_read_hex(&r,s->artifact_union) &&
        projection_read_lp(&r,&bytes,&n) && r.offset == r.length &&
        delivery_projected_reuse_record_parse((const char *)bytes,n,record) && (*record)->projection;
}
static int projection_hot_fragments(struct continuation *d) {
    const struct delivery_reuse_admitted_fragment *row;
    struct delivery_fragment **tail = &d->fragments;
    for (row = d->source_body->full_record->fragments; row; row = row->next) {
        const struct delivery_reuse_descriptor *descriptor;
        struct delivery_fragment *f = calloc(1,sizeof(*f));
        if (!f) return 0;
        *tail = f; tail = &f->next;
        for (descriptor = d->source_body->full_record->recipe->fragments; descriptor && strcmp(descriptor->descriptor,row->descriptor); descriptor = descriptor->next) {}
        if (!descriptor || !(f->url = strdup(row->url)) || !(f->cache_key = strdup(row->cache_key)) ||
            !(f->cache_tags = strdup(row->cache_tags)) || !(f->html = strdup(""))) return 0;
        f->cache_ttl = row->cache_ttl; f->cache_deadline = (double)row->body_valid_until; f->occurrences = descriptor->occurrences;
    }
    return 1;
}
static int projected_artifact_try_hit(VRT_CTX, struct continuation *d) {
    struct source_body_admission *s = NULL;
    struct delivery_source_frame *f = d ? d->source_frame : NULL;
    struct delivery_projected_reuse_record *parsed = NULL;
    struct delivery_script_projection *projection = NULL;
    struct delivery_projection_reference *refs = NULL;
    struct delivery_projected_reuse_context fast;
    struct delivery_reuse_recipe *recipe = NULL;
    struct delivery_reuse_pin wire = {0}, payload = {0}, *pin;
    struct reuse_scope *scope; struct reuse_discovery *discovery;
    struct delivery_reuse_context page;
    unsigned char *inputs = NULL; size_t input_length = 0, i;
    char expected[65], union_digest[65]; const char *marker;
    int ready = 0, valid = 0;
    if (!f || f->phase != SOURCE_FRAME_FROZEN || !public_policy(f->semantic_context) || d->source_body || d->fragments) return 0;
    memset(&fast,0,sizeof(fast));
    pthread_mutex_lock(&lock);
    scope = reuse_scope_find(d->site,d->host,d->inventory_manifest->scope);
    if (scope && scope->enabled && !scope->fragment_cache_disabled && !scope->revision_pending && reuse_scope_ready(scope) &&
        source_frame_registry_current_locked(d) && delivery_projected_reuse_representation(f->javascript_policy,f->semantic_context,
            d->reuse_representation,fast.representation)) {
        discovery = delivery_reuse_discovery_for(scope,f->semantic_context,fast.representation);
        if (discovery && discovery->recipe->occurrences == d->occurrences && (recipe = delivery_reuse_recipe_clone(discovery->recipe)) &&
            (s = calloc(1,sizeof(*s))) && (d->reuse_scope = strdup(scope->scope))) {
            d->source_body = s;
            memcpy(d->reuse_epoch,public_registry_epoch,65); memcpy(d->reuse_incarnation,scope->incarnation,65);
            memcpy(d->reuse_native_policy,scope->native_policy,65); memcpy(d->reuse_wp_policy,scope->wordpress_policy,65);
            memcpy(d->reuse_policy,scope->policy,65); memcpy(d->reuse_recipe,recipe->digest,65); d->reuse_negotiated = 1;
            memcpy(d->reuse_discovery_revision,discovery->revision,65);
            page = (struct delivery_reuse_context){d->site,d->host,scope->scope,public_registry_epoch,scope->native_policy,
                scope->wordpress_policy,scope->policy,d->reuse_publication,fast.representation,recipe->digest};
            ready = delivery_reuse_input_projection(recipe->inputs,(const unsigned char *)delivery_personal_cookie(d),
                strlen(delivery_personal_cookie(d)),&inputs,&input_length) == DELIVERY_REUSE_INPUT_OK &&
                delivery_reuse_input_mac(scope->reuse_key,&page,inputs,input_length,s->fast_binding) &&
                projection_metadata_key(scope,d,fast.representation,recipe->digest,s->fast_binding,s->metadata_key);
        }
    }
    pthread_mutex_unlock(&lock);
    if (!ready || !(s->artifact = calloc(1,sizeof(*s->artifact))) ||
        !(s->commit_source = projection_source("metadata",s->metadata_key,"",0,f->deadline))) goto done;
    s->commit_object = delivery_reuse_lookup(ctx,d,s->commit_source);
    if (!s->commit_object || !(marker = HTTP_GetHdrPack(ctx->req->wrk,s->commit_object,projection_object_marker)) || strcmp(marker,"metadata-v1") ||
        ObjIterate(ctx->req->wrk,s->commit_object,&wire,delivery_reuse_chunk,1) ||
        !projection_read_commit(wire.copy,wire.length,s,f->semantic_context,&parsed) ||
        strcmp(parsed->fast_context.representation,fast.representation) || strcmp(parsed->projection->original_url,d->url)) goto done;
    s->full_record = parsed->projection; parsed->projection = NULL;
    s->artifact_deadline = fmin(s->artifact_deadline,fmin(f->deadline,fmin(d->public_deadline,
        s->commit_object->t_origin+s->commit_object->ttl)));
    if (!delivery_reuse_bound_record(NULL,s->full_record,s->artifact_deadline,0)) goto done;
    pthread_mutex_lock(&lock); scope = delivery_reuse_current_scope(d);
    ready = scope && delivery_reuse_record_current_for(d,s->full_record,scope,0,NULL,fast.representation,s->fast_binding) &&
        delivery_projection_union_digest(s->full_record,union_digest) && !strcmp(union_digest,s->artifact_union) &&
        delivery_projection_artifact_key(scope->reuse_key,s->full_record,s->artifact_union,s->artifact->template_digest,s->artifact->sha256,expected) &&
        !strcmp(expected,s->artifact_key);
    pthread_mutex_unlock(&lock);
    if (!ready || !projection_hot_fragments(d)) goto done;
    /* Bodies are copied only from real complete native objects. Empty is a
     * genuine body, never absence or permission inferred from a missing row. */
    s->artifact_pins = calloc(1,sizeof(*s->artifact_pins));
    if (!s->artifact_pins) goto done;
    {
        const struct delivery_reuse_admitted_fragment *row;
        struct delivery_reuse_pin **tail = &s->artifact_pins->pins;
        struct delivery_fragment *fragment = d->fragments;
        for (row = s->full_record->fragments; row; row = row->next, fragment = fragment->next) {
            pin = calloc(1,sizeof(*pin)); if (!pin) goto done;
            *tail = pin; tail = &pin->next; pin->fragment = fragment; pin->deadline = s->artifact_deadline;
            if (row->source_byte_length > SIZE_MAX || !projection_pin(ctx,d,fragment,row->source_body_sha256,
                (size_t)row->source_byte_length,NULL,&pin->object,&pin->deadline) ||
                ObjIterate(ctx->req->wrk,pin->object,pin,delivery_reuse_chunk,1)) goto done;
            free(fragment->html); fragment->html = pin->copy ? pin->copy : strdup("");
            fragment->length = pin->length; pin->copy = NULL; pin->length = pin->capacity = 0;
            if (!fragment->html) goto done;
            pin->state = REUSE_HIT; s->artifact_deadline = fmin(s->artifact_deadline,pin->deadline);
        }
    }
    s->artifact_source = projection_source("artifact",s->artifact_key,"",0,s->artifact_deadline);
    if (!s->artifact_source || !projection_pin(ctx,d,s->artifact_source,s->artifact->sha256,s->artifact->length,
        "artifact-v1",&s->artifact_object,&s->artifact_deadline) ||
        ObjIterate(ctx->req->wrk,s->artifact_object,&payload,delivery_reuse_chunk,1) || !projection_pins_current(ctx,d)) goto done;
    pthread_mutex_lock(&lock);
    ready = projection_full_current_locked(d,0);
    if (ready) { s->retained = 1; f->phase = SOURCE_FRAME_RETAINED; }
    pthread_mutex_unlock(&lock);
    if (!ready) goto done;
    d->phase = D_DELIVERED;
    if (!delivery_copy_begin(ctx,d,f->javascript_policy) || !source_composition_original_tree(ctx,d,0) ||
        !delivery_copy_seal(d->copy_state->program) || f->count > SIZE_MAX/sizeof(*refs) ||
        !(refs = calloc(f->count,sizeof(*refs)))) goto done;
    for (i = 0; i < f->count; ++i) {
        size_t occurrence = d->copy_state->program->units[i].occurrence;
        if (occurrence >= f->count) goto done;
        refs[i].unit = f->units[occurrence].unit_ref; refs[i].occurrence = f->units[occurrence].occurrence_ref;
    }
    {
        struct delivery_projection_rebind_context c = {f->id,f->context,f->manifest,f->javascript_policy,f->application_scope,f->semantic_context};
        if (!delivery_projection_artifact_rebind(d->copy_state->program,refs,f->count,&c,payload.copy,payload.length,
            s->artifact->sha256,s->artifact->template_digest,&projection) || !delivery_script_projection_try_bind(ctx,d,projection)) goto done;
        projection = NULL;
    }
    if (!projection_pins_current(ctx,d) || !delivery_copy_current(ctx,d)) goto done;
    d->script_source_complete = 1; d->reuse_fast = 1; valid = 1;
    VSLb(ctx->vsl,SLT_Debug,"uc-projection artifact=materialized");
    VSLb(ctx->vsl,SLT_Debug,"uc-projection reuse=hit");
done:
    free(refs); free(wire.copy); free(payload.copy); delivery_reuse_frame_free(inputs,input_length);
    delivery_reuse_recipe_free(recipe); delivery_projected_reuse_record_free(parsed); delivery_script_projection_free(projection);
    if (!valid && s) {
        delivery_copy_state_free(d->copy_state); d->copy_state = NULL;
        source_body_free(ctx,s); d->source_body = NULL;
        delivery_free_fragments(d->fragments); d->fragments = NULL;
        d->reuse_negotiated = d->reuse_fast = 0; free(d->reuse_scope); d->reuse_scope = NULL; d->reuse_recipe[0] = 0;
        f->phase = SOURCE_FRAME_FROZEN; d->phase = D_FAILED;
    }
    return valid;
}
#else
static int projected_artifact_schedule(VRT_CTX, struct continuation *d) { (void)ctx; (void)d; return 0; }
static int projected_artifact_recv(VRT_CTX, struct continuation *d) { (void)ctx; (void)d; return -1; }
static int projected_artifact_deliver(VRT_CTX, struct continuation *d) { (void)ctx; (void)d; return -1; }
static int projected_artifact_resume(VRT_CTX, const struct continuation *d) { (void)ctx; (void)d; return 0; }
static int projected_artifact_object(VRT_CTX, const struct continuation *d) { (void)ctx; (void)d; return 0; }
static int projected_artifact_return_uri(const struct continuation *d, const char *url) { (void)d; (void)url; return 0; }
static const struct delivery_fragment *projected_artifact_source(const struct continuation *d, const char *url) { (void)d; (void)url; return NULL; }
static int projected_artifact_source_owned(const struct continuation *d, const char *url, const char *key) { (void)d; (void)url; (void)key; return 0; }
static int projected_artifact_retained_locked(const struct continuation *d) { (void)d; return 0; }
static int projected_artifact_try_hit(VRT_CTX, struct continuation *d) { (void)ctx; (void)d; return 0; }
#endif
