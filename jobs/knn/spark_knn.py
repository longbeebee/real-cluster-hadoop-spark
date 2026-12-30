#!/usr/bin/env python3
import os
import sys
import time
from pyspark import SparkFiles
from pyspark.sql import SparkSession
from common import consider, parse_train, predict, read_queries, similarity, top_candidates

if len(sys.argv) != 5:
    raise SystemExit('Usage: spark_knn.py TRAIN_HDFS QUERIES_HDFS OUTPUT_HDFS K')
train, query_path, output, raw_k = sys.argv[1:]
k = int(raw_k)
if k < 1:
    raise ValueError('k must be positive')
spark = SparkSession.builder.appName('SentimentKNN').getOrCreate()
sc = spark.sparkContext
sc.addFile(query_path)
query_filename = query_path.rsplit('/', 1)[-1]

def score_partition(rows):
    queries = read_queries(SparkFiles.get(query_filename))
    best = {query_id: [] for query_id, _ in queries}
    pause = int(os.environ.get('KNN_DEMO_PAUSE_SECONDS', '0'))
    first = True
    for row in rows:
        ident, label, words = parse_train(row)
        for query_id, query_words in queries:
            best[query_id] = consider(best[query_id], (similarity(words, query_words), ident, label), k)
        if first and pause:
            time.sleep(pause)
        first = False
    for query_id, candidates in best.items():
        for candidate in candidates:
            yield query_id, candidate

def formatted(item):
    query_id, candidates = item
    label, votes, count = predict(candidates, k)
    return '%s\t%s\t%d\t%d' % (query_id, label, votes, count)

(sc.textFile(train, minPartitions=6).mapPartitions(score_partition)
 .combineByKey(lambda value: [value],
               lambda acc, value: top_candidates(acc + [value], k),
               lambda a, b: top_candidates(a + b, k))
 .map(formatted).saveAsTextFile(output))
spark.stop()
