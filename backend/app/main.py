from contextlib import asynccontextmanager
from pathlib import Path
import json, csv
from collections import Counter,defaultdict
import joblib, pandas as pd
from fastapi import FastAPI, APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .schema import *
from .settings import ROOT, MODEL_FILE, DEMO, THRESHOLD, ORIGINS
from .profile import Profile, CustomerCreate, FEATURES
from .analytics import parse_csv, analyze
from .auth import ph,safe_user,email_normalize,login,identity,current,roles

MODEL=None
def predict(db,c):
    if MODEL is None:raise HTTPException(503,'Modèle indisponible: exécuter batch/train_model.py')
    previous=db.scalar(select(Prediction).where(Prediction.customer_id==c.id,Prediction.revision==c.revision,Prediction.model_version==MODEL['version']))
    if previous:return previous
    score=float(MODEL['model'].predict_proba(pd.DataFrame([c.profile]))[0,1])
    p=Prediction(customer_id=c.id,revision=c.revision,profile=c.profile,model_version=MODEL['version'],score=score,label=int(score>=.5),threshold=THRESHOLD)
    db.add(p);db.flush()
    if score>THRESHOLD:db.add(Alert(prediction_id=p.id,customer_id=c.id,score=score))
    db.add(Outbox(event_type='prediction.completed',payload={'prediction_id':p.id,'customer_id':c.id,'revision':c.revision,'model_version':p.model_version,'score':score,'label':p.label}))
    return p
def seed():
    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(User)):return
        demo_users=[('admin@telcosmart.local','Administrateur','ADMIN'),('analyste@telcosmart.local','Analyste','ANALYST'),('agent@telcosmart.local','Agent','USER')]
        if not DEMO:
            import os
            email=os.getenv('ADMIN_EMAIL');password=os.getenv('ADMIN_PASSWORD')
            if not email or not password or len(password)<16:raise RuntimeError('ADMIN_EMAIL et ADMIN_PASSWORD (16 caractères) requis pour initialisation hors démo')
            db.add(User(email=email_normalize(email),name='Administrateur',role='ADMIN',password_hash=ph.hash(password)));db.commit();return
        for email,name,role in demo_users:db.add(User(email=email,name=name,role=role,password_hash=ph.hash('TelcoDemo!2026')))
        db.flush()
        owner=db.scalar(select(User).where(User.role=='ANALYST'))
        columns,rows=parse_csv((ROOT/'data'/'telco_demo.csv').read_bytes())
        ds=Dataset(title='Telco Demo · historique synthétique',description='1800 profils synthétiques, ne représente pas des clients réels.',category='Télécommunications',source='batch/generate_demo.py (seed 42)',columns=columns,rows=rows,owner_id=owner.id,shared=True)
        db.add(ds);db.flush();db.add(Analysis(dataset_id=ds.id,result=analyze(rows,columns)))
        # Operational profiles deliberately unlabelled; unrelated historical labels not copied.
        for row in rows[1:161]:
            row=dict(row)
            if row['TotalCharges'] is None:row['TotalCharges']='0'
            c=Customer(code=row['customerID'],profile=Profile.model_validate({k:row[k] for k in FEATURES}).model_dump())
            db.add(c);db.flush()
            if MODEL and int(row['customerID'].split('-')[-1])<=62:predict(db,c)
        db.commit()
@asynccontextmanager
async def lifespan(app):
    global MODEL
    Base.metadata.create_all(engine)
    if MODEL_FILE.exists():MODEL=joblib.load(MODEL_FILE)
    seed()
    yield
app=FastAPI(title='TelcoSmart API',version='1.0.0',description='Collecte, Analytics, churn et fidélisation.',lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=ORIGINS,allow_credentials=False,allow_methods=['GET','POST','PATCH','DELETE','OPTIONS'],allow_headers=['Authorization','Content-Type'])
@app.exception_handler(IntegrityError)
async def integrity(request,exc):return JSONResponse(status_code=409,content={'detail':'Conflit: ressource existante ou contrainte relationnelle.'})
api=APIRouter(prefix='/api/v1')
analyst=roles('ANALYST','ADMIN'); agent=roles('USER','ADMIN'); admin=roles('ADMIN')
class Registration(BaseModel):
    email:str=Field(max_length=254)
    name:str=Field(min_length=2,max_length=100)
    password:str=Field(min_length=10,max_length=128)
class Credentials(BaseModel):
    email:str=Field(max_length=254)
    password:str=Field(max_length=128)
class NameChange(BaseModel):name:str=Field(min_length=2,max_length=100)
class RoleChange(BaseModel):role:Literal['USER','ANALYST','ADMIN']
@api.get('/health')
def health(db=Depends(get_db)):
    db.execute(select(1));return {'status':'ok','model':MODEL['version'] if MODEL else None,'demo':DEMO}
