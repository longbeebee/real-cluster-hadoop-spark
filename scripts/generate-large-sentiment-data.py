#!/usr/bin/env python3
"""Create a deterministic synthetic load dataset, not a quality benchmark."""
import argparse
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--mib', type=int, default=300, help='minimum train file size in MiB')
parser.add_argument('--output-dir', type=Path, default=root / 'data/generated/sentiment-large')
args = parser.parse_args()
if args.mib < 1:
    parser.error('--mib must be positive')
seeds = []
for line in (root / 'data/sentiment/train.tsv').read_text(encoding='utf-8').splitlines():
    _, label, text = line.split('\t')
    seeds.append((label, text))
if not seeds:
    raise ValueError('Seed data is empty')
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
    stream.write((root / 'data/sentiment/queries.tsv').read_bytes())
print(f'train={train} bytes={size} rows={count}; queries={queries}')
print('Synthetic repeated examples: only for distributed load testing.')
