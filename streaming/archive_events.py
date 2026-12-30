"""Optional Spark Structured Streaming -> HDFS (raw Parquet)."""
import os
from pyspark.sql import SparkSession,functions as F
spark=SparkSession.builder.appName('TelcoSmartArchive').getOrCreate()
spark.sparkContext.setLogLevel('WARN')
raw=(spark.readStream.format('kafka').option('kafka.bootstrap.servers',os.getenv('KAFKA_BOOTSTRAP','kafka:9092'))
     .option('subscribe','telcosmart.events').option('startingOffsets','earliest').load())
events=raw.select(F.col('value').cast('string').alias('json'),F.col('timestamp').alias('kafka_timestamp'),F.col('partition'),F.col('offset')).select('*',F.get_json_object('json','$.event_id').alias('event_id'),F.get_json_object('json','$.type').alias('event_type')).filter(F.col('event_id').isNotNull())
# Raw at-least-once archive: duplicate event IDs are deduplicated in batch.
query=events.writeStream.format('parquet').outputMode('append').option('path','hdfs://namenode:9000/telcosmart/events').option('checkpointLocation','hdfs://namenode:9000/telcosmart/checkpoints/archive').start()
query.awaitTermination()
