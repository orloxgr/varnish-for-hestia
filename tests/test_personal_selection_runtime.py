"""Callable actual-owner protocol scenarios for an owned native fixture.

Mock producer only; these functions do not launch a daemon or claim WP proof.
"""
import base64
import copy
import hashlib
import json
from test_guest_resume_restart import ConflictThenDecline
from test_guest_publication import GUEST_POLICY
from test_reuse_cookie_inputs import seal_recipe
from test_public_selection_runtime import control
from test_backend_mutation_header_budget import FEATURE_HEADERS


class PersonalApplication(ConflictThenDecline):
    def __init__(self, guest_equal=False, issuer_relevant=False):
        super().__init__();self.guest_equal=guest_equal;self.issuer_relevant=issuer_relevant;self.personal=[]

    def __call__(self,path,headers):
        original=dict(headers);headers=dict(headers)
        wire=headers.get('X-UltraCache-Backend-Features')
        if wire:
            bits=int(wire.split('.')[1],16)
            names=(*FEATURE_HEADERS,'X-UltraCache-VCL-Guest-Public-ESI-Version',
                'X-UltraCache-VCL-Fragment-Public-Seed-Version','X-UltraCache-Delivery-Personal-Version')
            assert len(names)==21
            for i,name in enumerate(names):
                if bits&(1<<i):headers[name]='1'
        raw,fields=super().__call__(path,headers)
        if headers.get('X-UltraCache-Delivery-Public-Source-Role') or headers.get('X-UltraCache-Delivery-Phase')!='public-select':
            return raw,fields
        assert headers.get('X-UltraCache-Delivery-Personal-Version')=='1'
        assert headers.get('Cookie')=='shared_metric=B'
        assert wire and int(wire.split('.')[1],16)&(1<<20)
        self.personal.append(original)
        value=json.loads(raw);selected=value.pop('selectedPublic');body=b'<html>complete public guest</html>'
        recipe=seal_recipe(dict(inputs=dict(cookieNames=['actual_session' if self.guest_equal else 'shared_metric'],
            cookiePrefixes=[],phpMaxInputVars=1000),fragments=[dict(url=f['url'],provider='mock',occurrences=f['occurrences'])
                for f in selected['renderedFragments']]))
        guest=dict(policyDigest=selected['policyDigest'],wordpressPolicyDigest=selected['wordpressPolicyDigest'],
            guestPolicyDigest=GUEST_POLICY,registryEpoch=headers['X-UltraCache-VCL-Public-Selection-Epoch'],scope='/',
            manifest='guest.'+hashlib.sha256(body).hexdigest(),sourceManifest=selected['manifest'],
            sourceGeneration=selected['publicParent']['generation'],resolvedPublic=copy.deepcopy(selected['resolvedPublic']),
            resolvedOccurrences=selected['occurrences'],publicParent=dict(generation=hashlib.sha256(body).hexdigest(),
                bodyBase64=base64.b64encode(body).decode(),freshRemaining=120),headers=['Content-Type: text/html'],
            cookieDelivery='none',guestInputs=dict(version=1,privateOccurrences=selected['occurrences'],recipe=recipe))
        value['personalSelection']=dict(selectedPublic=selected,guestPublic=guest)
        return json.dumps(value),fields+[('X-UltraCache-Delivery-Personal-Version','1'),('Set-Cookie','owner=personal; Path=/')]+(
            [('Set-Cookie','actual_session=created-by-provider; Path=/; HttpOnly')] if self.issuer_relevant else [])


def run_personal_conflict_decline(get,app):
    """One actual GET: real public invalidation plus mismatching guest inputs.

    The already captured owner response must complete without another render.
    """
    app.get=get
    declaration=control(get,enabled=True,names='',extra={
        'X-UltraCache-Public-Selection-Guest-Version':'1',
        'X-UltraCache-Public-Selection-Guest-Policy':GUEST_POLICY,
        'X-UltraCache-Public-Selection-Public-Source-Version':'1',
        'X-UltraCache-Public-Selection-Public-Source-Projection-Version':'1',
        'X-UltraCache-Public-Selection-Personal-Version':'1',
        'X-UltraCache-Public-Selection-Backend-Features-Version':'1',
        'X-UltraCache-Public-Selection-Guest-Public-ESI-Version':'1',
        'X-UltraCache-Public-Selection-Reuse-Version':'1',
        'X-UltraCache-Public-Selection-Reuse-Policy':'c'*64,
        'X-UltraCache-Fragment-Delivery-Version':'1',
        'X-UltraCache-Fragment-Delivery-Route':'/index.php',
        'X-UltraCache-Fragment-Caching-Enabled':'1',
        'X-UltraCache-Fragment-Public-Seed-Version':'1'})
    assert declaration[0]==200
    assert declaration[1].get('X-UltraCache-VCL-Personal-Selection-Version')=='1'
    status,fields,body=get('/combined-personal-decline','shared_metric=B',{'Accept':'text/html','X-Test-Visitor':'B'})
    assert status==200 and 'private:B' in body and 'private:guest' not in body
    assert [r['role'] for r in app.route]==['resolver-v1','parent-v1','parent-v1',None]
    assert dict(fields).get('X-Test-Restart')=='4' and len(app.personal)==1
    assert [v for k,v in fields if k.lower()=='set-cookie']==['shared_metric=issued; Path=/','owner=personal; Path=/']+(
        ['actual_session=created-by-provider; Path=/; HttpOnly'] if app.issuer_relevant else [])
    assert app.controls==[200]
    return dict(passed=True,status=status,backendStages=app.route,finalRestart=4,ordinaryGets=1,
        explicitControls=2,personalExecutions=1,scope='Real native combined owner response, guest decline, no duplicate personal render')
