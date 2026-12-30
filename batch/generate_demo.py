"""Synthetic, reproducible Telco-like data; no personal or IBM data."""
from pathlib import Path
import csv, math, random
R=random.Random(42)
ROOT=Path(__file__).resolve().parents[1]
def yn(p=.5): return 'Yes' if R.random()<p else 'No'
def generate(n=1800):
    for i in range(n):
        tenure=R.randint(0,72)
        contract=R.choices(['Month-to-month','One year','Two year'],[.57,.24,.19])[0]
        internet=R.choices(['Fiber optic','DSL','No'],[.44,.35,.21])[0]
        phone=yn(.9)
        services={name:yn(.42) if internet!='No' else 'No internet service' for name in ['OnlineSecurity','OnlineBackup','DeviceProtection','TechSupport','StreamingTV','StreamingMovies']}
        charge=round(max(15,R.gauss(80 if internet=='Fiber optic' else 55 if internet=='DSL' else 23,12)),2)
        total=round(charge*tenure*R.uniform(.9,1.08),2)
        payment=R.choice(['Electronic check','Mailed check','Bank transfer (automatic)','Credit card (automatic)'])
        logit=-1.25 + 1.15*(contract=='Month-to-month')+.65*(internet=='Fiber optic')+.52*(payment=='Electronic check')-.024*tenure-.65*(services['TechSupport']=='Yes')+.012*(charge-60)
        churn=yn(1/(1+math.exp(-logit)))
        yield {'customerID':f'DEMO-{i+1:05d}','gender':R.choice(['Female','Male']),'SeniorCitizen':R.choice([0,0,0,1]),'Partner':yn(),'Dependents':yn(.3),'tenure':tenure,'PhoneService':phone,'MultipleLines':yn(.45) if phone=='Yes' else 'No phone service','InternetService':internet,**services,'Contract':contract,'PaperlessBilling':yn(.65),'PaymentMethod':payment,'MonthlyCharges':charge,'TotalCharges':total,'Churn':churn}
def main():
    rows=list(generate())
    # deliberately missing cells demonstrate data quality; training imputes them.
    for row in rows[::159]: row['TotalCharges']=''
    p=ROOT/'data'/'telco_demo.csv'
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(f'{len(rows)} lignes synthétiques: {p}')
if __name__=='__main__': main()
