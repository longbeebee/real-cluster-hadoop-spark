#!/usr/bin/env python3
"""Compare query labels with one Hadoop or Spark output read from stdin."""
import collections
import sys
if len(sys.argv) != 2:
    raise SystemExit('Usage: hdfs dfs -cat .../part-* | python3 evaluate-knn.py queries.tsv')
expected = {}
with open(sys.argv[1], encoding='utf-8') as f:
    for line in f:
        qid, _, label = line.rstrip('\n').split('\t')
        if qid in expected:
            raise ValueError('Duplicate query id: ' + qid)
        expected[qid] = label
actual = {}
for line in sys.stdin:
    qid, label, votes, neighbours = line.rstrip('\n').split('\t')
    if qid in actual:
        raise ValueError('Duplicate prediction: ' + qid)
    actual[qid] = (label, int(votes), int(neighbours))
if not expected or set(actual) != set(expected):
    raise ValueError('Missing or extra query predictions: ' + str(set(expected) ^ set(actual)))
correct = collections.Counter()
totals = collections.Counter(expected.values())
for qid in sorted(expected):
    label, votes, neighbours = actual[qid]
    correct[expected[qid]] += label == expected[qid]
    print(f'{qid}\texpected={expected[qid]}\tpredicted={label}\tvotes={votes}/{neighbours}')
print('accuracy: %d/%d' % (sum(correct.values()), len(expected)))
for label in sorted(totals):
    print('%s recall: %d/%d' % (label, correct[label], totals[label]))
