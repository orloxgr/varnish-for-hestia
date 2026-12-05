"""Independent resolved native-tree fixtures, not a native lease/admission grant."""
import copy
import ctypes as c
import hashlib
import struct
import unittest
import test_reuse_cookie_inputs as wire


def sha(value): return hashlib.sha256(value).hexdigest()


class Extent(c.Structure):
    _fields_ = [('offset', c.c_size_t), ('length', c.c_size_t), ('vector_offset', c.c_size_t),
                ('output', c.c_uint), ('sha256', c.c_char * 65)]


class Event(c.Structure):
    _fields_ = [(name, c.c_size_t) for name in ('occurrence', 'offset', 'order', 'vector_offset')]


class View(c.Structure):
    _fields_ = [('body', c.c_void_p), ('length', c.c_size_t), ('generation', c.c_char * 65),
                ('body_sha256', c.c_char * 65), ('extents', c.POINTER(Extent)), ('extent_count', c.c_size_t),
                ('events', c.POINTER(Event)), ('event_count', c.c_size_t)]


class Node(c.Structure):
    _fields_ = [('kind', c.c_int)] + [(n, c.c_size_t) for n in ('parent', 'ordinal', 'vector_offset', 'stored_offset')]
    _fields_ += [('opcode', c.c_uint), ('host', c.c_char_p), ('url', c.c_char_p), ('boundary', c.c_char_p), ('source', c.c_void_p)]


class Inventory(c.Structure):
    _fields_ = [('nodes', c.POINTER(Node)), ('count', c.c_size_t), ('site', c.c_char_p),
                ('entry_mode', c.c_char_p), ('javascript_policy', c.c_char_p), ('failed', c.c_uint)]


class Unit(c.Structure):
    _fields_ = [('view', c.POINTER(View))] + [(n, c.c_char_p) for n in ('scope', 'representation', 'headers', 'descriptor')]
    _fields_ += [('occurrences', c.c_uint64)]


def fixture():
    return [dict(parent=None, ordinal=0, url='/root', body=b'AB?C', ranges=[(0, 1, 1), (1, 1, 1), (2, 1, 0), (3, 1, 1)],
                 events=[(1, 2, 0), (2, 3, 1)], representation=sha(b'native-root'), headers=sha(b'root-semantic-headers'), scope='/'),
            dict(parent=0, ordinal=0, url='/child', body=b'DE', ranges=[(0, 2, 1)], events=[(3, 1, 0)],
                 representation=sha(b'native-child'), headers='', scope='/'),
            dict(parent=0, ordinal=1, url='/private-b', descriptor=sha(b'private-b'), occurrences=1, scope='/'),
            dict(parent=1, ordinal=0, url='/private-a', descriptor=sha(b'private-a'), occurrences=1, scope='/')]


def independent_frame(rows, site='1'*32, host='example.test', scope='/', policy='a'*64):
    order = []
    def walk(index):
        order.append(index)
        for child, offset, ordinal in sorted(rows[index].get('events', []), key=lambda x: (x[1], x[2])): walk(child)
    walk(0); rank = {index: n for n, index in enumerate(order)}
    u32 = lambda v: struct.pack('>I', v)
    u64 = lambda v: struct.pack('>Q', v)
    out = (wire.lp('ultracache-public-semantic-context-v1') + u32(1) + wire.lp(site) + wire.lp(host) + wire.lp(scope)
        + wire.lp('complete-private-script-source-v1') + wire.lp(policy) + u32(len(order)))
    for index in order:
        row = rows[index]; public = 'body' in row
        out += (u32(0xffffffff if row['parent'] is None else rank[row['parent']]) + u32(row['ordinal'])
            + wire.lp('public' if public else 'private') + wire.lp('example.test') + wire.lp(row['url']) + wire.lp(row['scope']))
        if not public:
            out += wire.lp(row['descriptor']) + u64(row['occurrences']); continue
        ranges = []
        for offset, length, visible in row['ranges']:
            if not length or not visible: continue
            if ranges and sum(ranges[-1]) == offset: ranges[-1] = ranges[-1][0], ranges[-1][1] + length
            else: ranges.append((offset, length))
        out += wire.lp(row['representation']) + wire.lp(sha(row['body'])) + u64(len(row['body'])) + wire.lp(row['headers']) + u32(len(ranges))
        for offset, length in ranges: out += u64(offset) + u64(length)
        events = sorted(row['events'], key=lambda x: (x[1], x[2])); out += u32(len(events))
        for child, offset, ordinal in events: out += u64(offset) + u32(ordinal) + u32(rank[child])
    return out


