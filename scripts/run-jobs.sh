#!/usr/bin/env bash
set -euo pipefail
HADOOP_HOME=${HADOOP_HOME:-/opt/hadoop}
SPARK_HOME=${SPARK_HOME:-/opt/spark}
export JAVA_HOME=${JAVA_HOME:-/usr/lib/jvm/java-17-openjdk-amd64}
export HADOOP_CONF_DIR="$HADOOP_HOME/etc/hadoop"
root=$(cd "$(dirname "$0")/.." && pwd)
run_id=${1:?Usage: run-jobs.sh UNIQUE_RUN_ID [HDFS_INPUT]}
input=${2:-/demo/input}
[[ $run_id =~ ^[a-zA-Z0-9_-]+$ ]] || { echo 'Invalid run ID' >&2; exit 1; }
streaming=$(find "$HADOOP_HOME/share/hadoop/tools/lib" -name 'hadoop-streaming-*.jar' -print -quit)
[[ -n $streaming ]] || { echo 'Hadoop streaming jar not found' >&2; exit 1; }
"$HADOOP_HOME/bin/hadoop" jar "$streaming" -D mapreduce.job.name=DemoMapReduceWordCount -files "$root/jobs/mapper.py,$root/jobs/reducer.py" -mapper 'python3 mapper.py' -reducer 'python3 reducer.py' -input "$input" -output "/demo/output/$run_id/mapreduce"
"$SPARK_HOME/bin/spark-submit" --master yarn --deploy-mode cluster --conf spark.executor.instances=2 --conf spark.executor.cores=1 --conf spark.executor.memory=512m --conf spark.driver.memory=512m "$root/jobs/spark_wordcount.py" "$input" "/demo/output/$run_id/spark"
