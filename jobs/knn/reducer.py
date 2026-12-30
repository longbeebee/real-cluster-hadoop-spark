#!/usr/bin/env python3
import json
import os
import sys
sys.path.insert(0, os.getcwd())
from common import predict, top_candidates

k = int(os.environ.get('KNN_K', '3'))
if k < 1:
    raise ValueError('k must be positive')
current = None
best = []

def emit(key, candidates):
    label, votes, count = predict(candidates, k)
    print('%s\t%s\t%d\t%d' % (key, label, votes, count))

for row in sys.stdin:
    key, raw = row.rstrip('\n').split('\t', 1)
    if current is not None and key != current:
        emit(current, best)
        best = []
    current = key
    best = top_candidates(best + [json.loads(raw)], k)
if current is not None:
    emit(current, best)
