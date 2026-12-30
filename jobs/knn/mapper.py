#!/usr/bin/env python3
import json
import os
import sys
import time
sys.path.insert(0, os.getcwd())
from common import consider, parse_train, read_queries, similarity

queries = read_queries('queries.tsv')
k = int(os.environ.get('KNN_K', '3'))
if k < 1:
    raise ValueError('k must be positive')
best = {query_id: [] for query_id, _ in queries}
pause = int(os.environ.get('KNN_DEMO_PAUSE_SECONDS', '0'))
first = True
for row in sys.stdin:
    ident, label, words = parse_train(row)
    for query_id, query_words in queries:
        best[query_id] = consider(best[query_id], (similarity(words, query_words), ident, label), k)
    if first and pause:
        time.sleep(pause)
    first = False
for query_id, candidates in best.items():
    for candidate in candidates:
        print(query_id + '\t' + json.dumps(candidate, ensure_ascii=False, separators=(',', ':')))