@api.post('/auth/register',status_code=201)
def register(body:Registration,db=Depends(get_db)):
    u=User(email=email_normalize(body.email),name=body.name,password_hash=ph.hash(body.password),role='USER');db.add(u);db.commit();return safe_user(u)
@api.post('/auth/login')
def sign_in(body:Credentials,request:Request,db=Depends(get_db)):
    return login(db,body.email,body.password,request)
@api.post('/auth/token')
def token(request:Request,form:OAuth2PasswordRequestForm=Depends(),db=Depends(get_db)):
    return login(db,form.username,form.password,request)
@api.post('/auth/logout')
def logout(pair=Depends(identity),db=Depends(get_db)):
    pair[1].revoked=True;db.commit();return {'ok':True}
@api.get('/users/me')
def me(u=Depends(current)):return safe_user(u)
@api.patch('/users/me')
def update_me(body:NameChange,u=Depends(current),db=Depends(get_db)):
    u.name=body.name;db.commit();return safe_user(u)
@api.get('/users')
def users(u=Depends(admin),db=Depends(get_db)):return [safe_user(x) for x in db.scalars(select(User).order_by(User.created_at)).all()]
@api.patch('/users/{id}/role')
def role(id:str,body:RoleChange,u=Depends(admin),db=Depends(get_db)):
    target=db.get(User,id)
    if not target:raise HTTPException(404,'Utilisateur introuvable')
    if target.id==u.id:raise HTTPException(400,'Vous ne pouvez pas modifier votre propre rôle')
    target.role=body.role;db.add(Audit(actor_id=u.id,action='role.updated',target=id));db.commit();return safe_user(target)
def dataset_access(db,id,u,write=False):
    d=db.get(Dataset,id)
    if not d:raise HTTPException(404,'Dataset introuvable')
    if u.role!='ADMIN' and d.owner_id!=u.id and (write or not d.shared):raise HTTPException(403,'Dataset non autorisé')
    return d
def dataset_summary(d):return {k:v for k,v in record(d).items() if k!='rows'} | {'row_count':len(d.rows),'column_count':len(d.columns)}
@api.get('/datasets')
def datasets(u=Depends(analyst),db=Depends(get_db)):
    q=select(Dataset).order_by(Dataset.created_at.desc())
    return [dataset_summary(d) for d in db.scalars(q).all() if u.role=='ADMIN' or d.shared or d.owner_id==u.id]
@api.post('/datasets',status_code=201)
async def import_dataset(title:str=Form(min_length=1,max_length=120),description:str=Form('',max_length=2000),category:str=Form('Autre',max_length=80),source:str=Form('Import utilisateur',max_length=200),file:UploadFile=File(),u=Depends(analyst),db=Depends(get_db)):
    raw=await file.read(5_000_001)
    if len(raw)>5_000_000:raise HTTPException(413,'CSV supérieur à 5 Mo')
    try:columns,rows=parse_csv(raw);result=analyze(rows,columns)
    except (UnicodeError,ValueError,csv.Error) as e:raise HTTPException(422,str(e))
    d=Dataset(title=title,description=description,category=category,source=source,owner_id=u.id,columns=columns,rows=rows)
    db.add(d);db.flush();db.add(Analysis(dataset_id=d.id,result=result));db.commit();return dataset_summary(d)
@api.get('/datasets/{id}/rows')
def rows(id:str,q:str='',filter_column:str='',filter_value:str='',sort:str='',descending:bool=False,offset:int=Query(0,ge=0),limit:int=Query(25,ge=1,le=100),u=Depends(analyst),db=Depends(get_db)):
    d=dataset_access(db,id,u);result=d.rows
    if q:result=[r for r in result if any(q.casefold() in str(v).casefold() for v in r.values())]
    if filter_column in d.columns and filter_value:result=[r for r in result if filter_value.casefold() in str(r.get(filter_column,'')).casefold()]
    if sort in d.columns:
        def sort_key(r):
            v=r.get(sort)
            try:return (0,float(v))
            except (TypeError,ValueError):return (1,str(v or '').casefold())
        result=sorted(result,key=sort_key,reverse=descending)
    return {'total':len(result),'columns':d.columns,'rows':result[offset:offset+limit]}
@api.get('/datasets/{id}/analysis')
def analysis(id:str,u=Depends(analyst),db=Depends(get_db)):
    d=dataset_access(db,id,u); a=db.scalar(select(Analysis).where(Analysis.dataset_id==d.id));return a.result if a else analyze(d.rows,d.columns)
@api.delete('/datasets/{id}')
def remove_dataset(id:str,u=Depends(analyst),db=Depends(get_db)):
    d=dataset_access(db,id,u,True)
    if d.shared:raise HTTPException(400,'Dataset de référence protégé')
    a=db.scalar(select(Analysis).where(Analysis.dataset_id==d.id))
    if a:db.delete(a);db.flush()
    db.delete(d);db.commit();return {'ok':True}
