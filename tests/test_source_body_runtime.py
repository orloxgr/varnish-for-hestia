"""Actual native object fills, with a synthetic authenticated provider/finalizer.
Not WordPress SQL/lifecycle proof or projected whole-page HIT qualification.
"""
import base64
import copy
import hashlib
import gzip
import http.client
import hmac
import json
import os
import subprocess
import time
import unittest
from pathlib import Path
from test_cookie_delivery import cookies
from test_source_composition_runtime import SourceApplication, SourceComposition, JS_POLICY
from test_source_retention_runtime import SourceRetentionRuntime
from test_script_projection_adoption import projection_for
from test_reuse_cookie_inputs import declaration, seal_recipe, lp
from test_reuse_authority import NativeReuseAuthority
from test_private_fragment_ttl import exchange
from test_delivery_continuation import PRIVATE, ADAPTIVE
from test_public_selection_runtime import control

KEY = hmac.digest(('A'*32).encode(), b'ultracache-delivery-reuse-key-v1', 'sha256')
BASE = ('siteId','canonicalHost','scope','epoch','nativePolicy','wordpressPolicy','reusePolicy')
INPUTS = declaration(['actual_session'])


def input_mac(context, visitor):
    frame = (lp('ultracache-cookie-inputs-v1') + (1000).to_bytes(4, 'big') + (1).to_bytes(4, 'big')
             + lp('actual_session') + (0).to_bytes(4, 'big') + (1).to_bytes(4, 'big')
             + lp('actual_session') + (1).to_bytes(4, 'big') + lp('actual_session') + lp(visitor))
    return hmac.new(KEY, lp('ultracache-private-identity-binding-v1')
                    + b''.join(lp(context[k]) for k in BASE) + lp(frame), 'sha256').hexdigest()


def page_mac(context, recipe, visitor):
    frame = (lp('ultracache-cookie-inputs-v1') + (1000).to_bytes(4, 'big') + (1).to_bytes(4, 'big')
             + lp('actual_session') + (0).to_bytes(4, 'big') + (1).to_bytes(4, 'big')
             + lp('actual_session') + (1).to_bytes(4, 'big') + lp('actual_session') + lp(visitor))
    return hmac.new(KEY, lp('ultracache-delivery-reuse-binding-v2') + b''.join(lp(context[k]) for k in BASE)
        + lp(context['representation']) + lp(recipe['digest']) + lp(frame), 'sha256').hexdigest()


