"""Deterministic kNN over Unicode word-presence vectors."""
import math
import re
import unicodedata
from collections import Counter
from functools import lru_cache

LABELS = {'positive', 'negative', 'neutral'}

@lru_cache(maxsize=4096)
def tokens(text):
    return frozenset(re.findall(r'[^\W_]+', unicodedata.normalize('NFC', text).casefold(), re.UNICODE))

@lru_cache(maxsize=8192)
def similarity(a, b):
    return len(a & b) / math.sqrt(len(a) * len(b)) if a and b else 0.0

def read_queries(path):
    queries = []
    seen = set()
    with open(path, encoding='utf-8') as f:
        for number, line in enumerate(f, 1):
            parts = line.rstrip('\n').split('\t')
            if len(parts) not in (2, 3) or not parts[0] or parts[0] in seen or (len(parts) == 3 and parts[2] not in LABELS) or not tokens(parts[1]):
                raise ValueError('Invalid query row %d' % number)
            seen.add(parts[0]); queries.append((parts[0], tokens(parts[1])))
    if not queries:
        raise ValueError('Empty query dataset')
    return queries

def parse_train(line):
    parts = line.rstrip('\n').split('\t')
    if len(parts) != 3 or not parts[0] or parts[1] not in LABELS or not tokens(parts[2]):
        raise ValueError('Invalid training row')
    return parts[0], parts[1], tokens(parts[2])

def top_candidates(candidates, k):
    return sorted(candidates, key=lambda c: (-c[0], c[1]))[:k]

def consider(best, candidate, k):
    """Keep the best k candidates; merging partition top-k is exact."""
    if len(best) < k or (-candidate[0], candidate[1]) < (-best[-1][0], best[-1][1]):
        return top_candidates(best + [candidate], k)
    return best

def predict(candidates, k):
    nearest = top_candidates(candidates, k)
    if len(nearest) < k:
        raise ValueError('Training data must have at least k records')
    if nearest[0][0] == 0:
        return 'unknown', 0, len(nearest)
    votes = Counter(c[2] for c in nearest)
    # Fixed alphabetical label order makes vote ties deterministic.
    label = min(votes, key=lambda x: (-votes[x], x))
    return label, votes[label], len(nearest)
