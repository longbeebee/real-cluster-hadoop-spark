#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
HADOOP_HOME=${HADOOP_HOME:-/opt/hadoop}
export JAVA_HOME=${JAVA_HOME:-/usr/lib/jvm/java-17-openjdk-amd64}
data_dir=${2:-"$root/data/sentiment"}
train="$data_dir/train.tsv"
queries="$data_dir/queries.tsv"
python3 "$root/scripts/validate-sentiment-data.py" "$train" "$queries"
hdfs="$HADOOP_HOME/bin/hdfs"
target=${1:-/demo/sentiment/uit-vsfc-v1}
[[ "$target" == /demo/sentiment/* && "$target" != */ && "$target" != *'..'* ]] || { echo 'Use a versioned path under /demo/sentiment/' >&2; exit 1; }
"$hdfs" dfs -mkdir -p /demo/sentiment
if "$hdfs" dfs -test -e "$target"; then echo "Target already exists: $target" >&2; exit 1; fi
stage="${target}.upload-$(date -u +%Y%m%dT%H%M%SZ)-$$"
"$hdfs" dfs -mkdir "$stage"
# Failed uploads stay in their uniquely named staging directory for inspection.
for file in "$train" "$queries"; do
  name=$(basename "$file")
  "$hdfs" dfs -put "$file" "$stage/$name"
  local_hash=$(sha256sum "$file" | awk '{print $1}')
  remote_hash=$("$hdfs" dfs -cat "$stage/$name" | sha256sum | awk '{print $1}')
  [[ "$local_hash" == "$remote_hash" ]] || { echo "Checksum mismatch for $name" >&2; exit 1; }
  echo "$name SHA-256 $local_hash"
done
# Demo assumes one uploader; no concurrent publication to the same version path.
if "$hdfs" dfs -test -e "$target"; then echo "Target appeared during upload: $target" >&2; exit 1; fi
"$hdfs" dfs -mv "$stage" "$target"
echo "Published $target"
