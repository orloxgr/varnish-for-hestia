"""Real isolated Varnish HTTP lifecycle with an explicitly synthetic producer."""
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import unittest

from test_guest_composition_runtime import FAST
from test_fragment_batch_wire import token
from test_public_fragment_ttl import fields
from test_public_selection_runtime import control
from test_source_retention_runtime import RetentionApplication, SourceRetentionRuntime


class TicketPublication(RetentionApplication):
    def __init__(self, with_recipe):
        super().__init__()
        self.with_recipe = with_recipe
        self.public_calls = 0
        self.ticket_emitted = False

    def __call__(self, path, headers):
        if path == FAST:
            self.public_calls += 1
            return 'public-child', fields(120)
        raw, response = super().__call__(path, headers)
        if headers.get('X-UltraCache-Delivery-Phase') == 'prepare':
            return raw, response
        value = json.loads(raw)
        parts = value.get('personalSelection', value.get('inlineSelection', {}))
        if 'guestPublic' not in parts:
            return raw, response
        guest = parts.pop('guestPublic')
        if not self.with_recipe:
            guest.pop('guestInputs', None)
        body = ('<html>complete public guest[<esi:include src="' + FAST + '" />]</html>').encode()
        guest['publicParent'].update(bodyBase64=base64.b64encode(body).decode(),
                                     generation=hashlib.sha256(body).hexdigest())
        guest['resolvedOccurrences'] += 1
        guest['publicIncludes'] = [dict(url=FAST, occurrences=1)]
        resolved = guest['resolvedPublic']
        plan = dict(schemaVersion=2, scope='public', sourceUrl=path,
                    context=dict(policy=guest['wordpressPolicyDigest'], bucket=resolved['bucket'],
                                 cookies='0'*64, locale=resolved['locale'], language=resolved['language']),
                    fragments=guest['publicIncludes'])
        guest['publicFragmentPlan'] = dict(version=1, ticket=token(plan).decode())
        child = b'public-child'
        guest['renderedPublicFragments'] = [dict(url=FAST, occurrences=1,
            bodyBase64=base64.b64encode(child).decode(), generation=hashlib.sha256(child).hexdigest(),
            freshRemaining=120, validUntil=int(time.time())+120, headers=[k+': '+v for k,v in fields(120)])]
        parts['guestComposition'] = guest
        self.ticket_emitted = True
        return json.dumps(value), response


@unittest.skipUnless(shutil.which('varnishd') and os.environ.get('SCP_TEST_COOKIE_MODULE'),
                     'Isolated current native module required; a skip is not qualification')
class SourceDiscoveryHTTP(unittest.TestCase):
    observed = SourceRetentionRuntime.observed
    declare = SourceRetentionRuntime.declare

    def exercise(self, with_recipe):
        app = TicketPublication(with_recipe)
        with self.observed(app, management=True, daemon_parameters=('vsl_mask=+Debug',)) as get:
            self.declare(get, fragment_caching=True)
            extra = dict(self.declaration_headers)
            extra.update({'X-UltraCache-Public-Selection-Guest-Public-ESI-Version':'1',
                          'X-UltraCache-Fragment-Public-Seed-Version':'1'})
            self.assertEqual(control(get, enabled=True, names='', extra=extra)[0], 200)
            first = get('/source-discovery')
            self.assertEqual((first[0], first[2]), (200, '<html>complete public guest[public-child]</html>'))
            self.assertTrue(app.ticket_emitted)
            personal = get('/source-discovery', cookie='actual_session=A', extra={'X-Test-Visitor':'A'})
            self.assertEqual((personal[0], personal[2]),
                             (200, '<html>parent[private:A][private:A][nonce:A]</html>'))
            following = get('/source-discovery')
            self.assertEqual((following[0], following[2]), (200, first[2]))
            self.assertEqual(app.public_calls, 0, 'Actual seeded public child must remain available')
            self.assertEqual([x.get('X-UltraCache-Delivery-Phase') for x in app.actual],
                             ['public-select', 'prepare'])
            log = subprocess.check_output(['varnishlog', '-n', str(get.instance), '-d', '-g', 'request'], text=True)
            expected = 'metadata-object-unavailable' if with_recipe else 'discovery-unavailable'
            self.assertTrue('uc-reuse admission=miss reason='+expected in log,
                            'Source discovery did not report '+expected)
            try:
                panic = get.adm('panic.show')
            except AssertionError as error:
                panic = str(error)
                self.assertEqual(panic.strip(), 'Child has not panicked or panic has been cleared\n'
                                 'Command failed with error code 300')
            else:
                self.fail('Unexpected native panic: '+panic)
            output = os.environ.get('OWNED_ASSESSMENT_OUTPUT')
            if output:
                Path(output, self._testMethodName+'.json').write_text(json.dumps(dict(
                    statuses=[first[0], personal[0], following[0]], ticketEmitted=app.ticket_emitted,
                    withRecipe=with_recipe, publicChildOriginCalls=app.public_calls,
                    backendPhases=[x.get('X-UltraCache-Delivery-Phase') for x in app.actual],
                    discoveryReason=expected, panic=panic), indent=2))

    def test_ticket_only_publication_keeps_public_hit_and_personal_prepare(self):
        self.exercise(False)

    def test_recipe_publication_keeps_native_discovery_and_personal_prepare(self):
        self.exercise(True)