class SourceBodyRuntime(unittest.TestCase):
    observed = SourceRetentionRuntime.observed
    declare = SourceRetentionRuntime.declare
    frame = SourceComposition.frame
    call = NativeReuseAuthority.call

    def exercise(self, corrupt=False, pending=False, compressed=False, empty=False, wrong_length=False,
                 projected=False, closure=True, wrong_plan=False, upgrade=False, full_replay=False, artifact_capture=False,
                 late_cookie=False, invalidate=None, changed_html_headers=False):
        holder, prepared, lookups, renders, finalizers = {}, {}, [], [], []
        recipe = seal_recipe(dict(inputs=INPUTS, fragments=[dict(url=PRIVATE, provider='mock', occurrences=2)]))
        if projected:
            recipe = seal_recipe(dict(inputs=INPUTS, fragments=[dict(url=PRIVATE, provider='mock', occurrences=2),
                dict(url=ADAPTIVE, provider='mock', occurrences=1)]))
        test = self

        class Producer(SourceApplication):
            def __call__(self, path, headers):
                phase = headers.get('X-UltraCache-Delivery-Phase')
                if phase == 'reuse-finalize':
                    signed = json.loads(base64.b64decode(headers['X-UltraCache-Delivery-Reuse-Context']))
                    old, visitor, owning = prepared[signed['requestId']]
                    finalizers.append(signed)
                    test.assertIsNone(headers.get('Cookie'))
                    test.assertIsNone(headers.get('X-UltraCache-Mutation-Context'))
                    tag = hashlib.sha256(('mock-owner-'+visitor).encode()).hexdigest()
                    before = test.call(holder['get'], 'private-authority-context', tag=tag)
                    current = test.call(holder['get'], 'private-generation-publish', before, tag=tag,
                        extra={'X-UltraCache-Private-Generation': hashlib.sha256(('mock-state-'+visitor).encode()).hexdigest()})
                    if pending:
                        test.call(holder['get'], 'private-mutation-begin', current, tag=tag,
                            extra={'X-UltraCache-Private-Transaction':'9'*64})
                    c = dict(signed['context'], scopeRevision=current['scopeRevision'])
                    deadline = int(time.time())+30
                    admitted = []
                    for declaration_row in recipe['fragments']:
                        row = next(r for r in old['renderedFragments'] if r['url'] == declaration_row['url'])
                        admitted.append(dict(descriptor=declaration_row['descriptor'], url=row['url'],
                            cache=row['cache'], bodyValidUntil=deadline,
                            identity=dict(identityState='personal', identityInputs=INPUTS, identityBinding=input_mac(c, visitor),
                                          owner=tag, tags=[tag], validUntil=deadline+1),
                            authority=[dict(tag=tag, revision=current['contentRevision'], generation=current['generation'])],
                            bodySha256='0'*64 if corrupt else hashlib.sha256(row['html'].encode()).hexdigest(),
                            byteLength=len(row['html'].encode())+int(wrong_length)))
                    leaf_context = dict(c, representation=owning['representation'])
                    leaf = dict(version=1, context=leaf_context, recipe=recipe,
                        admission=dict(binding=page_mac(leaf_context, recipe, visitor) if projected else signed['binding'],
                            validUntil=deadline, fragments=admitted))
                    value = dict(schemaVersion=1, requestId=signed['deliveryRequestId'], originalUrl=path,
                        sourceBodyAdmission=dict(version=1, context=owning, reuse=leaf))
                    if projected:
                        proposal = old['sourceBodyAdmission']['projectionReuse']; fast = proposal['context']
                        combined = hashlib.sha256(b''.join(lp(x) for x in ('ultracache-source-combined-finalizer-v1',
                            owning['representation'], fast['representation'], proposal['planDigest']))).hexdigest()
                        test.assertEqual(signed['context']['representation'], combined)
                        test.assertEqual(signed['binding'], page_mac(c, recipe, visitor))
                        proof = b''.join(lp(x) for x in ('ultracache-private-finalize-context-v1', 'GET', path,
                            signed['requestId'], signed['challenge'], signed['deliveryRequestId']))
                        proof += b''.join(lp(signed['context'][k]) for k in ('siteId','canonicalHost','scope','epoch','incarnation',
                            'scopeRevision','nativePolicy','wordpressPolicy','reusePolicy','publicationDigest','representation','recipeDigest'))
                        proof += lp(signed['binding']) + lp(signed['inputEvidence'])
                        test.assertEqual(signed['proof'], hmac.new(KEY, proof, 'sha256').hexdigest())
                        full = None
                        if proposal['eligible'] or upgrade:
                            full = copy.deepcopy(leaf); full['context']['representation'] = fast['representation']
                            full['admission'].update(binding=page_mac(full['context'], recipe, visitor),
                                validUntil=min(deadline-5, proposal['cookieWork']['validUntil'] if proposal['cookieWork'] else deadline-5),
                                cookieWork=proposal['cookieWork'] or dict(state='none', validUntil=deadline))
                            test.assertEqual(len({signed['binding'], leaf['admission']['binding'], full['admission']['binding']}), 3)
                        value['sourceBodyAdmission'] = dict(version=2, context=owning, projectionContext=fast,
                            planDigest=proposal['planDigest'], body=leaf, projection=full)
                    return json.dumps(value), [('Content-Type','application/vnd.ultracache.reuse+json'),
                        ('Cache-Control','private, no-store'), ('X-UltraCache-Delivery-Reuse-Outcome','finalized'),
                        ('X-UltraCache-Delivery-Reuse-Fresh-Remaining','30')]
                raw, fields = super().__call__(path, headers)
                if phase != 'prepare': return raw, fields
                response = test.frame(holder['get'], headers)
                test.assertEqual(response[0], 200, response)
                context = json.loads(response[2])
                test.assertEqual(context.get('sourceBodyAdmissionVersion'), 1, context)
                owning = context['sourceBodyAdmissionContext']
                base = context['sourceBodyAdmissionBaseRepresentation']
                test.assertRegex(base, '^[0-9a-f]{64}$')
                frame = b''.join(lp(v) for v in ('ultracache-source-body-admission-v1',
                    'complete-private-script-source-v1', JS_POLICY, owning['publicSourceContext'], base))
                test.assertEqual(hashlib.sha256(frame).hexdigest(), owning['representation'])
                value = json.loads(raw)
                visitor = headers['X-Test-Visitor']
                tag = hashlib.sha256(('mock-owner-'+visitor).encode()).hexdigest()
                for declaration_row in recipe['fragments']:
                    row = next(r for r in value['renderedFragments'] if r['url'] == declaration_row['url'])
                    suffix = '|'+row['url'] if projected else ''
                    key = hashlib.sha256(('complete-source|'+JS_POLICY+'|'+visitor+suffix).encode()).hexdigest()
                    hit = exchange(holder['get'], 'UC-PRIVATE-GET', row['url'], key, 'A'*32)
                    lookups.append((visitor, row['url'], hit[0]) if projected else (visitor, hit[0]))
                    if hit[0] == 200:
                        test.assertEqual(cookies(hit[1]), [])
                        row['html'] = hit[2]
                    else:
                        test.assertEqual(hit[0], 404, hit)
                        renders.append((visitor,row['url']) if projected else visitor)
                        if empty and row['url'] == PRIVATE: row['html'] = ''
                    row['cache'] = dict(key=key, ttl=60, tags='uc-owner-'+tag)
                value['scriptSourceFormat'] = 'complete-private-script-source-v1'
                value['scriptProjection'] = projection_for(context['sourceFrame'], value['renderedFragments'])
                signed = json.loads(base64.b64decode(headers['X-UltraCache-Mutation-Context']))
                value['sourceBodyAdmission'] = dict(version=1, context=owning,
                    candidate=dict(version=1, requestId=signed['requestId'], challenge=signed['challenge'],
                                   recipe=recipe, inputEvidence=input_mac(context, visitor)))
                if projected:
                    test.assertEqual(context.get('projectionReuseVersion'), 1, context)
                    fast = context['projectionReuseContext']; test.assertEqual(len(fast), 8)
                    test.assertEqual(fast['baseRepresentation'], base)
                    expected = hashlib.sha256(b''.join(lp(x) for x in ('ultracache-projected-representation-v1',
                        'complete-private-script-source-v1', JS_POLICY, fast['publicSemanticContext'], base))).hexdigest()
                    test.assertEqual(fast['representation'], expected)
                    value['sourceBodyAdmission']['version'] = 2
                    value['sourceBodyAdmission']['projectionReuse'] = dict(version=1, context=fast,
                        planDigest='0'*64 if wrong_plan else value['scriptProjection']['planDigest'],
                        inputBinding=page_mac(dict(context, representation=fast['representation']), recipe, visitor),
                        eligible=closure, cookieWork=dict(state='none', validUntil=int(time.time())+30) if closure else None)
                prepared[signed['requestId']] = copy.deepcopy(value), visitor, owning
                if changed_html_headers: fields.append(('X-Test-Prepare-Observed','1'))
                if late_cookie or not projected or not closure: fields.append(('Set-Cookie','per-prepare='+visitor+'; Path=/; HttpOnly'))
                return json.dumps(value), fields

        app = Producer(lambda h, raw: None)
        def transform(vcl):
            if not changed_html_headers: return vcl
            needle = 'sub scp_deliver {'
            self.assertIn(needle,vcl)
            return vcl.replace(needle,needle+'''
    if (resp.http.X-Test-Prepare-Observed == "1") {
        set req.http.X-Test-Prepare-Observed = "1";
        unset resp.http.X-Test-Prepare-Observed;
    }
    if (req.url == "/source-root" && req.http.X-Test-Prepare-Observed == "1") {
        set resp.http.Content-Security-Policy = "script-src 'nonce-current-response'";
    }
''',1)
        with self.observed(app, daemon_parameters=('vsl_mask=+Debug',), management=bool(invalidate), transform=transform) as get:
            holder['get'] = get
            self.declare(get, fragment_caching=True)
            extra = dict(self.declaration_headers, **{'X-UltraCache-Public-Selection-JavaScript-Policy':'1.'+JS_POLICY})
            self.assertEqual(control(get, enabled=True, names='', extra=extra)[0], 200)
            self.assertEqual(get('/source-root')[0], 200)
            invalid = corrupt or wrong_length or wrong_plan or upgrade
            retained_replay = projected and closure and not late_cookie and not invalid and not pending and not changed_html_headers
            visits = ('A',) if pending else ('A', 'A') if invalid else ('A', 'B', 'A')
            if full_replay: visits = ('A','A','B','B')
            if invalidate: visits = ('A','A','A')
            seen = set()
            for visit_index, visitor in enumerate(visits):
                if invalidate and visit_index == 1:
                    expression = 'req.url == '+PRIVATE if invalidate == 'original' else 'obj.http.X-SCP-Projection-Object == artifact-v1'
                    get.adm('ban',expression)
                if compressed:
                    client = http.client.HTTPConnection(*get.endpoint, timeout=None)
                    try:
                        headers = dict(get.request_headers, Cookie='actual_session='+visitor,
                                       **{'X-Test-Visitor':visitor, 'Accept-Encoding':'gzip'})
                        client.request('GET', '/source-root', headers=headers)
                        response = client.getresponse(); fields = response.getheaders(); encoded = response.read()
                        self.assertEqual(dict(fields).get('Content-Encoding'), 'gzip')
                        self.assertEqual(int(dict(fields)['Content-Length']), len(encoded))
                        result = response.status, fields, gzip.decompress(encoded).decode()
                    finally: client.close()
                else:
                    result = get('/source-root', 'actual_session='+visitor, extra={'X-Test-Visitor':visitor})
                output = os.environ.get('OWNED_ASSESSMENT_OUTPUT')
                if output:
                    Path(output, self._testMethodName+'.producer.json').write_text(json.dumps(
                        dict(prepared=prepared, lookups=lookups, renders=renders, finalizers=finalizers, result=result), indent=2))
                self.assertEqual(result[0], 200, result)
                if projected:
                    expected = 'HIT' if retained_replay and visitor in seen else 'FILL'
                    if invalidate and visit_index == 1: expected = 'FILL'
                    self.assertEqual(dict(result[1]).get('X-UltraCache-Private-Cache'), expected)
                seen.add(visitor)
                if empty:
                    self.assertEqual(result[2], '<html>parent[][][<b>nonce:'+visitor+'</b>!!]actual-public-child</html>')
                else:
                    self.assertIn('[<b>private:'+visitor+'</b>!!]', result[2])
                    self.assertIn('[private:'+visitor+'][nonce:'+visitor+']', result[2])
                self.assertEqual(cookies(result[1]).count('per-prepare='+visitor+'; Path=/; HttpOnly'), int(late_cookie or not projected or not closure))
                if changed_html_headers: self.assertEqual(dict(result[1]).get('Content-Security-Policy'),"script-src 'nonce-current-response'")
            prepare_count = len(set(visits)) if retained_replay else len(visits)
            if invalidate: prepare_count = 2
            self.assertEqual(len(finalizers), 0 if wrong_plan else prepare_count)
            if projected:
                expected_visits = [('A',404),('A',404)] if invalid else [('A',404),('B',404),('A',200)]
                if full_replay:
                    expected_visits = [('A',404),('B',404)] if closure else [('A',404),('A',200),('B',404),('B',200)]
                elif retained_replay: expected_visits = [('A',404),('B',404)]
                expected_lookups = [(visitor,row['url'],status) for visitor,status in expected_visits for row in recipe['fragments']]
                if invalidate:
                    expected_lookups = [('A',row['url'],404) for row in recipe['fragments']]
                    expected_lookups += [('A',row['url'],404 if invalidate == 'original' and row['url'] == PRIVATE else 200) for row in recipe['fragments']]
                self.assertEqual(lookups, expected_lookups)
                self.assertEqual(renders, [(visitor,url) for visitor,url,status in expected_lookups if status==404])
                contexts = [item[0]['sourceBodyAdmission']['projectionReuse']['context']['publicSemanticContext'] for item in prepared.values()]
                self.assertEqual(len(set(contexts)), 1, 'Same acquired public meaning must not inherit request-local generations.')
                self.assertEqual(len({item[2]['publicSourceContext'] for item in prepared.values()}), prepare_count,
                    'Stable meaning must not replace the real current native frame lease.')
                trace = subprocess.check_output(['varnishlog','-n',str(get.instance),'-d','-g','raw','-i','Debug'], text=True)
                expected_full = None if wrong_plan or upgrade else (
                    'validated-pending' if not late_cookie and not changed_html_headers else 'validated-unused') if closure else 'absent'
                if retained_replay:
                    # A legacy/full-page HIT header cannot qualify this case.
                    # These must originate at actual native typed object commit,
                    # HSH materialization and final retained-proof delivery.
                    self.assertEqual(trace.count('uc-projection artifact=committed'),prepare_count,trace)
                    self.assertEqual(trace.count('uc-projection artifact=materialized'),len(visits)-prepare_count,trace)
                    self.assertEqual(trace.count('uc-projection reuse=hit'),len(visits)-prepare_count,trace)
                    self.assertEqual(len(prepared),2,'Repeat HIT must not run a PHP prepare.')
                if expected_full:
                    self.assertEqual(trace.count('uc-source-projected full='+expected_full), prepare_count, trace)
                else: self.assertNotIn('uc-source-projected full=', trace)
                if full_replay and not closure:
                    self.assertNotIn('uc-projection artifact=committed',trace)
                    self.assertNotIn('uc-projection reuse=hit',trace)
                if artifact_capture:
                    self.assertEqual(trace.count('uc-projection artifact=captured'),prepare_count if closure and not late_cookie and not changed_html_headers else 0,trace)
                    self.assertEqual(trace.count('uc-projection grant=pending'),prepare_count if closure and not late_cookie and not changed_html_headers else 0,trace)
                    if not retained_replay: self.assertNotIn('uc-projection artifact=committed',trace)
            else:
                self.assertEqual(lookups, [('A',404)] if pending else [('A',404),('A',404)] if invalid else [('A',404),('B',404),('A',200)])
                self.assertEqual(renders, ['A'] if pending else ['A','A'] if invalid else ['A','B'])
            self.assertEqual(len(app.public_calls), len(visits), 'Each real public occurrence runs once per fresh source')
            if pending:
                key = hashlib.sha256(('complete-source|'+JS_POLICY+'|A').encode()).hexdigest()
                self.assertEqual(exchange(get, 'UC-PRIVATE-GET', PRIVATE, key, 'A'*32)[0], 404)

    def test_complete_source_subset_is_stored_in_native_owner_and_reused_without_provider(self):
        self.exercise()

    def test_wrong_original_body_hash_declines_only_admission_and_keeps_projected_response(self):
        self.exercise(corrupt=True)

    def test_active_writer_prevents_native_body_storage_without_repeating_provider(self):
        self.exercise(pending=True)

    def test_native_gzip_survives_body_fills_and_reuses_original_private_source(self):
        self.exercise(compressed=True)

    def test_genuine_empty_original_body_is_cached_without_fabricated_output(self):
        self.exercise(empty=True)

    def test_wrong_original_byte_length_declines_cache_without_changing_original_response(self):
        self.exercise(wrong_length=True)

    def test_native_v2_actual_semantic_tuple_combined_proof_and_only_original_body_reuse(self):
        self.exercise(projected=True)

    def test_native_v2_false_full_closure_preserves_original_bodies_and_real_issuer(self):
        self.exercise(projected=True, closure=False)

    def test_native_v2_wrong_actual_plan_declines_only_admission_without_refetch(self):
        self.exercise(projected=True, wrong_plan=True)

    def test_native_v2_false_proposal_cannot_gain_full_authority_from_finalizer(self):
        self.exercise(projected=True, closure=False, upgrade=True)

    def test_native_typed_artifact_first_fill_then_retained_hit_for_two_real_owners(self):
        self.exercise(projected=True,full_replay=True)

    def test_native_open_cookie_work_keeps_prepare_and_body_reuse_without_artifact(self):
        self.exercise(projected=True,closure=False,full_replay=True)

    def test_native_typed_artifact_capture_uses_actual_bound_original_root(self):
        self.exercise(projected=True,artifact_capture=True)

    def test_native_open_cookie_work_cannot_capture_or_hold_full_artifact(self):
        self.exercise(projected=True,closure=False,artifact_capture=True)

    def test_native_actual_prepare_issuer_withholds_only_optional_artifact(self):
        self.exercise(projected=True,artifact_capture=True,late_cookie=True)

    def test_native_missing_original_object_declines_hot_and_reuses_other_original_body(self):
        self.exercise(projected=True,invalidate='original')

    def test_native_missing_artifact_declines_hot_without_repeating_original_provider(self):
        self.exercise(projected=True,invalidate='artifact')

    def test_native_retained_artifact_keeps_genuine_empty_original_in_union(self):
        self.exercise(projected=True,full_replay=True,empty=True)

    def test_native_retained_artifact_uses_existing_native_gzip_encoding(self):
        self.exercise(projected=True,full_replay=True,compressed=True)

    def test_native_changed_effective_html_headers_withhold_artifact_without_changing_body_or_policy(self):
        self.exercise(projected=True,artifact_capture=True,changed_html_headers=True)