def get_customer(db,id):
    c=db.get(Customer,id)
    if not c:raise HTTPException(404,'Client introuvable')
    return c
def customer_view(db,c):
    p=db.scalar(select(Prediction).where(Prediction.customer_id==c.id,Prediction.revision==c.revision).order_by(Prediction.created_at.desc(),Prediction.id.desc()))
    return record(c)|{'latest_prediction':record(p) if p else None}
@api.get('/customers')
def customers(q:str='',contract:str='',offset:int=Query(0,ge=0),limit:int=Query(25,ge=1,le=200),u=Depends(current),db=Depends(get_db)):
    query=select(Customer).order_by(Customer.code)
    if q:query=query.where(Customer.code.ilike('%'+q+'%'))
    all_rows=db.scalars(query).all()
    if contract:all_rows=[c for c in all_rows if c.profile.get('Contract')==contract]
    return {'total':len(all_rows),'items':[customer_view(db,c) for c in all_rows[offset:offset+limit]]}
@api.post('/customers',status_code=201)
def create_customer(body:CustomerCreate,u=Depends(agent),db=Depends(get_db)):
    c=Customer(code=body.code,profile=body.profile.model_dump());db.add(c);db.flush()
    db.add(Outbox(event_type='customer.created',payload={'customer_id':c.id,'revision':c.revision,'profile':c.profile}));db.commit();return customer_view(db,c)
@api.get('/customers/{id}')
def customer(id:str,u=Depends(current),db=Depends(get_db)):return customer_view(db,get_customer(db,id))
@api.patch('/customers/{id}')
def update_customer(id:str,body:Profile,u=Depends(agent),db=Depends(get_db)):
    c=get_customer(db,id)
    c.profile=body.model_dump();c.revision+=1;c.updated_at=now()
    # Retire unresolved alerts linked to previous revisions.
    for a in db.scalars(select(Alert).where(Alert.customer_id==c.id,Alert.status.in_(['OPEN','IN_PROGRESS']))).all():a.status='SUPERSEDED'
    db.add(Outbox(event_type='customer.updated',payload={'customer_id':c.id,'revision':c.revision,'profile':c.profile}));db.commit();return customer_view(db,c)
@api.post('/customers/{id}/predict')
def request_prediction(id:str,u=Depends(current),db=Depends(get_db)):
    c=get_customer(db,id)
    # unique key ensures idempotence even when parallel clients retry.
    try:p=predict(db,c);db.commit()
    except IntegrityError:
        db.rollback();p=db.scalar(select(Prediction).where(Prediction.customer_id==c.id,Prediction.revision==c.revision,Prediction.model_version==MODEL['version']))
        if not p:raise
    return record(p)
@api.get('/customers/{id}/predictions')
def predictions(id:str,u=Depends(current),db=Depends(get_db)):
    get_customer(db,id);return [record(p) for p in db.scalars(select(Prediction).where(Prediction.customer_id==id).order_by(Prediction.created_at.desc())).all()]
@api.get('/models/metrics')
def metrics(u=Depends(current)):
    p=MODEL_FILE.parent/'metrics.json'
    if not p.exists():raise HTTPException(404,'Rapport ML absent')
    return json.loads(p.read_text(encoding='utf-8'))
class AlertUpdate(BaseModel):status:Literal['OPEN','IN_PROGRESS','RESOLVED']
@api.get('/alerts')
def alerts(status:str='',u=Depends(current),db=Depends(get_db)):
    q=select(Alert,Customer.code).join(Customer,Customer.id==Alert.customer_id).order_by(Alert.score.desc())
    if status:q=q.where(Alert.status==status)
    return [record(a)|{'customer_code':code} for a,code in db.execute(q).all()]
@api.patch('/alerts/{id}')
def change_alert(id:str,body:AlertUpdate,u=Depends(agent),db=Depends(get_db)):
    a=db.get(Alert,id)
    if not a:raise HTTPException(404,'Alerte introuvable')
    if a.status=='SUPERSEDED':raise HTTPException(409,'Alerte obsolète')
    a.status=body.status;db.add(Audit(actor_id=u.id,action='alert.updated',target=a.id));db.commit();return record(a)
class ActionCreate(BaseModel):
    customer_id:str
    alert_id:str|None=None
    kind:Literal['CALL','OFFER','TECH_SUPPORT','FOLLOW_UP']
    outcome:Literal['PENDING','CONTACTED','ACCEPTED','DECLINED','RESOLVED']
    notes:str=Field('',max_length=2000)
