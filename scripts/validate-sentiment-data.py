#!/usr/bin/env python3
"""Validate the UTF-8 TSV data contract before uploading."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'jobs' / 'knn'))
from common import LABELS, parse_train, read_queries

if len(sys.argv) != 3:
    raise SystemExit('Usage: validate-sentiment-data.py TRAIN.tsv QUERIES.tsv')
ids = set()
labels = set()
texts = set()
with open(sys.argv[1], encoding='utf-8') as f:
    for line in f:
        ident, label, _ = parse_train(line)
        if ident in ids:
            raise ValueError('Duplicate training id: ' + ident)
        ids.add(ident)
        labels.add(label)
        texts.add(line.rstrip('\n').split('\t')[2])
queries = read_queries(sys.argv[2])
if len(ids) < 3 or labels != LABELS:
    raise ValueError('Need at least three training records and all labels')
with open(sys.argv[2], encoding='utf-8') as f:
    for line in f:
        ident, text, *_ = line.rstrip('\n').split('\t')
        if text in texts:
            print('Warning: exact train/query text overlap: ' + ident, file=sys.stderr)
print('Valid: %d training records, %d queries, labels=%s' % (len(ids), len(queries), ','.join(sorted(labels))))
