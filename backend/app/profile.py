from pydantic import BaseModel, Field, model_validator
from typing import Literal
YesNo=Literal['Yes','No']
Service=Literal['Yes','No','No internet service']
class Profile(BaseModel):
    gender:Literal['Female','Male']='Female'
    SeniorCitizen:int=Field(0,ge=0,le=1)
    Partner:YesNo='No'
    Dependents:YesNo='No'
    tenure:int=Field(ge=0,le=1200)
    PhoneService:YesNo='Yes'
    MultipleLines:Literal['Yes','No','No phone service']='No'
    InternetService:Literal['DSL','Fiber optic','No']='Fiber optic'
    OnlineSecurity:Service='No'
    OnlineBackup:Service='No'
    DeviceProtection:Service='No'
    TechSupport:Service='No'
    StreamingTV:Service='No'
    StreamingMovies:Service='No'
    Contract:Literal['Month-to-month','One year','Two year']='Month-to-month'
    PaperlessBilling:YesNo='Yes'
    PaymentMethod:Literal['Electronic check','Mailed check','Bank transfer (automatic)','Credit card (automatic)']='Electronic check'
    MonthlyCharges:float=Field(ge=0,le=100000,allow_inf_nan=False)
    TotalCharges:float=Field(ge=0,le=100000000,allow_inf_nan=False)
    @model_validator(mode='after')
    def consistency(self):
        for field in ['OnlineSecurity','OnlineBackup','DeviceProtection','TechSupport','StreamingTV','StreamingMovies']:
            value=getattr(self,field)
            if (self.InternetService=='No') != (value=='No internet service'):
                raise ValueError('Services internet incohérents: '+field)
        if (self.PhoneService=='No') != (self.MultipleLines=='No phone service'):
            raise ValueError('Service téléphonique incohérent')
        return self
class CustomerCreate(BaseModel):
    code:str=Field(min_length=1,max_length=80,pattern=r'^[A-Za-z0-9_-]+$')
    profile:Profile
FEATURES=list(Profile.model_fields)
NUMERIC=['SeniorCitizen','tenure','MonthlyCharges','TotalCharges']
CATEGORICAL=[x for x in FEATURES if x not in NUMERIC]
