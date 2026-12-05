"""Portable v2 codec parity; parsed metadata never supplies native authority."""
import copy
import ctypes
import hashlib
import hmac
import json
import unittest
from test_reuse_cookie_inputs import CC, ROOT, Context
import test_reuse_cookie_inputs as cookie_wire
from test_reuse_wire import Candidate, Finalize
import test_reuse_wire as legacy_wire
from test_source_body_wire import BodyContext

VECTOR = json.loads((ROOT / 'tests/fixtures/projected_reuse_context_draft_v1.json').read_text())


class FastContext(ctypes.Structure):
    _fields_ = [(name, ctypes.c_char * 65) for name in
                ('javascript_policy', 'semantic_context', 'publication', 'native_representation', 'representation')]


class ProjectedCandidate(ctypes.Structure):
    _fields_ = [('body', BodyContext), ('fast', FastContext), ('candidate', ctypes.POINTER(Candidate)),
                ('plan_digest', ctypes.c_char * 65), ('fast_binding', ctypes.c_char * 65),
                ('cookie_valid_until', ctypes.c_uint64), ('eligible', ctypes.c_uint)]


class ProjectedRecord(ctypes.Structure):
    _fields_ = [('body_context', BodyContext), ('fast_context', FastContext),
                ('plan_digest', ctypes.c_char * 65), ('body', ctypes.c_void_p), ('projection', ctypes.c_void_p)]


