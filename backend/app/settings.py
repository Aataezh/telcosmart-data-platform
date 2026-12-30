from pathlib import Path
import os, secrets, json
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / '.env')
RUNTIME = ROOT / 'runtime'
RUNTIME.mkdir(exist_ok=True)
DATABASE_URL = os.getenv('DATABASE_URL', f"sqlite:///{(RUNTIME/'telcosmart.db').as_posix()}")
DEMO = os.getenv('DEMO_MODE','true').lower() == 'true'
MODEL_FILE = Path(os.getenv('MODEL_FILE',str(ROOT/'models'/'churn.joblib')))
metrics_file=MODEL_FILE.parent/'metrics.json'
recommended=json.loads(metrics_file.read_text(encoding='utf-8')).get('recommended_threshold',0.75) if metrics_file.exists() else 0.75
THRESHOLD = float(os.getenv('ALERT_THRESHOLD') or str(recommended))
if not 0 <= THRESHOLD <= 1: raise ValueError('ALERT_THRESHOLD doit être entre 0 et 1')
secret_file=RUNTIME/'jwt.secret'
SECRET=os.getenv('JWT_SECRET')
if not SECRET:
    if not DEMO: raise RuntimeError('JWT_SECRET requis hors mode démo')
    if not secret_file.exists(): secret_file.write_text(secrets.token_urlsafe(48))
    SECRET=secret_file.read_text().strip()
if len(SECRET)<32: raise RuntimeError('JWT_SECRET trop court')
ORIGINS=os.getenv('CORS_ORIGINS','http://localhost:5173,http://127.0.0.1:5173').split(',')
