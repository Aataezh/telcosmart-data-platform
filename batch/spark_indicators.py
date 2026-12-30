"""Optional Spark SQL indicators from archived business events."""
from pyspark.sql import SparkSession,functions as F
spark=SparkSession.builder.appName('TelcoSmartBatch').getOrCreate()
events=spark.read.parquet('hdfs://namenode:9000/telcosmart/events').dropDuplicates(['event_id'])
events.groupBy('event_type').count().orderBy('event_type').show(truncate=False)
pred=events.filter(F.col('event_type')=='prediction.completed').select(F.get_json_object('json','$.payload.score').cast('double').alias('score'),F.to_date('kafka_timestamp').alias('day'))
pred.groupBy('day').agg(F.count('*').alias('predictions'),F.avg('score').alias('mean_score')).orderBy('day').show()
spark.stop()