@unittest.skipUnless(wire.CC, 'C compiler required; a skip is not qualification')
class PublicSemanticTree(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        wire.ReuseCookieInputs.setUpClass.__func__(cls)
        cls.lib.delivery_public_semantic_context.argtypes = [c.POINTER(Inventory), c.c_char_p, c.c_char_p,
            c.POINTER(Unit), c.c_size_t, c.c_void_p]

    tearDownClass = classmethod(wire.ReuseCookieInputs.tearDownClass.__func__)

    def digest(self, rows, host='example.test', scope='/', policy='a'*64, failed=False, bad_body_hash=False):
        nodes = (Node * len(rows))(); units = (Unit * len(rows))(); keep = []
        for i, row in enumerate(rows):
            public = 'body' in row
            nodes[i].kind = row.get('kind', 1 if public else 2)
            nodes[i].parent = c.c_size_t(-1).value if row['parent'] is None else row['parent']
            nodes[i].ordinal = row['ordinal']; nodes[i].vector_offset = row.get('physical', 11)
            nodes[i].stored_offset = row.get('physical', 12); nodes[i].opcode = 0x69
            nodes[i].host = b'example.test'; nodes[i].url = row['url'].encode(); units[i].scope = row['scope'].encode()
            if not public:
                units[i].descriptor = row['descriptor'].encode(); units[i].occurrences = row['occurrences']; continue
            body = c.create_string_buffer(row['body']); extents = (Extent * len(row['ranges']))(); events = (Event * len(row['events']))()
            for j, (offset, length, visible) in enumerate(row['ranges']):
                extents[j].offset = offset; extents[j].length = length; extents[j].output = visible
                extents[j].vector_offset = row.get('physical', 100) + j
            for j, (child, offset, ordinal) in enumerate(row['events']):
                events[j] = Event(child, offset, ordinal, row.get('physical', 200) + j)
            view = View(c.cast(body, c.c_void_p), len(row['body']), row.get('generation', 'f'*64).encode(),
                ('0'*64 if bad_body_hash else sha(row['body'])).encode(), extents, len(extents), events, len(events))
            units[i].view = c.pointer(view); units[i].representation = row['representation'].encode()
            units[i].headers = row['headers'].encode() if row['headers'] else None
            keep.extend((body, extents, events, view))
        inventory = Inventory(nodes, len(nodes), b'1'*32, b'initial-document', policy.encode(), failed)
        out = c.create_string_buffer(b'previous-value', 65)
        result = self.lib.delivery_public_semantic_context(c.byref(inventory), host.encode(), scope.encode(), units, len(units), out)
        return result, out.value.decode()

    def test_native_event_preorder_has_independent_frame_and_ignores_storage_identity(self):
        rows = fixture(); expected = sha(independent_frame(rows))
        self.assertEqual(expected, '55702b1171889096e55141d3e410ddab9ea98eadfb75b0bc89ecf49e15d60bef')
        self.assertEqual(self.digest(rows), (1, expected))
        # Completion/allocation order changes neither actual event order nor meaning.
        ordering = [0, 2, 1, 3]; mapping = {old: new for new, old in enumerate(ordering)}
        reordered = [copy.deepcopy(rows[i]) for i in ordering]
        for row in reordered:
            if row['parent'] is not None: row['parent'] = mapping[row['parent']]
            if 'events' in row: row['events'] = [(mapping[ch], offset, n) for ch, offset, n in reversed(row['events'])]
            row['physical'] = 9999; row['generation'] = '0'*64
        reordered[0]['ranges'] = [(0, 0, 1), (0, 1, 1), (1, 0, 0), (1, 1, 1), (2, 1, 0), (3, 1, 1), (4, 0, 0)]
        before = copy.deepcopy(reordered)
        self.assertEqual(sha(independent_frame(reordered)), expected)
        self.assertEqual(self.digest(reordered), (1, expected))
        self.assertEqual(reordered, before)  # No mutation of real zero extents/vector facts.

    def test_content_topology_variant_header_and_descriptor_changes_cannot_share_identity(self):
        rows = fixture(); expected = self.digest(rows)[1]
        changes = [lambda x: x[0].update(body=b'XY?C'), lambda x: x[1].update(representation='0'*64),
            lambda x: x[0].update(headers='0'*64), lambda x: x[3].update(descriptor='0'*64),
            lambda x: x[2].update(occurrences=2), lambda x: x[1].update(scope='/nested/'),
            lambda x: x[0].update(events=[(1, 1, 0), (2, 3, 1)]), lambda x: x[2].update(url='/changed-private')]
        for change in changes:
            changed = copy.deepcopy(rows); change(changed)
            result, digest = self.digest(changed)
            self.assertEqual(result, 1); self.assertNotEqual(digest, expected)
            self.assertEqual(digest, sha(independent_frame(changed)))
        for kwargs in (dict(host='alias.example.test'), dict(policy='0'*64)):
            self.assertNotEqual(self.digest(rows, **kwargs)[1], expected)
        malformed = [lambda x: x[0].update(events=[]), lambda x: x[0].update(events=[(1, 2, 0), (1, 3, 0)]),
            lambda x: x[0].update(events=[(3, 2, 0), (2, 3, 1)]), lambda x: x[2].update(parent=2),
            lambda x: x[0].update(ranges=[(0, 5, 1)]), lambda x: x[0].update(ranges=[(1, 3, 1)]),
            lambda x: x[1].update(headers='0'*64), lambda x: x[2].update(kind=0),
            lambda x: x[3].update(occurrences=0), lambda x: x[3].update(scope='/foreign/')]
        for change in malformed:
            changed = copy.deepcopy(rows); change(changed)
            self.assertEqual(self.digest(changed), (0, ''))
        self.assertEqual(self.digest(rows, failed=True), (0, ''))
        self.assertEqual(self.digest(rows, bad_body_hash=True), (0, ''))
