import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'jobs' / 'knn'))
from common import consider, parse_train, predict, similarity, tokens, top_candidates

class SentimentKnnTests(unittest.TestCase):
    def test_normalization_and_zero_overlap(self):
        self.assertEqual(tokens('HÀI lòng'), tokens('ha\u0300i LÒNG'))
        self.assertEqual(similarity(tokens('tốt'), tokens('xấu')), 0.0)
        self.assertEqual(predict([(0.0, 'a', 'positive')], 1), ('unknown', 0, 1))

    def test_ties_and_not_enough_neighbours(self):
        candidates = [(0.8, 'b', 'positive'), (0.8, 'a', 'negative')]
        self.assertEqual(predict(candidates, 2), ('negative', 1, 2))
        with self.assertRaises(ValueError):
            predict(candidates, 3)

    def test_merge_top_k_matches_brute_force_for_dataset(self):
        rows = [parse_train(line) for line in (ROOT / 'data/sentiment/train.tsv').read_text(encoding='utf-8').splitlines()]
        for line in (ROOT / 'data/sentiment/queries.tsv').read_text(encoding='utf-8').splitlines():
            _, text, _ = line.split('\t')
            q = tokens(text)
            candidates = [(len(q & words) / math.sqrt(len(q)*len(words)), ident, label)
                          for ident, label, words in rows]
            expected = sorted(candidates, key=lambda x: (-x[0], x[1]))[:3]
            partials = [top_candidates(candidates[i::6], 3) for i in range(6)]
            merged = []
            for part in partials:
                merged = top_candidates(merged + part, 3)
            self.assertEqual(merged, expected)
            self.assertEqual(predict(merged, 3), predict(expected, 3))
            incremental = []
            for candidate in reversed(candidates):
                incremental = consider(incremental, candidate, 3)
            self.assertEqual(incremental, expected)

    def test_streaming_mapper_reducer_cache_symlinks(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            for name in ('mapper.py', 'reducer.py', 'common.py'):
                (work / name).symlink_to(ROOT / 'jobs/knn' / name)
            (work / 'queries.tsv').write_text('q1\ttuyệt vời\nq2\txyzabc\n', encoding='utf-8')
            train = 'a\tpositive\ttuyệt vời\nb\tnegative\ttệ quá\nc\tpositive\trất tuyệt\n'
            env = {**os.environ, 'KNN_K': '3', 'PYTHONPATH': ''}
            m = subprocess.run([sys.executable, 'mapper.py'], input=train, text=True, capture_output=True, cwd=work, env=env, check=True)
            sorted_rows = ''.join(sorted(m.stdout.splitlines(keepends=True)))
            reduced = subprocess.run([sys.executable, 'reducer.py'], input=sorted_rows, text=True, capture_output=True, cwd=work, env=env, check=True)
            self.assertEqual(reduced.stdout.splitlines(), ['q1\tpositive\t2\t3', 'q2\tunknown\t0\t3'])

if __name__ == '__main__':
    unittest.main()
