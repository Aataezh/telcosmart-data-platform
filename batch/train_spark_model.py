"""Optional MLlib experiment, separate from the production demo API.
Run with Spark 3.5.3; no metrics or HDFS model fabricated before execution.
"""
import argparse
from pyspark.sql import SparkSession,functions as F
from pyspark.ml import Pipeline
from pyspark.ml.feature import StringIndexer,OneHotEncoder,Imputer,VectorAssembler
from pyspark.ml.classification import LogisticRegression,RandomForestClassifier,GBTClassifier
from pyspark.ml.evaluation import BinaryClassificationEvaluator,MulticlassClassificationEvaluator
p=argparse.ArgumentParser()
p.add_argument('--csv',default='/app/data/telco_demo.csv')
p.add_argument('--model-path',default='hdfs://namenode:9000/telcosmart/models/spark_demo_v1')
a=p.parse_args()
spark=SparkSession.builder.appName('TelcoSmartSparkTraining').getOrCreate()
spark.sparkContext.setLogLevel('WARN')
num=['SeniorCitizen','tenure','MonthlyCharges','TotalCharges']
cat=['gender','Partner','Dependents','PhoneService','MultipleLines','InternetService','OnlineSecurity','OnlineBackup','DeviceProtection','TechSupport','StreamingTV','StreamingMovies','Contract','PaperlessBilling','PaymentMethod']
df=spark.read.option('header',True).csv(a.csv).dropDuplicates(['customerID']).filter(F.col('Churn').isin('Yes','No')).withColumn('label',F.when(F.col('Churn')=='Yes',1.0).otherwise(0.0))
for k in num:df=df.withColumn(k,F.trim(F.col(k)).cast('double'))
for k in cat:df=df.withColumn(k,F.coalesce(F.trim(F.col(k)),F.lit('UNKNOWN')))
train,val,test=df.randomSplit([.6,.2,.2],seed=42)
for name,part in [('train',train),('validation',val),('test',test)]:
    print(name,part.count());part.groupBy('label').count().show()
def pipeline(classifier):
    imputer=Imputer(inputCols=num,outputCols=[x+'_imputed' for x in num])
    indexers=[StringIndexer(inputCol=x,outputCol=x+'_idx',handleInvalid='keep') for x in cat]
    encoder=OneHotEncoder(inputCols=[x+'_idx' for x in cat],outputCols=[x+'_ohe' for x in cat],handleInvalid='keep')
    vector=VectorAssembler(inputCols=[x+'_imputed' for x in num]+[x+'_ohe' for x in cat],outputCol='features')
    return Pipeline(stages=[imputer]+indexers+[encoder,vector,classifier])
evaluator=BinaryClassificationEvaluator(metricName='areaUnderPR')
models={'LR':LogisticRegression(maxIter=50),'RF':RandomForestClassifier(numTrees=60,maxDepth=6,seed=42),'GBT':GBTClassifier(maxIter=35,maxDepth=3,seed=42)}
fitted={}
for name,clf in models.items():
    model=pipeline(clf).fit(train)
    ap=evaluator.evaluate(model.transform(val))
    fitted[name]=(ap,model)
    print('validation',name,'areaUnderPR',ap)
selected=max(fitted,key=lambda x:fitted[x][0])
model=fitted[selected][1]
pred=model.transform(test)
print('selected',selected,'test areaUnderPR',evaluator.evaluate(pred))
print('test ROC',BinaryClassificationEvaluator(metricName='areaUnderROC').evaluate(pred))
for metric in ['accuracy','f1','weightedPrecision','weightedRecall']:
    print(metric,MulticlassClassificationEvaluator(metricName=metric).evaluate(pred))
pred.groupBy('label','prediction').count().show()
# Fail rather than overwrite an existing artifact. Preserve source, model path and logs.
model.write().save(a.model_path)
print('Saved model',a.model_path)
spark.stop()
