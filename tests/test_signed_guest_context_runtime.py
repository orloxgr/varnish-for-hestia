"""Real native HTTP with a synthetic issuer, not PHP-issued comparison proof."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import unittest

from test_cookie_delivery import cookies
from test_cms_cookie_choices import cache
from test_fragment_batch_wire import token
from test_guest_composition_runtime import FAST
from test_public_fragment_ttl import fields
from test_public_selection_runtime import control
from test_signed_guest_context import CONTEXT, SELECTOR
from test_source_discovery_http import TicketPublication
from test_source_retention_runtime import SourceRetentionRuntime


class ComparisonApplication(TicketPublication):
    def __init__(self):
        super().__init__(False)
        self.mutations = {}
        self.emitted = []

    def __call__(self, path, headers):
        if path.startswith('/?ultracache_esi='):
            self.public_calls += 1
            return 'public-child', fields(120)
        raw, response = super().__call__(path, headers)
        value = json.loads(raw)
        parts = value.get('personalSelection', value.get('inlineSelection', {}))
        guest = parts.get('guestComposition')
        if guest is None:
            return raw, response
        original = headers['X-UltraCache-Delivery-Original-URL']
        context = original.partition(SELECTOR)[2] if SELECTOR in original else None
        child = FAST+('&esi_scope=public' if '/explicit-' in original else '')
        if context:
            child += '&'+SELECTOR+context
        mutation = self.mutations.get(original)
        if mutation == 'foreign':
            child = child[:-1]+'d'
        elif mutation == 'missing':
            child = FAST
        elif mutation == 'extra':
            child += '&unknown=1'
        elif mutation == 'private':
            child += '&esi_scope=private'
        body = ('<html>complete public guest[<esi:include src="'+child.replace('&','&amp;')+'" />]</html>').encode()
        guest['publicParent'].update(bodyBase64=base64.b64encode(body).decode(),
                                     generation=hashlib.sha256(body).hexdigest())
        guest['publicIncludes'] = [dict(url=child, occurrences=1)]
        plan = dict(schemaVersion=2, scope='public', sourceUrl=original,
                    context=dict(policy=guest['wordpressPolicyDigest'], bucket='html',
                                 cookies='0'*64, locale='en_US', language='en'),
                    fragments=guest['publicIncludes'])
        guest['publicFragmentPlan'] = dict(version=1, ticket=token(plan).decode())
        guest['renderedPublicFragments'][0]['url'] = child
        if mutation == 'coverage':
            guest['publicIncludes'][0]['occurrences'] = 2
        elif mutation == 'plan':
            plan['sourceUrl'] += '-foreign'
            guest['publicFragmentPlan']['ticket'] = token(plan).decode()
        elif mutation == 'row':
            guest['renderedPublicFragments'][0]['url'] = FAST
        elif mutation == 'generation':
            guest['publicParent']['generation'] = '0'*64
        elif mutation == 'outer':
            value['originalUrl'] += '-foreign'
        self.emitted.append(dict(original=original, child=child,
                                 version=headers.get('X-UltraCache-Delivery-Inline-Selection-Version'),
                                 mutation=mutation))
        return json.dumps(value), response


@unittest.skipUnless(shutil.which('varnishd') and os.environ.get('SCP_TEST_COOKIE_MODULE'),
                     'Isolated current native build required; skip is not acceptance')
class SignedGuestContextRuntime(unittest.TestCase):
    observed = SourceRetentionRuntime.observed
    declare = SourceRetentionRuntime.declare

    def registration(self, get):
        self.declare(get, fragment_caching=True)
        extra = dict(self.declaration_headers)
        extra.update({'X-UltraCache-Public-Selection-Guest-Public-ESI-Version':'1',
                      'X-UltraCache-Fragment-Public-Seed-Version':'1'})
        self.assertEqual(control(get, enabled=True, names='', extra=extra)[0], 200)

    def record(self, app, get, results):
        log = subprocess.check_output(['varnishlog', '-n', str(get.instance), '-d', '-g', 'request'], text=True)
        # Existing finite public-seed continuation uses native restarts. An
        # original-owner retry must never be needed to accept this grammar.
        self.assertIsNone(re.search(r'VCL_return\s+retry\b', log))
        self.assertNotIn('reason=original-route-resolver', log)
        output = os.environ.get('OWNED_ASSESSMENT_OUTPUT')
        if output:
            Path(output, self._testMethodName+'.json').write_text(json.dumps(dict(
                results=results, emitted=app.emitted, childOriginCalls=app.public_calls,
                phases=[x.get('X-UltraCache-Delivery-Phase') for x in app.actual],
                qualification='Synthetic issuer; PHP active-claim authority is tested separately.'), indent=2))

    def test_ordinary_and_bound_comparison_materialize_with_exact_seed_identity(self):
        app = ComparisonApplication()
        results = []
        with self.observed(app, management=True, daemon_parameters=('vsl_mask=+Debug',)) as get:
            self.registration(get)
            for name, context, personal in (
                ('ordinary', None, False), ('explicit-ordinary', None, False),
                ('signed', CONTEXT, False), ('explicit-signed', CONTEXT, False),
                ('personal-signed', CONTEXT, True)):
                path = '/'+name+('?' +SELECTOR+context if context else '')
                first = get(path, cookie='actual_session=A' if personal else None, extra={'X-Test-Visitor':'A'})
                expected = ('<html>parent[private:A][private:A][nonce:A]</html>' if personal else
                            '<html>complete public guest[public-child]</html>')
                self.assertEqual((first[0], first[2]), (200, expected), first)
                if not personal:
                    second = get(path)
                    self.assertEqual((second[0], cache(second[1]), second[2], cookies(second[1])),
                                     (200, 'HIT', expected, []))
                emitted = app.emitted[-1]
                self.assertEqual(emitted['version'], '2' if personal else '1')
                direct = get(emitted['child'])
                self.assertEqual((direct[0], cache(direct[1]), direct[2]), (200, 'HIT', 'public-child'))
                results.append(dict(name=name, status=first[0], child=emitted['child'], version=emitted['version']))
            self.assertEqual(app.public_calls, 0, 'Seeded full signed URLs must be actual child HIT keys')
            self.assertEqual(len(app.actual), 5, 'One owner execution per cold route; no hidden retry')
            self.record(app, get, results)

    def test_context_scope_coverage_plan_and_row_refusals_do_not_fetch_children(self):
        app = ComparisonApplication()
        results = []
        with self.observed(app, management=True, daemon_parameters=('vsl_mask=+Debug',)) as get:
            self.registration(get)
            for mutation in ('foreign', 'missing', 'extra', 'private', 'coverage', 'plan', 'row', 'generation', 'outer'):
                path = '/refuse-'+mutation+'?'+SELECTOR+CONTEXT
                app.mutations[path] = mutation
                response = get(path)
                self.assertEqual(response[0], 503, (mutation, response))
                self.assertNotIn('<esi:', response[2])
                results.append(dict(mutation=mutation, status=response[0]))
            self.assertEqual(app.public_calls, 0)
            self.assertEqual(len(app.actual), 9, 'Refusal must not retry the application owner')
            self.record(app, get, results)
