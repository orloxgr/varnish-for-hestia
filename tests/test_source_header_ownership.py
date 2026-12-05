"""Actual source COPY headers remain distinct from the private JSON transport."""
import json
import shutil
import unittest

from test_source_composition_runtime import SourceApplication, SourceComposition, JS_POLICY
from test_public_selection_runtime import control

ROOT_POLICY = "default-src 'self'; script-src 'nonce-root-document'"
JSON_POLICY = "default-src 'none'; script-src 'nonce-json-transport'"


@unittest.skipUnless(shutil.which('varnishd'), 'Native Varnish required; skipping does not qualify behavior')
class SourceHeaderOwnership(SourceComposition):
    def test_selected_html_policy_remains_authoritative_over_private_prepare_json(self):
        holder = {}; frames = []
        test = self
        def prepared(headers, raw):
            result = test.frame(holder['get'],headers)
            test.assertEqual(result[0],200,result)
            frames.append(json.loads(result[2])['sourceFrame'])
        class Producer(SourceApplication):
            def __call__(self,path,headers):
                raw,fields = super().__call__(path,headers)
                phase = headers.get('X-UltraCache-Delivery-Phase')
                if phase == 'public-select':
                    value = json.loads(raw)
                    parts = value.get('inlineSelection') or value.get('personalSelection')
                    for name in ('sourcePublic','selectedPublic'):
                        if name in parts:
                            parts[name]['headers'] += ['Content-Security-Policy: '+ROOT_POLICY,
                                'X-Owned-Document: selected-html']
                    raw = json.dumps(value)
                if phase == 'prepare':
                    fields += [('Content-Security-Policy',JSON_POLICY),('X-Owned-Document','prepare-json')]
                return raw,fields
        app = Producer(prepared)
        with self.observed(app) as get:
            holder['get'] = get; self.declare(get,fragment_caching=False)
            extra = dict(self.declaration_headers)
            extra['X-UltraCache-Public-Selection-JavaScript-Policy'] = '1.'+JS_POLICY
            self.assertEqual(control(get,enabled=True,names='',extra=extra)[0],200)
            self.assertEqual(get('/source-headers')[0],200)
            for visitor in ('A','B'):
                result = get('/source-headers','actual_session='+visitor,{'X-Test-Visitor':visitor})
                self.assertEqual(result[0],200,result)
                self.assertEqual([v for k,v in result[1] if k.lower()=='content-security-policy'],[ROOT_POLICY])
                self.assertEqual(dict(result[1]).get('X-Owned-Document'),'selected-html')
                self.assertEqual(result[2].count('private:'+visitor),2)
                self.assertEqual(result[2].count('nonce:'+visitor),1)
                self.assertEqual(dict(result[1]).get('Cache-Control'),'private, no-store')
            self.assertEqual(len(frames),2)
            self.assertEqual(len(app.public_calls),2)
            self.assertEqual([r.get('X-UltraCache-Delivery-Phase') for r in app.actual],
                ['public-select','prepare','prepare'])
