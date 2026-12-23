#!/usr/bin/env python3
import re
import sys
for line in sys.stdin:
    for word in re.findall(r'[a-z0-9]+', line.lower()):
        print(f'{word}\t1')
