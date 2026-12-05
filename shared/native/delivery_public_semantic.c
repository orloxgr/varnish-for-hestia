/* SPDX-License-Identifier: GPL-3.0-or-later
 * Portable representation/header/tree framing after the reuse codecs.
 * The existing source-frame owner supplies actual captured facts. This is not
 * a header-selection policy, wire support or permission to replay.
 */
#include "delivery_public_semantic.h"
struct semantic_header {
    char *name;
    const char *value;
    size_t length, order;
};
static int semantic_header_compare(const void *left, const void *right) {
    const struct semantic_header *a = left, *b = right;
    int result = strcmp(a->name,b->name);
    if (result) return result;
    return a->order < b->order ? -1 : a->order != b->order;
}
static int semantic_value(const char *text, const char **value, size_t *length) {
    size_t i, n;
    if (!text) return 0;
    n = strlen(text);
    for (i = 0; i < n; ++i) {
        unsigned char c = (unsigned char)text[i];
        if ((c < 32 && c != '\t') || c == 127) return 0;
    }
    while (n && (*text == ' ' || *text == '\t')) { ++text; --n; }
    while (n && (text[n-1] == ' ' || text[n-1] == '\t')) --n;
    *value = text; *length = n; return 1;
}
int delivery_public_semantic_representation(const void *digest, size_t digest_length,
    const void *vary, size_t vary_length, char result[65]) {
    struct reuse_frame frame = {NULL,0,0};
    int ok = 0;
    if (!result) return 0;
    result[0] = 0;
    if (!digest || digest_length != 32 || (!vary && vary_length)) return 0;
    if (reuse_lp_string(&frame,"ultracache-public-semantic-representation-v1") &&
        reuse_lp(&frame,digest,digest_length) && reuse_lp(&frame,vary,vary_length))
        ok = delivery_selection_digest(frame.bytes,frame.length,result);
    delivery_reuse_frame_free(frame.bytes,frame.length); return ok;
}
int delivery_public_semantic_headers(const char *content_type, const char *const *lines,
    size_t count, char result[65]) {
    struct reuse_frame frame = {NULL,0,0};
    struct semantic_header *headers = NULL;
    const char *type;
    size_t type_length, i, j;
    int ok = 0;
    if (!result) return 0;
    result[0] = 0;
    if ((!lines && count) || count > UINT32_MAX || count > SIZE_MAX/sizeof(*headers) ||
        !semantic_value(content_type,&type,&type_length) ||
        (count && !(headers = calloc(count,sizeof(*headers))))) return 0;
    for (i = 0; i < count; ++i) {
        const char *colon;
        size_t length;
        if (!lines[i] || !(colon = strchr(lines[i],':')) ||
            !reuse_token(lines[i],(size_t)(colon-lines[i]))) goto done;
        length = (size_t)(colon-lines[i]);
        headers[i].name = malloc(length+1);
        if (!headers[i].name) goto done;
        for (j = 0; j < length; ++j) {
            unsigned char c = (unsigned char)lines[i][j];
            headers[i].name[j] = (char)(c >= 'A' && c <= 'Z' ? c+'a'-'A' : c);
        }
        headers[i].name[length] = 0; headers[i].order = i;
        /* Content-Type comes from final HTML, never the prepare JSON media type.
         * Duplicate/parallel ownership is an error, not last-wins behavior. */
        if (!strcmp(headers[i].name,"content-type") ||
            !semantic_value(colon+1,&headers[i].value,&headers[i].length)) goto done;
    }
    if (count > 1) qsort(headers,count,sizeof(*headers),semantic_header_compare);
    if (!reuse_lp_string(&frame,"ultracache-forwarded-semantic-headers-v1") ||
        !reuse_u32(&frame,1) || !reuse_lp(&frame,type,type_length) || !reuse_u32(&frame,count)) goto done;
    for (i = 0; i < count; ++i)
        if (!reuse_lp_string(&frame,headers[i].name) || !reuse_lp(&frame,headers[i].value,headers[i].length)) goto done;
    ok = delivery_selection_digest(frame.bytes,frame.length,result);
done:
    for (i = 0; i < count; ++i) free(headers[i].name);
    free(headers); delivery_reuse_frame_free(frame.bytes,frame.length); return ok;
}

