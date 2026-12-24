"""Real native HTTP/storage fixture; a missing Varnish is explicitly unqualified."""
import base64
import hashlib
import http.client
import json
import shutil
import time
import unittest
from urllib.parse import quote

from test_cookie_delivery import proxy
from test_public_selection_runtime import control
from test_public_source import source_sample

PREFIX='X-UltraCache-Completed-Publication-'


@unittest.skipUnless(shutil.which('varnishd'), 'Native Varnish required; skipped is not qualification')
class CompletedPublicationRuntime(unittest.TestCase):
    def declare(self,get):
        status,headers,_=control(get,enabled=True,names='',extra={
            'X-UltraCache-Public-Selection-Public-Source-Version':'1',
            'X-UltraCache-Public-Selection-Public-Source-Projection-Version':'1',
            'X-UltraCache-Public-Selection-Inline-Version':'1',
            'X-UltraCache-Public-Selection-Source-Retention-Version':'1'})
        self.assertEqual(status,200)
        lower={k.lower():v for k,v in headers.items()}
        self.assertEqual(lower['x-ultracache-vcl-completed-publication-version'],'1')
        return lower

    def request(self,get,operation,headers,body=None):
        actual=dict(get.request_headers)
        actual.update({'Accept':'text/html','X-Forwarded-Proto':'https',
            'X-UltraCache-Contract':'2','X-UltraCache-Token':'A'*32,
            'X-UltraCache-Public-Selection-Scope':'/',
            'X-UltraCache-Operation':'completed-publication-'+operation})
        actual.update(headers)
        if body is not None: actual['Content-Type']='application/json'
        client=http.client.HTTPConnection(*get.endpoint,timeout=15)
        try:
            client.request('PURGE','/__ultracache-vcl-contract-v2',body=body,headers=actual)
            response=client.getresponse(); content=response.read()
            self.assertIn('no-store',response.getheader('Cache-Control',''))
            return response.status,json.loads(content)
        finally:client.close()

    def reserve(self,get,identifier='1'*64,extra=None):
        projection=dict(version=1,bucket='html',locale='en_US',language='',cookieValues=[])
        headers={PREFIX+'Version':'1',PREFIX+'Id':identifier,PREFIX+'URL':'/',
            PREFIX+'Deadline':str(time.time()+60),
            PREFIX+'Projection':base64.b64encode(json.dumps(projection).encode()).decode()}
        headers.update(extra or {})
        status,result=self.request(get,'reserve',headers)
        self.assertEqual(status,200,result); self.assertEqual(result['status'],'reserved')
        headers[PREFIX+'Reservation']=result['reservation']
        return headers,result,projection

    def payload(self,reservation,projection,body=b'<html>completed public source</html>'):
        value=source_sample(); selected=value['selectedPublic']
        value.update(requestId=reservation['requestId'],originalUrl='/')
        selected.update(policyDigest=reservation['nativePolicy'],wordpressPolicyDigest=reservation['wordpressPolicy'],
            resolvedPublic=projection,headers=['Content-Type: text/html; charset=UTF-8',
                'X-UltraCache-Delivery-Prepare: /index.php?ultracache_delivery='+quote(selected['manifest'],safe=''),
                'X-UltraCache-ESI-Private-Count: 0',
                'X-UltraCache-Cookie-Settings: '+reservation['wordpressPolicy'],
                'Vary: Cookie, X-Forwarded-Proto, Accept-Language'])
        selected['publicParent']=dict(generation=hashlib.sha256(body).hexdigest(),
            bodyBase64=base64.b64encode(body).decode(),freshRemaining=60)
        return value

    def fixture(self):
        calls=[]
        def origin(path,headers):
            calls.append((path,dict(headers)))
            return 'ordinary provider response',[('Cache-Control','private, no-store')]
        return proxy('ultracache',origin),calls

    def test_completed_source_is_actually_stored_and_next_plain_get_needs_no_origin(self):
        fixture,calls=self.fixture()
        with fixture as get:
            self.declare(get); headers,reservation,projection=self.reserve(get)
            value=self.payload(reservation,projection)
            status,reply=self.request(get,'commit',headers,json.dumps(value))
            self.assertEqual((status,reply['status']),(200,'stored'))
            self.assertEqual(reply['generation'],value['selectedPublic']['publicParent']['generation'])
            self.assertLessEqual(reply['deadline'],float(headers[PREFIX+'Deadline']))
            self.assertEqual(calls,[])
            status,fields,body=get('/',extra={'Accept':'text/html','X-Forwarded-Proto':'https'})
            self.assertEqual(status,200); self.assertEqual(body,'<html>completed public source</html>')
            self.assertEqual(calls,[])
            self.assertEqual(self.request(get,'commit',headers,json.dumps(value))[0],200)
            changed=dict(headers); changed['Accept-Language']='fr'
            self.assertEqual(self.request(get,'commit',changed,json.dumps(value))[0],409)
            self.assertEqual(calls,[])

    def test_purge_supersession_cancel_and_real_vary_change_refuse_without_origin(self):
        fixture,calls=self.fixture()
        with fixture as get:
            self.declare(get); a,ra,pa=self.reserve(get)
            b,rb,pb=self.reserve(get,'2'*64)
            self.assertEqual(self.request(get,'commit',a,json.dumps(self.payload(ra,pa)))[0],409)
            self.assertEqual(self.request(get,'cancel',b)[0],200)
            self.assertEqual(self.request(get,'commit',b,json.dumps(self.payload(rb,pb)))[0],409)
            c,rc,pc=self.reserve(get,'3'*64)
            self.assertEqual(control(get,'exact-purge',path='/')[0],200)
            self.assertEqual(self.request(get,'commit',c,json.dumps(self.payload(rc,pc)))[0],409)
            d,rd,pd=self.reserve(get,'4'*64)
            changed=dict(d); changed['Accept-Language']='fr'
            self.assertEqual(self.request(get,'commit',changed,json.dumps(self.payload(rd,pd)))[0],409)
            self.assertEqual(calls,[])

    def test_private_fields_and_corrupt_body_never_receive_storage_ack(self):
        fixture,calls=self.fixture()
        with fixture as get:
            self.declare(get)
            for number,field in enumerate(['privateDocument','renderedFragments','cookieUpdates']):
                headers,reservation,projection=self.reserve(get,hashlib.sha256(str(number).encode()).hexdigest())
                value=self.payload(reservation,projection); value['selectedPublic'][field]={}
                self.assertEqual(self.request(get,'commit',headers,json.dumps(value))[0],400)
            headers,reservation,projection=self.reserve(get,'9'*64)
            value=self.payload(reservation,projection)
            value['selectedPublic']['publicParent']['generation']='0'*64
            self.assertEqual(self.request(get,'commit',headers,json.dumps(value))[0],400)
            self.assertEqual(calls,[])

    def test_expired_source_and_exhausted_native_restart_budget_never_execute_origin(self):
        calls=[]
        def origin(path,headers):
            calls.append(path)
            return 'provider response',[('Cache-Control','private, no-store')]
        with proxy('ultracache',origin,daemon_parameters=('max_restarts=0',)) as get:
            self.declare(get); headers,reservation,projection=self.reserve(get)
            expired=dict(headers); expired[PREFIX+'Deadline']=str(time.time()-1)
            self.assertEqual(self.request(get,'commit',expired,json.dumps(self.payload(reservation,projection)))[0],409)
            self.assertEqual(self.request(get,'commit',headers,json.dumps(self.payload(reservation,projection)))[0],503)
            self.assertEqual(calls,[])

    def test_four_private_includes_are_parsed_but_never_executed_by_publication(self):
        fixture,calls=self.fixture()
        with fixture as get:
            self.declare(get); headers,reservation,projection=self.reserve(get)
            html=('<html>'+''.join('<esi:include src="/private-part?slot=%d"/>'%i for i in range(4))+'</html>').encode()
            value=self.payload(reservation,projection,html); selected=value['selectedPublic']; selected['occurrences']=4
            selected['headers']=[h.replace('Count: 0','Count: 4') for h in selected['headers']]
            selected['headers']+=['Surrogate-Control: ESI/1.0','X-UltraCache-ESI-Shared-Parent: 1']
            status,reply=self.request(get,'commit',headers,json.dumps(value))
            self.assertEqual((status,reply['status']),(200,'stored')); self.assertEqual(calls,[])
