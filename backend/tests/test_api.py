import os, tempfile, pathlib, sys
from contextlib import contextmanager
# Dedicated DB; never delete or alter the user's database.
root=pathlib.Path(__file__).resolve().parents[2]
(root/'runtime').mkdir(exist_ok=True)
test_dir=tempfile.TemporaryDirectory(prefix='test-',dir=root/'runtime')
os.environ['DATABASE_URL']='sqlite:///'+(pathlib.Path(test_dir.name)/'api.db').as_posix()
os.environ['DEMO_MODE']='true'
os.environ['JWT_SECRET']='test-secret-unique-for-test-suite-only-2026'
os.environ.pop('ALERT_THRESHOLD',None)
sys.path.insert(0,str(root/'backend'))
from fastapi.testclient import TestClient
from app.main import app
from app.schema import SessionLocal,Outbox,Prediction
from sqlalchemy import select
import pytest
@pytest.fixture(scope='module')
def client():
    with TestClient(app) as c:yield c
def sign(client,who):
    r=client.post('/api/v1/auth/login',json={'email':who+'@telcosmart.local','password':'TelcoDemo!2026'})
    assert r.status_code==200,r.text
    return {'Authorization':'Bearer '+r.json()['access_token']}
def test_health_and_auth(client):
    assert client.get('/api/v1/health').json()['model']
    assert client.get('/api/v1/customers').status_code==401
    assert client.post('/api/v1/auth/login',json={'email':'admin@telcosmart.local','password':'bad'}).status_code==401
    h=sign(client,'agent')
    assert client.get('/api/v1/users/me',headers=h).json()['role']=='USER'
    assert client.get('/api/v1/datasets',headers=h).status_code==403
    assert client.post('/api/v1/auth/logout',headers=h).status_code==200
    assert client.get('/api/v1/users/me',headers=h).status_code==401
def test_register_profile_role(client):
    r=client.post('/api/v1/auth/register',json={'email':'new@example.test','name':'Agent Test','password':'StrongPassword!','role':'ADMIN'})
    assert r.status_code==201 and r.json()['role']=='USER'
    uid=r.json()['id']
    assert 'password_hash' not in r.json()
    h=sign(client,'admin')
    assert client.patch('/api/v1/users/'+uid+'/role',json={'role':'ANALYST'},headers=h).status_code==200
    r=client.post('/api/v1/auth/login',json={'email':'new@example.test','password':'StrongPassword!'})
    assert r.json()['user']['role']=='ANALYST'
    uh={'Authorization':'Bearer '+r.json()['access_token']}
    assert client.patch('/api/v1/users/me',json={'name':'Nouvel analyste'},headers=uh).json()['name']=='Nouvel analyste'
    assert client.get('/api/v1/users',headers=uh).status_code==403
def test_dataset_import_analysis(client):
    h=sign(client,'analyste')
    s=client.get('/api/v1/datasets',headers=h).json()[0]
    a=client.get('/api/v1/datasets/'+s['id']+'/analysis',headers=h).json()
    assert a['rows']==1800 and a['columns']==21
    assert a['quality']['missing_cells']==12
    assert a['quality']['inconsistent_rows']==0
    r=client.post('/api/v1/datasets',headers=h,data={'title':'Test CSV','source':'unit test'},files={'file':('test.csv',b'a,b\n1,alpha\n2,beta\n3,\n3,\n','text/csv')})
    assert r.status_code==201,r.text
    id=r.json()['id'];a=client.get('/api/v1/datasets/'+id+'/analysis',headers=h).json()
    assert a['quality']['duplicate_rows']==1 and a['quality']['missing_cells']==2
    assert a['statistics']['a']['mean']==2.25
    rows=client.get('/api/v1/datasets/'+id+'/rows?sort=a&descending=true&limit=1',headers=h).json()
    assert rows['rows'][0]['a']=='3'
    assert client.get('/api/v1/datasets/'+id+'/rows?q=beta',headers=h).json()['total']==1
    assert client.post('/api/v1/datasets',headers=h,data={'title':'bad'},files={'file':('a.csv',b'a,b\n1\n','text/csv')}).status_code==422
    assert client.delete('/api/v1/datasets/'+id,headers=h).status_code==200
def test_customer_prediction_retention(client):
    h=sign(client,'agent')
    profile={'tenure':1,'MonthlyCharges':115,'TotalCharges':115,'Contract':'Month-to-month','InternetService':'Fiber optic','PaymentMethod':'Electronic check'}
    r=client.post('/api/v1/customers',headers=h,json={'code':'SMOKE-CLIENT','profile':profile})
    assert r.status_code==201,r.text
    id=r.json()['id']
    assert r.json()['observed_churn'] is None
    assert client.post('/api/v1/customers',headers=h,json={'code':'SMOKE-CLIENT','profile':profile}).status_code==409
    assert client.post('/api/v1/customers',headers=h,json={'code':'INVALID','profile':profile|{'MonthlyCharges':-10}}).status_code==422
    r=client.post('/api/v1/customers/'+id+'/predict',headers=h)
    assert r.status_code==200,r.text
    p=r.json();assert 0<=p['score']<=1
    p2=client.post('/api/v1/customers/'+id+'/predict',headers=h).json()
    assert p2['id']==p['id']
    alerts=client.get('/api/v1/alerts',headers=h).json()
    matching=[a for a in alerts if a['customer_id']==id]
    assert bool(matching)==(p['score']>p['threshold'])
    a=client.post('/api/v1/retention-actions',headers=h,json={'customer_id':id,'alert_id':matching[0]['id'] if matching else None,'kind':'CALL','outcome':'RESOLVED','notes':'Test'})
    assert a.status_code==201,a.text
    if matching:assert next(a for a in client.get('/api/v1/alerts',headers=h).json() if a['id']==matching[0]['id'])['status']=='RESOLVED'
    assert any(a['customer_id']==id for a in client.get('/api/v1/retention-actions',headers=h).json())
    assert client.patch('/api/v1/customers/'+id,headers=h,json=profile|{'tenure':2}).json()['latest_prediction'] is None
    assert client.post('/api/v1/customers/'+id+'/predict',headers=h).json()['revision']==2
    assert len(client.get('/api/v1/customers/'+id+'/predictions',headers=h).json())==2
    with SessionLocal() as db:
        assert len([x for x in db.scalars(select(Outbox)).all() if x.payload.get('customer_id')==id])==5
def test_kpis_model_security(client):
    h=sign(client,'analyste')
    k=client.get('/api/v1/analytics/kpis',headers=h).json()
    assert k['historical']['rows']==1800
    assert k['customers']>=160 and k['scored']>0
    assert client.get('/api/v1/models/metrics',headers=h).json()['split']=={'train':1080,'validation':360,'test':360}
    assert client.get('/api/v1/admin/status',headers=h).status_code==403
    assert client.post('/api/v1/customers',headers=h,json={'code':'BLOCKED','profile':{'tenure':0,'MonthlyCharges':20,'TotalCharges':0}}).status_code==403