struct semantic_range { size_t offset, length; };
struct semantic_node {
    struct delivery_view_event *events;
    struct semantic_range *ranges;
    size_t event_count, range_count;
};
struct semantic_walk { size_t node, next; };
static int semantic_event_compare(const void *left, const void *right) {
    const struct delivery_view_event *a = left, *b = right;
    if (a->offset != b->offset) return a->offset < b->offset ? -1 : 1;
    return a->order < b->order ? -1 : a->order != b->order;
}
static int semantic_public_node(const struct delivery_public_inventory *p, size_t index,
    const struct delivery_public_view *view, struct semantic_node *node) {
    size_t i, j, cursor = 0, children = 0;
    char sha[65];
    if (!view || (!view->body && view->length) ||
        !delivery_selection_digest(view->body,view->length,sha) || strcmp(sha,view->body_sha256) ||
        view->extent_count > SIZE_MAX/sizeof(*node->ranges) || view->event_count > SIZE_MAX/sizeof(*node->events) ||
        (view->extent_count && (!view->extents || !(node->ranges = calloc(view->extent_count,sizeof(*node->ranges))))) ||
        (view->event_count && (!view->events || !(node->events = malloc(view->event_count*sizeof(*node->events)))))) return 0;
    for (i = 0; i < view->extent_count; ++i) {
        const struct delivery_view_extent *e = &view->extents[i];
        struct semantic_range *last = node->range_count ? &node->ranges[node->range_count-1] : NULL;
        if (e->output > 1 || e->offset != cursor || e->length > view->length-cursor) return 0;
        cursor += e->length;
        if (!e->output || !e->length) continue;
        if (last && last->offset+last->length == e->offset) last->length += e->length;
        else node->ranges[node->range_count++] = (struct semantic_range){e->offset,e->length};
    }
    if (cursor != view->length) return 0;
    node->event_count = view->event_count;
    if (node->event_count) memcpy(node->events,view->events,node->event_count*sizeof(*node->events));
    if (node->event_count > 1) qsort(node->events,node->event_count,sizeof(*node->events),semantic_event_compare);
    for (i = 0; i < p->count; ++i) if (p->nodes[i].parent == index) ++children;
    if (children != node->event_count) return 0;
    for (i = 0; i < node->event_count; ++i) {
        const struct delivery_view_event *e = &node->events[i];
        if (e->offset > view->length || e->occurrence >= p->count ||
            p->nodes[e->occurrence].parent != index || p->nodes[e->occurrence].ordinal != e->order) return 0;
        for (j = 0; j < i; ++j)
            if (node->events[j].occurrence == e->occurrence || node->events[j].order == e->order) return 0;
    }
    return 1;
}
int delivery_public_semantic_context(const struct delivery_public_inventory *p,
    const char *host, const char *scope, const struct delivery_public_semantic_unit *units,
    size_t count, char result[65]) {
    struct semantic_node *nodes = NULL;
    struct semantic_walk *stack = NULL;
    size_t *order = NULL, *rank = NULL, i, j, used = 0, depth = 0;
    struct reuse_frame frame = {NULL,0,0};
    int ok = 0;
    if (!result) return 0;
    result[0] = 0;
    if (!p || p->failed || !p->nodes || !count || count != p->count || count > UINT32_MAX || !units ||
        !mutation_hex(p->site,32) || !host || !*host || !delivery_selection_scope_valid(scope) ||
        !p->entry_mode || strcmp(p->entry_mode,"initial-document") || !mutation_hex(p->javascript_policy,64) ||
        p->nodes[0].parent != SIZE_MAX || p->nodes[0].kind != INVENTORY_PUBLIC ||
        count > SIZE_MAX/sizeof(*nodes) || count > SIZE_MAX/sizeof(*stack) || count > SIZE_MAX/sizeof(*order) ||
        !(nodes = calloc(count,sizeof(*nodes))) || !(stack = malloc(count*sizeof(*stack))) ||
        !(order = malloc(count*sizeof(*order))) || !(rank = malloc(count*sizeof(*rank)))) goto done;
    for (i = 0; i < count; ++i) {
        const struct delivery_inventory_occurrence *o = &p->nodes[i];
        const struct delivery_public_semantic_unit *u = &units[i];
        rank[i] = SIZE_MAX;
        if (!o->host || !*o->host || !o->url || !delivery_relative(o->url) ||
            !delivery_selection_scope_valid(u->application_scope) || (i && o->parent >= count)) goto done;
        if (o->kind == INVENTORY_PUBLIC) {
            if (!mutation_hex(u->representation,64) || (i ? u->headers && *u->headers : !mutation_hex(u->headers,64)) ||
                !semantic_public_node(p,i,u->view,&nodes[i])) goto done;
        } else if (o->kind == INVENTORY_PRIVATE_BOUNDARY) {
            if (u->view || !mutation_hex(u->descriptor,64) || !u->occurrences || strcmp(u->application_scope,scope)) goto done;
            for (j = 0; j < count; ++j) if (p->nodes[j].parent == i) goto done;
        } else goto done;
    }
    /* Actual native event-tree preorder, not completion order or opaque refs. */
    stack[depth++] = (struct semantic_walk){0,0}; order[used++] = 0; rank[0] = 0;
    while (depth) {
        struct semantic_walk *at = &stack[depth-1];
        if (at->next == nodes[at->node].event_count) { --depth; continue; }
        i = nodes[at->node].events[at->next++].occurrence;
        if (rank[i] != SIZE_MAX || used >= count || depth >= count) goto done;
        rank[i] = used; order[used++] = i; stack[depth++] = (struct semantic_walk){i,0};
    }
    if (used != count || !reuse_lp_string(&frame,"ultracache-public-semantic-context-v1") || !reuse_u32(&frame,1) ||
        !reuse_lp_string(&frame,p->site) || !reuse_lp_string(&frame,host) || !reuse_lp_string(&frame,scope) ||
        !reuse_lp_string(&frame,DELIVERY_SOURCE_BODY_FORMAT) || !reuse_lp_string(&frame,p->javascript_policy) ||
        !reuse_u32(&frame,count)) goto done;
    for (i = 0; i < count; ++i) {
        size_t index = order[i];
        const struct delivery_inventory_occurrence *o = &p->nodes[index];
        const struct delivery_public_semantic_unit *u = &units[index];
        const struct semantic_node *n = &nodes[index];
        if (!reuse_u32(&frame,o->parent == SIZE_MAX ? UINT32_MAX : rank[o->parent]) || !reuse_u32(&frame,o->ordinal) ||
            !reuse_lp_string(&frame,o->kind == INVENTORY_PUBLIC ? "public" : "private") ||
            !reuse_lp_string(&frame,o->host) || !reuse_lp_string(&frame,o->url) || !reuse_lp_string(&frame,u->application_scope)) goto done;
        if (o->kind == INVENTORY_PRIVATE_BOUNDARY) {
            if (!reuse_lp_string(&frame,u->descriptor) || !reuse_u64(&frame,u->occurrences)) goto done;
            continue;
        }
        if (!reuse_lp_string(&frame,u->representation) || !reuse_lp_string(&frame,u->view->body_sha256) ||
            !reuse_u64(&frame,u->view->length) || !reuse_lp_string(&frame,u->headers ? u->headers : "") ||
            !reuse_u32(&frame,n->range_count)) goto done;
        for (j = 0; j < n->range_count; ++j)
            if (!reuse_u64(&frame,n->ranges[j].offset) || !reuse_u64(&frame,n->ranges[j].length)) goto done;
        if (!reuse_u32(&frame,n->event_count)) goto done;
        for (j = 0; j < n->event_count; ++j)
            if (!reuse_u64(&frame,n->events[j].offset) || !reuse_u32(&frame,n->events[j].order) ||
                !reuse_u32(&frame,rank[n->events[j].occurrence])) goto done;
    }
    ok = delivery_selection_digest(frame.bytes,frame.length,result);
done:
    if (nodes) for (i = 0; i < count; ++i) { free(nodes[i].events); free(nodes[i].ranges); }
    free(nodes); free(stack); free(order); free(rank); delivery_reuse_frame_free(frame.bytes,frame.length); return ok;
}
