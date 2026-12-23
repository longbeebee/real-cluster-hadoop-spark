import re
import sys
from pyspark.sql import SparkSession
if len(sys.argv) != 3:
    raise SystemExit('Usage: spark_wordcount.py INPUT OUTPUT')
spark = SparkSession.builder.appName('DemoSparkWordCount').getOrCreate()
(spark.sparkContext.textFile(sys.argv[1])
 .flatMap(lambda line: re.findall(r'[a-z0-9]+', line.lower()))
 .map(lambda word: (word, 1))
 .reduceByKey(lambda a, b: a + b)
 .map(lambda pair: '%s\t%d' % pair)
 .saveAsTextFile(sys.argv[2]))
spark.stop()
