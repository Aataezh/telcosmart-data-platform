import csv, io, math
import pandas as pd
from collections import Counter
from .profile import Profile, FEATURES
MAX_ROWS=20000
def parse_csv(raw):
    text=raw.decode('utf-8-sig')
    reader=csv.reader(io.StringIO(text),strict=True)
    headers=[h.strip() for h in next(reader,[])]
    if not headers or len(headers)>100 or len(set(headers))!=len(headers) or any(not h or len(h)>150 for h in headers):
        raise ValueError('En-têtes vides, dupliqués ou invalides (100 colonnes maximum).')
    rows=[]
    for row in reader:
        if not row or all(not c.strip() for c in row):continue
        if len(row)!=len(headers): raise ValueError(f'Ligne {reader.line_num}: nombre de colonnes incorrect.')
        if len(rows)>=MAX_ROWS: raise ValueError(f'Limite de {MAX_ROWS} lignes.')
        if any(len(c)>4096 for c in row): raise ValueError('Cellule trop longue.')
        rows.append({h:v.strip() or None for h,v in zip(headers,row)})
    if not rows: raise ValueError('CSV vide.')
    return headers,rows
def number(x):
    try:
        x=float(x)
        return x if math.isfinite(x) else None
    except (ValueError,TypeError):return None
def analyze(rows,columns):
    n=len(rows); m=len(columns); types={}; descriptions={}; nums={}; missing=0; valid=0; observed=0
    for col in columns:
        values=[r.get(col) for r in rows]; present=[x for x in values if x is not None and str(x).strip()!='']
        missing+=n-len(present); observed+=len(present)
        converted=[number(x) for x in present]
        is_numeric=bool(present) and sum(x is not None for x in converted)/len(present)>=.9
        if is_numeric:
            clean=[x for x in converted if x is not None]; s=pd.Series(clean,dtype='float64')
            nums[col]=[number(v) for v in values]; valid+=len(clean)
            q1,q3=s.quantile(.25),s.quantile(.75); iqr=q3-q1
            descriptions[col]={'type':'number','count':len(clean),'missing':n-len(present),'invalid':len(present)-len(clean),'sum':float(s.sum()),'mean':float(s.mean()),'min':float(s.min()),'max':float(s.max()),'outliers_iqr':int(((s<q1-1.5*iqr)|(s>q3+1.5*iqr)).sum())}
        else:
            valid+=len(present)
            descriptions[col]={'type':'category','count':len(present),'missing':n-len(present),'unique':len(set(map(str,present))),'top':[{'value':k,'count':v} for k,v in Counter(map(str,present)).most_common(8)]}
        types[col]=descriptions[col]['type']
    duplicates=n-len({tuple(str(r.get(c)) for c in columns) for r in rows})
    telco=set(FEATURES).issubset(columns)
    inconsistent=0; checked=0
    if telco:
        for row in rows:
            if any(row.get(c) is None for c in FEATURES):continue
            checked+=1
            try: Profile.model_validate({c:row[c] for c in FEATURES})
            except ValueError: inconsistent+=1
    completeness=100*(1-missing/max(n*m,1))
    validity=100*valid/max(observed,1)
    uniqueness=100*(1-duplicates/max(n,1))
    consistency=100*(1-inconsistent/checked) if checked else None
    weights={'completeness':.3,'validity':.3,'uniqueness':.2,'consistency':.2}
    dims={'completeness':completeness,'validity':validity,'uniqueness':uniqueness,'consistency':consistency}
    score=sum(v*weights[k] for k,v in dims.items() if v is not None)/sum(weights[k] for k,v in dims.items() if v is not None)
    if 'Churn' in columns: nums['Churn (Yes=1)']=[1 if r.get('Churn')=='Yes' else 0 if r.get('Churn')=='No' else None for r in rows]
    corr=pd.DataFrame(dict(list(nums.items())[:30])).corr() if nums else pd.DataFrame()
    corr_values=[[None if pd.isna(v) else round(float(v),3) for v in row] for row in corr.values]
    return {'rows':n,'columns':m,'types':types,'statistics':descriptions,'quality':{'score':round(score,2),'dimensions':{k:round(v,2) if v is not None else None for k,v in dims.items()},'missing_cells':missing,'duplicate_rows':duplicates,'inconsistent_rows':inconsistent,'consistency_checked_rows':checked,'note':'Pondérations 30/30/20/20; dimension non mesurable exclue et poids renormalisés. Validité numérique inférée, cohérence Telco vérifiée.'},'correlations':{'method':'Pearson (paires valides)','columns':list(corr.columns),'matrix':corr_values}}
