"""Portable FULL-union/key vectors; no identity or native cache authority."""
import copy
import ctypes
import hashlib
import hmac
import struct
import unittest

from test_projected_reuse_wire import ProjectedReuseWire, ProjectedRecord, VECTOR
from test_reuse_cookie_inputs import CC, lp


@unittest.skipUnless(CC, 'C compiler required; skipping does not qualify behavior')
class ProjectionGrant(unittest.TestCase):
    setUpClass = classmethod(ProjectedReuseWire.setUpClass.__func__)
    tearDownClass = classmethod(ProjectedReuseWire.tearDownClass.__func__)
    parse = ProjectedReuseWire.parse

    def record(self):
        value = ProjectedReuseWire.record(self)
        for purpose in ('body','projection'):
            rows = value['sourceBodyAdmission'][purpose]['admission']['fragments']
            for i,row in enumerate(rows):
                row['cache']['key'] = str(6+i)*64
            rows[0]['identity']['tags'].append('2'*64)
            rows[0]['authority'].insert(0,dict(tag='2'*64,revision='8'*64,generation='9'*64))
            rows[1]['identity'].update(identityState='anonymous',owner=None,tags=[],
                identityInputs=dict(cookieNames=[],cookiePrefixes=[],phpMaxInputVars=1000))
            rows[1]['authority'] = []
        return value

    @staticmethod
    def frame(value):
        admission = value['sourceBodyAdmission']['projection']['admission']
        rows = sorted(admission['fragments'],key=lambda r:r['descriptor'])
        frame = lp('ultracache-projection-union-grant-v1')+struct.pack('!I',len(rows))
        for row in rows:
            identity = row['identity']
            frame += b''.join(lp(v) for v in (row['descriptor'],row['cache']['key'],row['cache']['tags'],row['bodySha256']))
            frame += struct.pack('!Q',row['byteLength'])
            frame += b''.join(lp(v) for v in (identity['identityState'],identity['owner'] or '',
                identity['identityBinding'],admission['binding']))
            authority = sorted(row['authority'],key=lambda a:a['tag'])
            frame += struct.pack('!I',len(authority))
            frame += b''.join(lp(a[k]) for a in authority for k in ('tag','revision','generation'))
        return frame

    def functions(self):
        self.assertTrue(hasattr(self.lib,'delivery_projection_union_digest'),
            'Artifact union provenance is not implemented; one provider cannot own the whole artifact.')
        self.assertTrue(hasattr(self.lib,'delivery_projection_artifact_key'))
        union = self.lib.delivery_projection_union_digest
        union.argtypes = [ctypes.c_void_p,ctypes.c_void_p]
        key = self.lib.delivery_projection_artifact_key
        key.argtypes = [ctypes.c_void_p,ctypes.c_void_p,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p]
        return union,key

    def compute(self,value,body=False,secret=bytes(range(32)),template='a'*64,artifact='b'*64):
        union,key = self.functions()
        record = self.parse(value,True)
        self.assertTrue(record,'Synthetic fixture must pass the unchanged v2/leaf grammar first.')
        digest = ctypes.create_string_buffer(65); result = ctypes.create_string_buffer(65)
        try:
            leaf = record.contents.body if body else record.contents.projection
            accepted = union(leaf,digest)
            if not accepted:
                self.assertEqual(digest.value,b'');return None
            self.assertEqual(key(secret,leaf,digest.value,template.encode(),artifact.encode(),result),1)
            return digest.value.decode(),result.value.decode()
        finally: self.lib.delivery_projected_reuse_record_free(record)

    def test_exact_all_descriptor_union_and_private_artifact_hmac_are_order_independent(self):
        value = self.record(); union = hashlib.sha256(self.frame(value)).hexdigest()
        leaf = value['sourceBodyAdmission']['projection']; c = leaf['context']
        fields = [c[k] for k in ('siteId','canonicalHost','scope','epoch','incarnation','scopeRevision',
            'nativePolicy','wordpressPolicy','reusePolicy','representation','recipeDigest')]
        fields += [leaf['admission']['binding'],union,'a'*64,'b'*64]
        keyframe = lp('ultracache-projection-artifact-object-v1')+b''.join(lp(v) for v in fields)
        expected = union,hmac.new(bytes(range(32)),keyframe,'sha256').hexdigest()
        self.assertEqual(self.compute(value),expected)
        reordered = copy.deepcopy(value)
        for purpose in ('body','projection'):
            rows = reordered['sourceBodyAdmission'][purpose]['admission']['fragments'];rows.reverse()
            for row in rows: row['authority'].reverse()
        self.assertEqual(self.compute(reordered),expected)
        # A new physical/public publication cannot change a proven equal-meaning
        # artifact key. Actual current source/semantic grants are separate gates.
        rebuilt = copy.deepcopy(value)
        rebuilt['sourceBodyAdmission']['context']['publicationDigest'] = '8'*64
        rebuilt['sourceBodyAdmission']['projectionContext']['publicationDigest'] = '8'*64
        for purpose in ('body','projection'):
            rebuilt['sourceBodyAdmission'][purpose]['context']['publicationDigest'] = '8'*64
        self.assertEqual(self.compute(rebuilt),expected)

    def test_every_original_identity_input_authority_and_artifact_dimension_is_bound(self):
        value = self.record(); expected = self.compute(value)
        for dimension in ('cache','body','identity','input','authority'):
            changed = copy.deepcopy(value)
            for purpose in ('body','projection'):
                row = changed['sourceBodyAdmission'][purpose]['admission']['fragments'][0]
                if dimension == 'cache': row['cache']['key'] = 'a'*64
                elif dimension == 'body': row['bodySha256'] = 'a'*64
                elif dimension == 'identity': row['identity']['identityBinding'] = 'a'*64
                elif dimension == 'input':
                    changed['sourceBodyAdmission'][purpose]['admission']['binding'] = ('a' if purpose=='body' else 'b')*64
                else: row['authority'][0]['revision'] = 'a'*64
            with self.subTest(dimension=dimension): self.assertNotEqual(self.compute(changed),expected)
        # Whole FULL already declares complete aggregate render inputs. The
        # actual producer does not emit per-row input declarations, and their
        # absence must not be reinterpreted as a missing/zero-input grant.
        missing = copy.deepcopy(value)
        for purpose in ('body','projection'):
            missing['sourceBodyAdmission'][purpose]['recipe'].pop('inputs')
        record = self.parse(missing,True)
        try: self.assertFalse(record,'Missing aggregate input declaration cannot parse as a FULL grant.')
        finally: self.lib.delivery_projected_reuse_record_free(record)
        self.assertIsNone(self.compute(value,body=True),'BODY has no closed cookie-work grant.')
        self.assertNotEqual(self.compute(value,template='c'*64),expected)
        self.assertNotEqual(self.compute(value,artifact='c'*64),expected)
        self.assertNotEqual(self.compute(value,secret=bytes(reversed(range(32)))),expected)
