#!/usr/bin/env python3
import sys
current = None
total = 0
for line in sys.stdin:
    word, count = line.rstrip('\n').split('\t', 1)
    if current is not None and word != current:
        print(f'{current}\t{total}')
        total = 0
    current = word
    total += int(count)
if current is not None:
    print(f'{current}\t{total}')
