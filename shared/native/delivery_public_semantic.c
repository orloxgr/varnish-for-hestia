/* SPDX-License-Identifier: GPL-3.0-or-later
 * Dormant representation/header framing, included after portable reuse codecs.
 * No native caller, header-selection policy, wire support or reuse grant.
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
