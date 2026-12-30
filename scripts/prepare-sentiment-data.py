#!/usr/bin/env python3
"""Convert the included UIT-VSFC train/test CSV splits to the KNN TSV contract."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data' / 'sentiment' / 'source'
OUTPUT = ROOT / 'data' / 'sentiment'
LABELS = {'positive', 'negative', 'neutral'}


def read_split(path):
    result = []
    with path.open(encoding='utf-8', newline='') as stream:
        for number, row in enumerate(csv.DictReader(stream), 2):
            text = ' '.join((row.get('text') or '').split())
            label = (row.get('label') or '').strip().lower()
            if label not in LABELS or not text:
                raise ValueError(f'{path}:{number}: invalid or empty row')
            result.append((text, label))
    if not result:
        raise ValueError(f'Empty dataset: {path}')
    return result


train = read_split(SOURCE / 'UIT-VSFC_train.csv')
test = read_split(SOURCE / 'UIT-VSFC_test.csv')
train_text = {text for text, _ in train}
overlap = train_text & {text for text, _ in test}
if overlap:
    raise ValueError(f'Train/test text overlap: {len(overlap)}')

(OUTPUT / 'train.tsv').write_text(
    ''.join(f'vsfc-train-{i:06d}\t{label}\t{text}\n'
            for i, (text, label) in enumerate(train, 1)), encoding='utf-8')
(OUTPUT / 'queries.tsv').write_text(
    ''.join(f'vsfc-test-{i:06d}\t{text}\t{label}\n'
            for i, (text, label) in enumerate(test, 1)), encoding='utf-8')

print(f'train={len(train)} rows; test={len(test)} rows; exact text overlap=0')
for name, rows in [('train', train), ('test', test)]:
    counts = {label: sum(row_label == label for _, row_label in rows) for label in sorted(LABELS)}
    print(f'{name} labels: ' + ', '.join(f'{label}={count}' for label, count in counts.items()))
