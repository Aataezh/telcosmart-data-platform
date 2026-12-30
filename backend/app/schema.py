from sqlalchemy import create_engine, String, Integer, Float, JSON, Boolean, ForeignKey, Text, UniqueConstraint, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from datetime import datetime, timezone
from uuid import uuid4
from .settings import DATABASE_URL

def uid(): return str(uuid4())
def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
class Base(DeclarativeBase): pass
class User(Base):
    __tablename__='users'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    email:Mapped[str]=mapped_column(String(254),unique=True,index=True)
    name:Mapped[str]=mapped_column(String(100))
    password_hash:Mapped[str]=mapped_column(Text)
    role:Mapped[str]=mapped_column(String(12),default='USER')
    created_at:Mapped[str]=mapped_column(String(32),default=now)
class SessionToken(Base):
    __tablename__='sessions'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
    expires_at:Mapped[int]=mapped_column(Integer)
    revoked:Mapped[bool]=mapped_column(Boolean,default=False)
class Dataset(Base):
    __tablename__='datasets'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    title:Mapped[str]=mapped_column(String(120))
    description:Mapped[str]=mapped_column(Text,default='')
    category:Mapped[str]=mapped_column(String(80))
    source:Mapped[str]=mapped_column(String(200))
    owner_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    created_at:Mapped[str]=mapped_column(String(32),default=now)
    rows:Mapped[list]=mapped_column(JSON,default=list)
    columns:Mapped[list]=mapped_column(JSON,default=list)
    shared:Mapped[bool]=mapped_column(Boolean,default=False)
class Customer(Base):
    __tablename__='customers'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    code:Mapped[str]=mapped_column(String(80),unique=True,index=True)
    profile:Mapped[dict]=mapped_column(JSON)
    observed_churn:Mapped[int|None]=mapped_column(Integer,nullable=True)
    created_at:Mapped[str]=mapped_column(String(32),default=now)
    updated_at:Mapped[str]=mapped_column(String(32),default=now)
    revision:Mapped[int]=mapped_column(Integer,default=1)
class Prediction(Base):
    __tablename__='predictions'
    __table_args__=(UniqueConstraint('customer_id','revision','model_version',name='uq_prediction_revision'),)
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    customer_id:Mapped[str]=mapped_column(ForeignKey('customers.id'),index=True)
    revision:Mapped[int]=mapped_column(Integer)
    profile:Mapped[dict]=mapped_column(JSON)
    model_version:Mapped[str]=mapped_column(String(100))
    score:Mapped[float]=mapped_column(Float)
    label:Mapped[int]=mapped_column(Integer)
    threshold:Mapped[float]=mapped_column(Float)
    created_at:Mapped[str]=mapped_column(String(32),default=now)
class Alert(Base):
    __tablename__='alerts'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    prediction_id:Mapped[str]=mapped_column(ForeignKey('predictions.id'),unique=True)
    customer_id:Mapped[str]=mapped_column(ForeignKey('customers.id'),index=True)
    score:Mapped[float]=mapped_column(Float)
    status:Mapped[str]=mapped_column(String(20),default='OPEN')
    created_at:Mapped[str]=mapped_column(String(32),default=now)
class RetentionAction(Base):
    __tablename__='retention_actions'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    customer_id:Mapped[str]=mapped_column(ForeignKey('customers.id'),index=True)
    alert_id:Mapped[str|None]=mapped_column(ForeignKey('alerts.id'),nullable=True)
    agent_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    kind:Mapped[str]=mapped_column(String(30))
    outcome:Mapped[str]=mapped_column(String(30))
    notes:Mapped[str]=mapped_column(Text)
    created_at:Mapped[str]=mapped_column(String(32),default=now)
class Analysis(Base):
    __tablename__='analysis_results'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    dataset_id:Mapped[str]=mapped_column(ForeignKey('datasets.id'),unique=True)
    result:Mapped[dict]=mapped_column(JSON)
    created_at:Mapped[str]=mapped_column(String(32),default=now)
class Outbox(Base):
    __tablename__='outbox_events'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    event_type:Mapped[str]=mapped_column(String(80))
    payload:Mapped[dict]=mapped_column(JSON)
    published:Mapped[bool]=mapped_column(Boolean,default=False,index=True)
    created_at:Mapped[str]=mapped_column(String(32),default=now)
class Audit(Base):
    __tablename__='audit_logs'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    actor_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    action:Mapped[str]=mapped_column(String(80))
    target:Mapped[str]=mapped_column(String(100))
    created_at:Mapped[str]=mapped_column(String(32),default=now)
engine=create_engine(DATABASE_URL,connect_args={'check_same_thread':False} if DATABASE_URL.startswith('sqlite') else {},pool_pre_ping=True)
if DATABASE_URL.startswith('sqlite'):
    @event.listens_for(engine,'connect')
    def foreign_keys(conn, _):
        conn.execute('PRAGMA foreign_keys=ON')
SessionLocal=sessionmaker(bind=engine,expire_on_commit=False)
def get_db():
    with SessionLocal() as db: yield db
def record(obj):
    return {c.name:getattr(obj,c.name) for c in obj.__table__.columns}
