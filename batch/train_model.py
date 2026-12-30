"""Train/compare classifiers, choose on validation AP; test only once afterwards."""
import argparse, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
import joblib, pandas as pd
from sklearn import __version__
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score,precision_score,recall_score,f1_score,roc_auc_score,average_precision_score,confusion_matrix
from app.profile import FEATURES, NUMERIC, CATEGORICAL
def evaluate(y,p,threshold=.5,strict=False):
    pred=(p>threshold) if strict else (p>=threshold)
    return {k:float(v) for k,v in {'accuracy':accuracy_score(y,pred),'precision':precision_score(y,pred,zero_division=0),'recall':recall_score(y,pred,zero_division=0),'f1':f1_score(y,pred,zero_division=0),'roc_auc':roc_auc_score(y,p),'average_precision':average_precision_score(y,p)}.items()} | {'confusion_matrix':confusion_matrix(y,pred,labels=[0,1]).tolist(),'threshold':threshold}
def train(path, output, source):
    df=pd.read_csv(path,skipinitialspace=True)
    df=df.drop_duplicates('customerID').copy()
    df=df[df.Churn.isin(['Yes','No'])]
    for col in NUMERIC: df[col]=pd.to_numeric(df[col],errors='coerce')
    X=df[FEATURES]; y=df.Churn.map({'No':0,'Yes':1})
    Xdev,Xtest,ydev,ytest=train_test_split(X,y,test_size=.2,stratify=y,random_state=42)
    Xtrain,Xval,ytrain,yval=train_test_split(Xdev,ydev,test_size=.25,stratify=ydev,random_state=42)
    candidates={'Logistic Regression':LogisticRegression(max_iter=1000,random_state=42),'Random Forest':RandomForestClassifier(n_estimators=120,max_depth=8,random_state=42,n_jobs=1),'Gradient Boosting':GradientBoostingClassifier(n_estimators=100,max_depth=2,random_state=42)}
    validation={}; fitted={}
    for name,est in candidates.items():
        prep=ColumnTransformer([('num',Pipeline([('impute',SimpleImputer(strategy='median')),('scale',StandardScaler())]),NUMERIC),('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('encode',OneHotEncoder(handle_unknown='ignore',sparse_output=False))]),CATEGORICAL)])
        pipe=Pipeline([('prep',prep),('classifier',est)])
        pipe.fit(Xtrain,ytrain); fitted[name]=pipe
        validation[name]=evaluate(yval,pipe.predict_proba(Xval)[:,1])
    selected=max(validation,key=lambda k:validation[k]['average_precision'])
    model=fitted[selected]
    pv=model.predict_proba(Xval)[:,1]
    recommended=max([i/100 for i in range(15,76,5)],key=lambda t:evaluate(yval,pv,t,True)['f1'])
    p=model.predict_proba(Xtest)[:,1]
    version='telcosmart-'+hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]+'-v1'
    report={'version':version,'source':source,'dataset_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'sklearn_version':__version__,'samples':len(df),'split':{'train':len(Xtrain),'validation':len(Xval),'test':len(Xtest)},'selected':selected,'selection_metric':'validation average precision','validation':validation,'test':evaluate(ytest,p),'recommended_threshold':recommended,'threshold_selection':'validation maximum F1, grid 0.15..0.75','alert_test':evaluate(ytest,p,recommended,True),'historical_threshold_test':evaluate(ytest,p,.75,True),'limitations':'Scores non calibrés; pas une preuve de performance réelle. Average precision ≠ intégrale PR trapézoïdale.'}
    output.mkdir(parents=True,exist_ok=True)
    joblib.dump({'model':model,'version':version,'features':FEATURES},output/'churn.joblib',compress=3)
    (output/'metrics.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--csv',type=Path,default=ROOT/'data'/'telco_demo.csv');p.add_argument('--output',type=Path,default=ROOT/'models');p.add_argument('--source',default='Données synthétiques TelcoSmart');a=p.parse_args()
    print(json.dumps(train(a.csv,a.output,a.source),indent=2,ensure_ascii=False))