@api.post('/retention-actions',status_code=201)
def add_action(body:ActionCreate,u=Depends(agent),db=Depends(get_db)):
    get_customer(db,body.customer_id)
    if body.alert_id:
        a=db.get(Alert,body.alert_id)
        if not a or a.customer_id!=body.customer_id or a.status=='SUPERSEDED':raise HTTPException(422,'Alerte invalide pour ce client')
        a.status='RESOLVED' if body.outcome=='RESOLVED' else 'IN_PROGRESS'
    action=RetentionAction(**body.model_dump(),agent_id=u.id);db.add(action);db.flush();db.add(Outbox(event_type='retention.recorded',payload={'action_id':action.id,'customer_id':action.customer_id,'kind':action.kind,'outcome':action.outcome}));db.commit();return record(action)
@api.get('/retention-actions')
def actions(u=Depends(current),db=Depends(get_db)):
    q=select(RetentionAction,Customer.code).join(Customer,Customer.id==RetentionAction.customer_id).order_by(RetentionAction.created_at.desc())
    return [record(a)|{'customer_code':code} for a,code in db.execute(q).all()]
@api.get('/analytics/kpis')
def kpis(contract:str='',u=Depends(current),db=Depends(get_db)):
    cs=db.scalars(select(Customer)).all()
    if contract:cs=[c for c in cs if c.profile['Contract']==contract]
    ids={c.id for c in cs}; current_revs={c.id:c.revision for c in cs}
    latest={}
    for p in db.scalars(select(Prediction).order_by(Prediction.created_at,Prediction.id)).all():
        if current_revs.get(p.customer_id)==p.revision:latest[p.customer_id]=p
    alerts=[a for a in db.scalars(select(Alert)).all() if a.customer_id in ids and a.status in ['OPEN','IN_PROGRESS']]
    actions=[a for a in db.scalars(select(RetentionAction)).all() if a.customer_id in ids]
    groups=defaultdict(list)
    for c in cs:groups[c.profile['Contract']].append(c)
    segments=[{'contract':k,'customers':len(v),'scored':sum(c.id in latest for c in v),'high_risk':sum(c.id in latest and latest[c.id].score>latest[c.id].threshold for c in v)} for k,v in groups.items()]
    dates=Counter(a.created_at[:10] for a in actions);history=Counter(p.created_at[:10] for p in db.scalars(select(Prediction)).all() if p.customer_id in ids)
    historical=db.scalar(select(Dataset).where(Dataset.shared==True))
    hist=None
    if historical:
        rs=[r for r in historical.rows if not contract or r.get('Contract')==contract]
        labels=[r.get('Churn') for r in rs if r.get('Churn') in ['Yes','No']]
        hist={'rows':len(rs),'labeled':len(labels),'churn':sum(x=='Yes' for x in labels),'churn_rate':sum(x=='Yes' for x in labels)/len(labels) if labels else None,'source':historical.source}
    n=len(cs)
    risk_bins=[{'name':name,'count':sum(lo<=p.score<hi for p in latest.values())} for name,lo,hi in [('0–25 %',0,.25),('25–50 %',.25,.5),('50–75 %',.5,.75),('75–100 %',.75,1.000001)]]
    return {'customers':n,'scored':len(latest),'high_risk':sum(p.score>p.threshold for p in latest.values()),'open_alerts':len(alerts),'actions':len(actions),'avg_monthly':round(sum(c.profile['MonthlyCharges'] for c in cs)/n,2) if n else 0,'avg_tenure':round(sum(c.profile['tenure'] for c in cs)/n,1) if n else 0,'segments':segments,'risk_bins':risk_bins,'timeline':[{'date':d,'predictions':history[d],'actions':dates[d]} for d in sorted(set(dates)|set(history))],'historical':hist}
@api.get('/admin/status')
def status(u=Depends(admin),db=Depends(get_db)):
    return {'database':engine.dialect.name,'demo':DEMO,'model':MODEL['version'] if MODEL else None,'outbox_pending':db.scalar(select(func.count()).select_from(Outbox).where(Outbox.published==False)),'outbox_published':db.scalar(select(func.count()).select_from(Outbox).where(Outbox.published==True)),'audit':[record(a) for a in db.scalars(select(Audit).order_by(Audit.created_at.desc()).limit(25)).all()]}
app.include_router(api)
dist=ROOT/'frontend'/'dist'
if dist.exists():
    from fastapi.responses import FileResponse
    app.mount('/assets',StaticFiles(directory=dist/'assets'),name='assets')
    @app.get('/{path:path}',include_in_schema=False)
    def web(path:str):
        if path.startswith('api/'):raise HTTPException(404,'Route inconnue')
        return FileResponse(dist/'index.html')
else:
    @app.get('/')
    def home():return {'name':'TelcoSmart','docs':'/docs','web':'Build frontend or use Vite dev server.'}
