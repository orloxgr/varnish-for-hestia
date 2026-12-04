/* SPDX-License-Identifier: GPL-3.0-or-later
 * Private boundary references from the EXISTING selected-publication discovery
 * owner. No private metadata/body lookup, Cookie projection, or reuse grant.
 */
#ifdef UC_NATIVE_PRIVATE_REUSE
struct inventory_manifest {
    struct delivery_reuse_recipe *recipe;
    char *scope, *host;
    char epoch[65], incarnation[65], revision[65], discovery_revision[65];
    char native_policy[65], wordpress_policy[65], reuse_policy[65];
    char javascript_policy[65];
    char publication[65], representation[65];
    uint64_t declaration_identity;
    double deadline;
};
static void inventory_manifest_free(struct inventory_manifest *m) {
    if (!m) return;
    delivery_reuse_recipe_free(m->recipe); free(m->scope); free(m->host); free(m);
}
/* Caller holds the same registration/public-discovery actor lock. */
static int inventory_manifest_current_locked(const struct continuation *d) {
    const struct inventory_manifest *m = d ? d->inventory_manifest : NULL;
    const struct public_declaration *p = m ? public_declaration_for_url(d->site,d->host,d->url) : NULL;
    struct reuse_scope *scope = p ? reuse_scope_find(d->site,d->host,p->scope) : NULL;
    const struct reuse_discovery *discovery;
    if (!m || !p || !p->parent_enabled || p->identity != m->declaration_identity ||
        strcmp(p->scope,m->scope) || strcmp(d->host,m->host) || strcmp(public_registry_epoch,m->epoch) ||
        !reuse_scope_ready(scope) || strcmp(scope->incarnation,m->incarnation) ||
        strcmp(scope->revision,m->revision) || strcmp(scope->native_policy,m->native_policy) ||
        strcmp(scope->wordpress_policy,m->wordpress_policy) || strcmp(scope->policy,m->reuse_policy) ||
        strcmp(p->wordpress_policy,m->wordpress_policy) || m->deadline <= VTIM_real() ||
        strcmp(p->javascript_policy,m->javascript_policy) ||
        strcmp(d->reuse_publication,m->publication) || strcmp(d->reuse_representation,m->representation)) return 0;
    discovery = delivery_reuse_discovery(scope,d);
    return discovery && !strcmp(discovery->revision,m->discovery_revision) &&
        !strcmp(discovery->recipe->digest,m->recipe->digest) && discovery->recipe->occurrences == d->occurrences;
}
static inline int delivery_inventory_manifest_capture(VRT_CTX, struct continuation *d) {
    struct inventory_manifest *m;
    struct public_declaration *p;
    struct reuse_scope *scope;
    const struct reuse_discovery *discovery;
    const char *native = reuse_single(ctx->http_req,HDR("X-SCP-Selection-Native-Policy"));
    int current = 0;
    if (!d || d->inventory_manifest || !*d->reuse_publication || !*d->reuse_representation || !native) return 0;
    m = calloc(1,sizeof(*m)); if (!m) return 0;
    pthread_mutex_lock(&lock);
    p = public_declaration_for_url(d->site,d->host,d->url);
    scope = p ? reuse_scope_find(d->site,d->host,p->scope) : NULL;
    if (!p || !p->parent_enabled || !reuse_scope_ready(scope) ||
        strcmp(native,scope->native_policy) || strcmp(p->wordpress_policy,scope->wordpress_policy)) goto done;
    discovery = delivery_reuse_discovery(scope,d);
    if (!discovery) {
        /* Existing verified public guest/source declaration only. This does
         * not read owner-bound metadata or infer private identity from cookies. */
        delivery_reuse_source_discovery(ctx,d,p,scope);
        discovery = delivery_reuse_discovery(scope,d);
    }
    if (!discovery || discovery->recipe->occurrences != d->occurrences) goto done;
    m->recipe = delivery_reuse_recipe_clone(discovery->recipe); m->scope = strdup(p->scope); m->host = strdup(p->host);
    if (!m->recipe || !m->scope || !m->host) goto done;
    memcpy(m->epoch,public_registry_epoch,65); memcpy(m->incarnation,scope->incarnation,65);
    memcpy(m->revision,scope->revision,65); memcpy(m->discovery_revision,discovery->revision,65);
    memcpy(m->native_policy,scope->native_policy,65); memcpy(m->wordpress_policy,scope->wordpress_policy,65);
    memcpy(m->javascript_policy,p->javascript_policy,65);
    memcpy(m->reuse_policy,scope->policy,65); memcpy(m->publication,d->reuse_publication,65);
    memcpy(m->representation,d->reuse_representation,65);
    m->declaration_identity = p->identity; m->deadline = fmin(discovery->deadline,d->public_deadline);
    d->inventory_manifest = m;
    current = inventory_manifest_current_locked(d);
done:
    pthread_mutex_unlock(&lock);
    if (!current) { d->inventory_manifest = NULL; inventory_manifest_free(m); }
    return current;
}
static int inventory_manifest_reference(const struct inventory_manifest *m,
    const struct delivery_reuse_descriptor *descriptor, char digest[65]) {
    struct VSHA256Context hash;
    VSHA256_Init(&hash);
    reuse_hash_lp(&hash,"uc-private-boundary-reference-internal-v1",sizeof("uc-private-boundary-reference-internal-v1")-1);
    reuse_hash_lp(&hash,m->epoch,64); reuse_hash_lp(&hash,m->incarnation,64);
    reuse_hash_lp(&hash,m->host,strlen(m->host)); reuse_hash_lp(&hash,m->scope,strlen(m->scope));
    reuse_hash_lp(&hash,m->revision,64); reuse_hash_lp(&hash,m->publication,64);
    reuse_hash_lp(&hash,m->representation,64); reuse_hash_lp(&hash,m->recipe->digest,64);
    reuse_hash_lp(&hash,descriptor->descriptor,64);
    inventory_native_hex(&hash,digest); return 1;
}
static inline int delivery_inventory_manifest_boundary(struct continuation *d, size_t index) {
    const struct inventory_manifest *m = d ? d->inventory_manifest : NULL;
    const struct delivery_reuse_descriptor *descriptor;
    char reference[65]; int current;
    if (!m || !d->public_inventory || !index || index >= d->public_inventory->count ||
        strcmp(d->public_inventory->nodes[index].host,m->host)) return 0;
    pthread_mutex_lock(&lock); current = inventory_manifest_current_locked(d); pthread_mutex_unlock(&lock);
    if (!current) return 0;
    for (descriptor = m->recipe->fragments; descriptor; descriptor = descriptor->next)
        if (!strcmp(descriptor->url,d->public_inventory->nodes[index].url))
            return inventory_manifest_reference(m,descriptor,reference) &&
                delivery_inventory_boundary(d->public_inventory,index,reference);
    return 0; /* unknown is not a private boundary or a public permission */
}
static int inventory_manifest_boundary_current(void *context, const struct delivery_inventory_occurrence *o) {
    struct continuation *d = context;
    const struct inventory_manifest *m = d ? d->inventory_manifest : NULL;
    const struct delivery_reuse_descriptor *descriptor;
    char expected[65]; int current;
    if (!m || o->kind != INVENTORY_PRIVATE_BOUNDARY || !o->boundary || strcmp(o->host,m->host)) return 0;
    pthread_mutex_lock(&lock); current = inventory_manifest_current_locked(d); pthread_mutex_unlock(&lock);
    if (!current) return 0;
    for (descriptor = m->recipe->fragments; descriptor; descriptor = descriptor->next)
        if (!strcmp(descriptor->url,o->url))
            return inventory_manifest_reference(m,descriptor,expected) && !strcmp(expected,o->boundary);
    return 0;
}
static inline int delivery_inventory_manifest_context(VRT_CTX, struct continuation *d, char digest[65]) {
    const struct delivery_reuse_descriptor *descriptor;
    size_t i;
    if (!d || !d->inventory_manifest || !d->public_inventory) return 0;
    for (descriptor = d->inventory_manifest->recipe->fragments; descriptor; descriptor = descriptor->next) {
        uint64_t count = 0;
        for (i = 1; i < d->public_inventory->count; ++i) {
            const struct delivery_inventory_occurrence *o = &d->public_inventory->nodes[i];
            if (o->kind == INVENTORY_PRIVATE_BOUNDARY && !strcmp(o->host,d->inventory_manifest->host) &&
                !strcmp(o->url,descriptor->url)) {
                if (count == UINT64_MAX) return 0;
                ++count;
            }
        }
        if (count != descriptor->occurrences) return 0;
    }
    return delivery_inventory_native_context(ctx,d,inventory_manifest_boundary_current,d,digest);
}
#else
static void inventory_manifest_free(struct inventory_manifest *m) { (void)m; }
#endif
