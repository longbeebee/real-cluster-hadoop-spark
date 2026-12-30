#!/usr/bin/env bash
set -euo pipefail
engine=${1:?Usage: run-knn.sh mapreduce\|spark RUN_ID [TRAIN_HDFS] [QUERIES_HDFS] [K]}
run_id=${2:?Usage: run-knn.sh mapreduce\|spark RUN_ID [TRAIN_HDFS] [QUERIES_HDFS] [K]}
train=${3:-/demo/sentiment/v1/train.tsv}
queries=${4:-/demo/sentiment/v1/queries.tsv}
k=${5:-3}
pause=${KNN_DEMO_PAUSE_SECONDS:-0}
[[ $engine == mapreduce || $engine == spark ]] || { echo 'engine must be mapreduce or spark' >&2; exit 1; }
[[ $run_id =~ ^[a-zA-Z0-9_-]+$ ]] || { echo 'Invalid run ID' >&2; exit 1; }
[[ $k =~ ^[1-9][0-9]*$ ]] || { echo 'k must be a positive integer' >&2; exit 1; }
[[ $pause =~ ^([0-9]|[1-5][0-9]|60)$ ]] || { echo 'KNN_DEMO_PAUSE_SECONDS must be 0..60' >&2; exit 1; }
[[ $queries == */queries.tsv ]] || { echo 'Query path must end in /queries.tsv for distributed cache' >&2; exit 1; }
HADOOP_HOME=${HADOOP_HOME:-/opt/hadoop}
SPARK_HOME=${SPARK_HOME:-/opt/spark}
export JAVA_HOME=${JAVA_HOME:-/usr/lib/jvm/java-17-openjdk-amd64}
export HADOOP_CONF_DIR="$HADOOP_HOME/etc/hadoop"
root=$(cd "$(dirname "$0")/.." && pwd)
output="/demo/sentiment/output/$run_id/$engine"
query_uri=$queries
if [[ $queries == /* ]]; then
  default_fs=$("$HADOOP_HOME/bin/hdfs" getconf -confKey fs.defaultFS)
  query_uri="${default_fs%/}$queries"
fi
"$HADOOP_HOME/bin/hdfs" dfs -test -e "$train" || { echo 'Training data not found' >&2; exit 1; }
"$HADOOP_HOME/bin/hdfs" dfs -test -e "$queries" || { echo 'Query data not found' >&2; exit 1; }
if "$HADOOP_HOME/bin/hdfs" dfs -test -e "$output"; then echo "Output already exists: $output" >&2; exit 1; fi
if [[ $engine == mapreduce ]]; then
  streaming=$(find "$HADOOP_HOME/share/hadoop/tools/lib" -name 'hadoop-streaming-*.jar' -print -quit)
  [[ -n $streaming ]] || { echo 'Hadoop streaming jar not found' >&2; exit 1; }
  # Small synthetic data: force multiple input splits to demonstrate parallel map tasks.
  "$HADOOP_HOME/bin/hadoop" jar "$streaming" \
    -D mapreduce.job.name=SentimentKNN \
    -D mapreduce.job.maps=6 \
    -D mapreduce.input.fileinputformat.split.maxsize=2048 \
    -D mapreduce.job.reduces=1 \
    -files "$root/jobs/knn/mapper.py,$root/jobs/knn/reducer.py,$root/jobs/knn/common.py,$query_uri" \
    -cmdenv "KNN_K=$k" -cmdenv "KNN_DEMO_PAUSE_SECONDS=$pause" -mapper 'python3 mapper.py' -reducer 'python3 reducer.py' \
    -input "$train" -output "$output"
else
  "$SPARK_HOME/bin/spark-submit" --master yarn --deploy-mode cluster \
    --conf spark.executor.instances=3 --conf spark.executor.cores=1 \
    --conf "spark.executorEnv.KNN_DEMO_PAUSE_SECONDS=$pause" \
    --conf spark.executor.memory=512m --conf spark.driver.memory=512m \
    --py-files "$root/jobs/knn/common.py" "$root/jobs/knn/spark_knn.py" \
    "$train" "$query_uri" "$output" "$k"
fi