@unittest.skipUnless(CC, 'C compiler required; a skip is not qualification')
class ProjectedReuseWire(unittest.TestCase):
    inputs = cookie_wire.ReuseCookieInputs.inputs
    projection = cookie_wire.ReuseCookieInputs.projection
    binding = cookie_wire.ReuseCookieInputs.binding
    tearDownClass = classmethod(cookie_wire.ReuseCookieInputs.tearDownClass.__func__)

    @classmethod
    def setUpClass(cls):
        legacy_wire.ReuseWire.setUpClass.__func__(cls)
        for name in ('representation', 'combined'):
            getattr(cls.lib, 'delivery_projected_reuse_' + name).argtypes = [ctypes.c_char_p] * 3 + [ctypes.c_void_p]
        cls.lib.delivery_projected_reuse_context_parse.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(FastContext)]
        cls.lib.delivery_projected_reuse_candidate_parse.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(ctypes.POINTER(ProjectedCandidate))]
        cls.lib.delivery_projected_reuse_candidate_free.argtypes = [ctypes.POINTER(ProjectedCandidate)]
        cls.lib.delivery_projected_reuse_candidate_matches.argtypes = [ctypes.POINTER(ProjectedCandidate),
            ctypes.POINTER(BodyContext), ctypes.POINTER(FastContext)] + [ctypes.c_char_p] * 5
        cls.lib.delivery_projected_reuse_record_parse.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(ctypes.POINTER(ProjectedRecord))]
        cls.lib.delivery_projected_reuse_record_free.argtypes = [ctypes.POINTER(ProjectedRecord)]
        cls.lib.delivery_projected_reuse_record_matches.argtypes = [ctypes.POINTER(ProjectedRecord), ctypes.POINTER(ProjectedCandidate)] + [ctypes.c_char_p] * 3
        cls.lib.delivery_source_body_candidate_parse.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_void_p)]
        cls.lib.delivery_source_body_candidate_free.argtypes = [ctypes.c_void_p]
        cls.lib.delivery_source_body_record_parse.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(BodyContext), ctypes.POINTER(ctypes.c_void_p)]

    def proposal(self):
        v = VECTOR; m = v['finalizerContexts']['combined']['message']
        return dict(version=2, context=copy.deepcopy(v['bodyContext']),
            candidate=dict(version=1, requestId=m['requestId'], challenge=m['challenge'],
                recipe=copy.deepcopy(v['recipe']), inputEvidence=m['inputEvidence']),
            projectionReuse=dict(version=1, context=copy.deepcopy(v['fastContext']), planDigest=v['planDigest'],
                inputBinding=v['bindings']['fast'], eligible=True, cookieWork=dict(state='none', validUntil=2000000040)))

    def parse(self, value, record=False):
        raw = json.dumps(value, separators=(',', ':')).encode() if isinstance(value, dict) else value
        out = ctypes.POINTER(ProjectedRecord if record else ProjectedCandidate)()
        fn = self.lib.delivery_projected_reuse_record_parse if record else self.lib.delivery_projected_reuse_candidate_parse
        self.assertEqual(bool(fn(raw, len(raw), ctypes.byref(out))), bool(out))
        return out

    def accepted(self, value, record=False):
        out = self.parse(value, record)
        try: return bool(out)
        finally:
            (self.lib.delivery_projected_reuse_record_free if record else self.lib.delivery_projected_reuse_candidate_free)(out)

    def test_pinned_context_input_macs_proofs_and_closed_candidate(self):
        v = VECTOR; out = ctypes.create_string_buffer(65)
        for purpose, args in (('fast', [v['fastContext'][k] for k in ('javascriptPolicy', 'publicSemanticContext', 'baseRepresentation')]),
                              ('combined', [v['bodyContext']['representation'], v['fastContext']['representation'], v['planDigest']])):
            fn = self.lib.delivery_projected_reuse_representation if purpose == 'fast' else self.lib.delivery_projected_reuse_combined
            self.assertEqual(fn(*(a.encode() for a in args), out), 1)
            self.assertEqual(out.value.decode(), hashlib.sha256(bytes.fromhex(v['representationFrames'][purpose])).hexdigest())
            self.assertEqual(fn(b'not-a-digest', *(a.encode() for a in args[1:]), out), 0)
        result, frame = self.projection(v['recipe']['inputs'], v['cookieHeader'])
        self.assertEqual(result, 1); self.assertEqual(frame.hex(), v['inputFrameHex'])
        secret = v['syntheticSecret'].encode(); key = hmac.digest(secret, b'ultracache-delivery-reuse-key-v1', 'sha256')
        for purpose in ('body', 'fast', 'combined'):
            context = copy.deepcopy(v['finalizerContexts']['combined']['message']['context'])
            context['representation'] = (v['bodyContext']['representation'] if purpose == 'body' else
                v['fastContext']['representation'] if purpose == 'fast' else context['representation'])
            self.assertEqual(self.binding(context, frame, secret), v['bindings'][purpose])
            self.assertEqual(hmac.new(key, bytes.fromhex(v['bindingFrames'][purpose]), 'sha256').hexdigest(), v['bindings'][purpose])
        self.assertEqual(len(set(v['bindings'].values())), 3)
        for vector in v['finalizerContexts'].values():
            m = vector['message']; c = m['context']
            page = Context(*(c[k].encode() for k in ('siteId', 'canonicalHost', 'scope', 'epoch', 'nativePolicy',
                'wordpressPolicy', 'reusePolicy', 'publicationDigest', 'representation', 'recipeDigest')))
            final = Finalize(page, *(m[k].encode() if k in m else c[k].encode() for k in
                ('incarnation', 'scopeRevision', 'requestId', 'challenge', 'deliveryRequestId', 'binding', 'inputEvidence')))
            self.assertEqual(self.lib.delivery_reuse_finalize_proof(key, b'GET', v['originalUrl'].encode(), ctypes.byref(final), out), 1)
            self.assertEqual(out.value.decode(), m['proof'])
            header = ctypes.c_void_p()
            self.assertEqual(self.lib.delivery_reuse_finalize_header(key, b'GET', v['originalUrl'].encode(), ctypes.byref(final), ctypes.byref(header)), 1)
            encoded = ctypes.string_at(header)
            try: self.assertEqual(encoded.decode(), vector['headerBase64'])
            finally: self.lib.delivery_reuse_frame_free(header, len(encoded) + 1)
        good = self.proposal(); parsed = self.parse(good)
        try:
            self.assertTrue(parsed)
            fields = (v['planDigest'], v['bindings']['fast'], good['candidate']['requestId'],
                good['candidate']['challenge'], v['recipe']['digest'])
            self.assertEqual(self.lib.delivery_projected_reuse_candidate_matches(parsed, ctypes.byref(parsed.contents.body),
                ctypes.byref(parsed.contents.fast), *(x.encode() for x in fields)), 1)
            for i in range(len(fields)):
                changed = list(fields); changed[i] = 'd' * 64
                self.assertEqual(self.lib.delivery_projected_reuse_candidate_matches(parsed, ctypes.byref(parsed.contents.body),
                    ctypes.byref(parsed.contents.fast), *(x.encode() for x in changed)), 0)
        finally: self.lib.delivery_projected_reuse_candidate_free(parsed)
        refused = copy.deepcopy(good); refused['projectionReuse'].update(eligible=False, cookieWork=None)
        self.assertTrue(self.accepted(refused))
        paths = ((), ('context',), ('candidate',), ('projectionReuse',), ('projectionReuse', 'context'), ('projectionReuse', 'cookieWork'))
        for path in paths:
            for remove in (False, True):
                bad = copy.deepcopy(good); node = bad
                for k in path: node = node[k]
                if remove: del node[next(iter(node))]
                else: node['extra'] = 1
                self.assertFalse(self.accepted(bad), (path, remove))
        for key in ('eligible', 'cookieWork'):
            bad = copy.deepcopy(good); bad['projectionReuse'][key] = False if key == 'eligible' else None
            self.assertFalse(self.accepted(bad), key)
        for key in ('publicSemanticContext', 'baseRepresentation', 'javascriptPolicy', 'publicationDigest'):
            bad = copy.deepcopy(good); bad['projectionReuse']['context'][key] = '0' * 64
            self.assertFalse(self.accepted(bad), key)
        raw = json.dumps(good, separators=(',', ':')).encode()
        for needle in (b'"version":2', b'"eligible":true', b'"planDigest":"' + v['planDigest'].encode() + b'"'):
            self.assertFalse(self.accepted(raw.replace(needle, needle + b',' + needle, 1)))
        # Existing v1 body entry cannot reinterpret a v2 wrapper.
        old = ctypes.c_void_p()
        self.assertEqual(self.lib.delivery_source_body_candidate_parse(raw, len(raw), ctypes.byref(old)), 0)
        self.lib.delivery_source_body_candidate_free(old)

    def record(self):
        v = VECTOR; base = copy.deepcopy(v['finalizerContexts']['body']['message']['context'])
        fragments = []
        for i, row in enumerate(v['recipe']['fragments']):
            body = b'original-body' if i == 0 else b''
            fragments.append(dict(descriptor=row['descriptor'], url=row['url'], cache=dict(key='e'*64, ttl=90, tags='owner'),
                bodyValidUntil=2000000100, bodySha256=hashlib.sha256(body).hexdigest(), byteLength=len(body),
                identity=dict(identityState='personal', identityInputs=v['recipe']['inputs'], identityBinding='f'*64,
                    owner='1'*64, tags=['1'*64], validUntil=2000000090),
                authority=[dict(tag='1'*64, revision='3'*64, generation='4'*64)]))
        body = dict(version=1, context=base, recipe=copy.deepcopy(v['recipe']), admission=dict(binding=v['bindings']['body'],
            validUntil=2000000080, fragments=fragments))
        full = copy.deepcopy(body); full['context']['representation'] = v['fastContext']['representation']
        full['admission'].update(binding=v['bindings']['fast'], validUntil=2000000030, cookieWork=dict(state='none', validUntil=2000000040))
        return dict(schemaVersion=1, requestId='123', originalUrl=v['originalUrl'], sourceBodyAdmission=dict(version=2,
            context=copy.deepcopy(v['bodyContext']), projectionContext=copy.deepcopy(v['fastContext']), planDigest=v['planDigest'], body=body, projection=full))

    def test_separate_leaf_purposes_false_closure_and_exact_legacy_controls(self):
        v = VECTOR; good = self.record(); parsed = self.parse(good, True); candidate = self.parse(self.proposal())
        try:
            self.assertTrue(parsed); self.assertTrue(parsed.contents.body); self.assertTrue(parsed.contents.projection)
            args = (parsed, candidate, v['bindings']['body'].encode(), b'123', v['originalUrl'].encode())
            self.assertEqual(self.lib.delivery_projected_reuse_record_matches(*args), 1)
            candidate.contents.eligible = 0
            self.assertEqual(self.lib.delivery_projected_reuse_record_matches(*args), 0)
            null_full = copy.deepcopy(good); null_full['sourceBodyAdmission']['projection'] = None
            declined = self.parse(null_full, True)
            try:
                self.assertTrue(declined); self.assertFalse(declined.contents.projection)
                self.assertEqual(self.lib.delivery_projected_reuse_record_matches(declined, *args[1:]), 1)
            finally: self.lib.delivery_projected_reuse_record_free(declined)
        finally:
            self.lib.delivery_projected_reuse_record_free(parsed); self.lib.delivery_projected_reuse_candidate_free(candidate)
        paths = ((), ('sourceBodyAdmission',), ('sourceBodyAdmission', 'projectionContext'), ('sourceBodyAdmission', 'body'),
            ('sourceBodyAdmission', 'projection'), ('sourceBodyAdmission', 'projection', 'admission'),
            ('sourceBodyAdmission', 'projection', 'admission', 'cookieWork'), ('sourceBodyAdmission', 'projection', 'admission', 'fragments', 0))
        for path in paths:
            for remove in (False, True):
                bad = copy.deepcopy(good); node = bad
                for k in path: node = node[k]
                if remove: del node[next(iter(node))]
                else: node['extra'] = False
                self.assertFalse(self.accepted(bad, True), (path, remove))
        for key in ('bodySha256', 'byteLength'):
            for leaf in ('body', 'projection'):
                bad = copy.deepcopy(good); del bad['sourceBodyAdmission'][leaf]['admission']['fragments'][0][key]
                self.assertFalse(self.accepted(bad, True), (leaf, key))
        for leaf in ('body', 'projection'):
            bad = copy.deepcopy(good)
            if leaf == 'body': bad['sourceBodyAdmission'][leaf]['admission']['cookieWork'] = dict(state='none', validUntil=2000000040)
            else: del bad['sourceBodyAdmission'][leaf]['admission']['cookieWork']
            self.assertFalse(self.accepted(bad, True), leaf)
        bad = copy.deepcopy(good); bad['sourceBodyAdmission']['projection']['context']['incarnation'] = '0'*64
        self.assertFalse(self.accepted(bad, True))
        bad = copy.deepcopy(good); bad['sourceBodyAdmission']['projection']['admission']['fragments'][0]['bodySha256'] = '0'*64
        self.assertFalse(self.accepted(bad, True))
        bad = copy.deepcopy(good); bad['sourceBodyAdmission']['projection']['admission']['validUntil'] = 2000000041
        self.assertFalse(self.accepted(bad, True))
        raw = json.dumps(good, separators=(',', ':')).encode()
        for token in (b'"version":2', b'"planDigest":"'+v['planDigest'].encode()+b'"'):
            self.assertFalse(self.accepted(raw.replace(token, token+b','+token, 1), True))
        # Both published parsers keep their exact original purpose/field rules.
        v1 = copy.deepcopy(good); v1['sourceBodyAdmission'] = dict(version=1, context=v1['sourceBodyAdmission']['context'], reuse=v1['sourceBodyAdmission']['body'])
        def old_parse(value, body=False):
            wire = json.dumps(value).encode(); out = ctypes.c_void_p(); context = BodyContext()
            result = (self.lib.delivery_source_body_record_parse(wire, len(wire), ctypes.byref(context), ctypes.byref(out)) if body
                else self.lib.delivery_reuse_record_parse(wire, len(wire), ctypes.byref(out)))
            self.lib.delivery_reuse_record_free(out); return result
        self.assertEqual(old_parse(v1, True), 1)
        self.assertEqual(old_parse(good, True), 0)
        self.assertEqual(old_parse(good), 0)
        legacy = legacy_wire.ReuseWire.metadata(self)
        self.assertEqual(old_parse(legacy), 1)
        self.assertFalse(self.accepted(legacy, True))
        legacy['reuse']['admission']['fragments'][0].update(bodySha256='a'*64, byteLength=1)
        self.assertEqual(old_parse(legacy), 0)
