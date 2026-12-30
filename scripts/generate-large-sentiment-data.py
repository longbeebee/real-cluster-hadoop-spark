#!/usr/bin/env python3
"""Create a deterministic synthetic load dataset, not a quality benchmark."""
import argparse
import collections
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--mib', type=int, default=300, help='minimum train file size in MiB')
parser.add_argument('--queries-per-label', type=int, default=3,
                    help='number of test queries per label; kept small for load-test runtime')
parser.add_argument('--output-dir', type=Path, default=root / 'data/generated/sentiment-large')
args = parser.parse_args()
if args.mib < 1 or args.queries_per_label < 1:
    parser.error('--mib and --queries-per-label must be positive')
seeds = []
for line in (root / 'data/sentiment/train.tsv').read_text(encoding='utf-8').splitlines():
    _, label, text = line.split('\t')
    seeds.append((label, text))
if not seeds:
    raise ValueError('Seed data is empty')
query_groups = collections.defaultdict(list)
with (root / 'data/sentiment/queries.tsv').open(encoding='utf-8') as stream:
    for line in stream:
        ident, text, label = line.rstrip('\n').split('\t')
        if len(query_groups[label]) < args.queries_per_label:
            query_groups[label].append((ident, text, label))
queries_to_copy = [row for label in sorted(query_groups) for row in query_groups[label]]
if len(query_groups) != 3 or any(len(rows) != args.queries_per_label for rows in query_groups.values()):
    raise ValueError('Not enough test queries for every sentiment label')
out = args.output_dir
out.mkdir(parents=True, exist_ok=True)
train = out / 'train.tsv'
queries = out / 'queries.tsv'
if train.exists() or queries.exists():
    raise SystemExit('Output already exists; choose a different directory')
target = args.mib * 1024 * 1024
count = 0
size = 0
with train.open('xb') as stream:
    while size < target:
        batch = []
        for _ in range(4096):
            label, text = seeds[count % len(seeds)]
            line = f'large-{count:010d}\t{label}\t{text}\n'.encode('utf-8')
            batch.append(line)
            size += len(line)
            count += 1
            if size >= target:
                break
        stream.writelines(batch)
with queries.open('xb') as stream:
    stream.writelines(('\t'.join(row) + '\n').encode('utf-8') for row in queries_to_copy)
print(f'train={train} bytes={size} rows={count}; queries={queries}')
print(f'Load-test rows repeat the base corpus; test queries are a balanced {len(queries_to_copy)}-row sample.')
