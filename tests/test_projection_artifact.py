"""Portable typed artifact collection, never native replay/admission authority."""
import base64
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from test_script_projection import canonical, lp

ROOT = Path(__file__).resolve().parents[1]
CC = shutil.which('cc') or shutil.which('gcc')
FORMAT = 'complete-private-script-source-v1'
H = lambda value: hashlib.sha256(value).hexdigest()


class Reference(ctypes.Structure):
    _fields_ = [('unit', ctypes.c_char_p), ('occurrence', ctypes.c_char_p)]


class Artifact(ctypes.Structure):
    _fields_ = [('template_bytes', ctypes.c_void_p), ('template_length', ctypes.c_size_t),
        ('body', ctypes.c_void_p), ('length', ctypes.c_size_t),
        ('template_digest', ctypes.c_char*65), ('sha256', ctypes.c_char*65)]


@unittest.skipUnless(CC, 'C compiler required; skipping does not qualify behavior')
class ProjectionArtifact(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(prefix='uc-artifact-')
        library = Path(cls.folder.name)/('artifact.dll' if os.name == 'nt' else 'artifact.so')
        flags = [CC,'-std=c99','-Wall','-Wextra','-Werror','-O2','-shared']
        if os.name != 'nt': flags.append('-fPIC')
        result = subprocess.run(flags+[str(ROOT/'shared/native/delivery_envelope.c'),
            str(ROOT/'shared/native/delivery_copy_program.c'),'-o',str(library),'-lz'], capture_output=True,text=True)
        if result.returncode: raise AssertionError(result.stdout+result.stderr)
        cls.lib = ctypes.CDLL(str(library))
        cls.lib.delivery_copy_new.argtypes = [ctypes.c_char_p,ctypes.c_char_p]
        cls.lib.delivery_copy_new.restype = ctypes.c_void_p
        cls.lib.delivery_copy_unit_add.argtypes = [ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint,
            ctypes.c_void_p,ctypes.c_size_t,ctypes.c_char_p,ctypes.c_char_p,ctypes.POINTER(ctypes.c_size_t)]
        cls.lib.delivery_copy_append.argtypes = [ctypes.c_void_p,ctypes.c_size_t,ctypes.c_size_t,ctypes.c_size_t,ctypes.c_char_p]
        cls.lib.delivery_copy_seal.argtypes = [ctypes.c_void_p]
        cls.lib.delivery_copy_free.argtypes = [ctypes.c_void_p]
        cls.lib.delivery_script_projection_parse.argtypes = [ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_void_p)]
        cls.lib.delivery_script_projection_free.argtypes = [ctypes.c_void_p]

    @classmethod
    def tearDownClass(cls):
        if os.name == 'nt':
            import _ctypes
            _ctypes.FreeLibrary(cls.lib._handle); cls.lib = None
        cls.folder.cleanup()

    def collector(self):
        self.assertTrue(hasattr(self.lib,'delivery_projection_artifact_collect'),
            'The native typed artifact collector is missing; a FULL leaf alone cannot retain a plan.')
        call = self.lib.delivery_projection_artifact_collect
        call.argtypes = [ctypes.c_void_p,ctypes.c_void_p,ctypes.POINTER(Reference),ctypes.c_size_t,
            ctypes.c_void_p,ctypes.c_char_p,ctypes.POINTER(ctypes.POINTER(Artifact))]
        self.lib.delivery_projection_artifact_free.argtypes = [ctypes.POINTER(Artifact)]
        return call

    def fixture(self, rename=False, omitted=b'omittedA', bad=None, empty=False, public_only=False):
        originals = [b'public-HIDDEN',b'ownerA',b'',omitted]
        refs = [('root','root-occ'),('private','private-occ'),('empty','empty-occ'),('omitted','omitted-occ')]
        if rename: refs = [('new-'+u,'new-'+o) for u,o in refs]
        generations = [H(('new-' if rename else 'old-').encode()+str(i).encode()) for i in range(4)]
        bodies = {'one':b'<b>ownerA</b>','two':b'<i>ownerA</i>'}
        names = {'one':'z-derived' if rename else 'a-derived','two':'a-derived' if rename else 'z-derived'}
        ordered = sorted(bodies, key=lambda x:names[x])

        def span(unit, offset=0, length=None):
            body = originals[unit]; length = len(body)-offset if length is None else length
            return dict(unit=refs[unit][0],occurrence=refs[unit][1],generation=generations[unit],
                scope='private' if unit else 'public',offset=offset,length=length,
                bodySha256=H(body),sha256=H(body[offset:offset+length]))
        derived = []
        for name in ordered:
            origin = [span(1)]
            if bad == 'noncontiguous': origin = [span(0,0,3),span(1)]
            derived.append(dict(unit=names[name],scope='private',generation=H(bodies[name]),
                bodySha256=H(bodies[name]),byteLength=len(bodies[name]),
                bodyBase64=base64.b64encode(bodies[name]).decode(),
                origin=dict(sha256=H(b''.join(originals[0 if s['scope']=='public' else 1][s['offset']:s['offset']+s['length']] for s in origin)),spans=origin)))
        def transformed(name):
            b = bodies[name]
            return dict(unit=names[name],occurrence=names[name],generation=H(b),scope='private',
                offset=0,length=len(b),bodySha256=H(b),sha256=H(b))
        public = span(0,7,6) if bad == 'hidden' else span(0,0,7)
        segments = [transformed('two'),public,transformed('one')]
        if bad == 'unused': segments = segments[:-1]
        output = bodies['two']+originals[0][public['offset']:public['offset']+public['length']]
        if bad != 'unused': output += bodies['one']
        if empty or public_only:
            derived = []; ordered = []
            segments = [] if empty else [span(0,0,7)]
            output = b'' if empty else b'public-'
        plan = dict(version=1,frameId=('d' if rename else 'a')*64,
            publicSourceContext=('e' if rename else 'b')*64,entryMode='initial-document',
            javascriptPolicy='c'*64,applicationScope='/',manifestIdentity='f'*64,
            sourceSha256=H(b'public-'+originals[1]+originals[3]),sha256=H(output),
            segments=segments,derivedUnits=derived)
        if bad == 'source-hash': plan['sourceSha256'] = '8'*64
        if bad == 'final-hash': plan['sha256'] = '8'*64
        if bad == 'policy': plan['javascriptPolicy'] = '8'*64
        plan['planDigest'] = H(canonical(plan))
        return originals,refs,generations,ordered,bodies,names,plan

    def collect(self, **kwargs):
        call = self.collector()
        originals,refs,generations,ordered,bodies,names,plan = self.fixture(**kwargs)
        original = self.lib.delivery_copy_new(plan['publicSourceContext'].encode(),b'c'*64)
        projected = self.lib.delivery_copy_new(plan['publicSourceContext'].encode(),b'c'*64)
        projection = ctypes.c_void_p(); result = ctypes.POINTER(Artifact)()
        try:
            def add(program, body, i, generation):
                index = ctypes.c_size_t()
                self.assertEqual(self.lib.delivery_copy_unit_add(program,i,int(i != 0),body,len(body),
                    generation.encode(),b'f'*64,ctypes.byref(index)),1)
                self.assertEqual(index.value,i)
            def append(program, i, offset, length, body):
                self.assertEqual(self.lib.delivery_copy_append(program,i,offset,length,H(body[offset:offset+length]).encode()),1)
            for i,body in enumerate(originals):
                add(original,body,i,generations[i]);add(projected,body,i,generations[i])
                append(original,i,0,7 if i == 0 else len(body),body)
            for j,name in enumerate(ordered): add(projected,bodies[name],4+j,H(bodies[name]))
            for s in plan['segments']:
                unit = next((i for i,(u,_) in enumerate(refs) if u==s['unit']),None)
                if unit is None: unit = 4+ordered.index(next(name for name in names if names[name]==s['unit']))
                body = originals[unit] if unit < 4 else bodies[ordered[unit-4]]
                append(projected,unit,s['offset'],s['length'],body)
            self.assertEqual(self.lib.delivery_copy_seal(original),1)
            self.assertEqual(self.lib.delivery_copy_seal(projected),1)
            raw = json.dumps(plan).encode()
            parsed = self.lib.delivery_script_projection_parse(raw,len(raw),ctypes.byref(projection))
            if kwargs.get('bad') == 'unused' and not parsed:
                # The existing strict plan grammar already refuses an unused
                # derived row. It never reaches the typed collector.
                self.assertFalse(projection);return None
            self.assertEqual(parsed,1)
            reference = (Reference*len(refs))(*[Reference(u.encode(),o.encode()) for u,o in refs])
            if kwargs.get('bad') == 'duplicate': reference[1] = reference[0]
            accepted = call(original,projected,reference,len(refs),projection,b'9'*64,ctypes.byref(result))
            if not accepted:
                self.assertFalse(result);return None
            artifact = result.contents
            return dict(template=ctypes.string_at(artifact.template_bytes,artifact.template_length),
                body=ctypes.string_at(artifact.body,artifact.length),
                digest=artifact.template_digest.decode(),sha256=artifact.sha256.decode())
        finally:
            if result: self.lib.delivery_projection_artifact_free(result)
            self.lib.delivery_script_projection_free(projection)
            self.lib.delivery_copy_free(original);self.lib.delivery_copy_free(projected)

    def expected(self):
        originals,_,_,_,bodies,_,plan = self.fixture()
        u32 = lambda v:struct.pack('!I',v)
        u64 = lambda v:struct.pack('!Q',v)
        span = lambda i,o,n,h:u32(i)+u64(o)+u64(n)+lp(h)
        frame = lp('ultracache-initial-script-template-v1')+u32(1)
        frame += b''.join(lp(v) for v in (FORMAT,'c'*64,'9'*64,'/',plan['sourceSha256'],plan['sha256']))
        frame += u32(4)+b''.join(lp('private' if i else 'public')+lp(H(b))+u64(len(b)) for i,b in enumerate(originals))
        frame += u32(2)
        for name in ('two','one'):
            b=bodies[name];frame += lp(H(b))+u64(len(b))+lp(H(originals[1]))+u32(1)+span(1,0,len(originals[1]),H(originals[1]))
        frame += u32(3)+span(4,0,len(bodies['two']),H(bodies['two']))+span(0,0,7,H(b'public-'))+span(5,0,len(bodies['one']),H(bodies['one']))
        payload=lp('ultracache-initial-script-artifact-v1')+u64(len(frame))+frame+u32(2)
        payload += b''.join(u64(len(bodies[n]))+bodies[n] for n in ('two','one'))
        return dict(template=frame,body=payload,digest=H(frame),sha256=H(payload))

    def test_exact_typed_template_ignores_old_refs_and_orders_derived_by_first_use(self):
        expected=self.expected()
        self.assertEqual(self.collect(),expected)
        self.assertEqual(self.collect(rename=True),expected)
        # Empty and omitted originals remain in the binding ledger even though
        # their private body bytes are not retained inside this artifact.
        self.assertNotIn(b'omittedA',expected['body'])
        self.assertNotIn(b'HIDDEN',expected['body'])
        self.assertNotEqual(self.collect(omitted=b'omittedB'),expected)

    def test_hidden_noncontiguous_unused_and_ambiguous_units_cannot_be_collected(self):
        self.collector()
        for bad in ('hidden','noncontiguous','unused','duplicate'):
            with self.subTest(bad=bad): self.assertIsNone(self.collect(bad=bad))

    def test_zero_derived_and_empty_output_keep_every_original_binding(self):
        for empty in (False,True):
            result = self.collect(empty=empty,public_only=not empty)
            self.assertIsNotNone(result)
            originals,_,_,_,_,_,plan = self.fixture(empty=empty,public_only=not empty)
            frame = lp('ultracache-initial-script-template-v1')+struct.pack('!I',1)
            frame += b''.join(lp(v) for v in (FORMAT,'c'*64,'9'*64,'/',plan['sourceSha256'],plan['sha256']))
            frame += struct.pack('!I',4)+b''.join(lp('private' if i else 'public')+lp(H(b))+struct.pack('!Q',len(b)) for i,b in enumerate(originals))
            frame += struct.pack('!II',0,0 if empty else 1)
            if not empty: frame += struct.pack('!IQQ',0,0,7)+lp(H(b'public-'))
            payload = lp('ultracache-initial-script-artifact-v1')+struct.pack('!Q',len(frame))+frame+struct.pack('!I',0)
            self.assertEqual(result,dict(template=frame,body=payload,digest=H(frame),sha256=H(payload)))
            self.assertNotIn(b'omittedA',payload)

    def test_current_original_and_final_stream_hash_and_policy_are_independent_requirements(self):
        for bad in ('source-hash','final-hash','policy'):
            with self.subTest(bad=bad): self.assertIsNone(self.collect(bad=bad))
