# UIT-VSFC sentiment data

This directory contains the UIT-VSFC Vietnamese Students' Feedback Corpus,
distributed as two separate CSV source splits and converted TSV files consumed
by the Hadoop Streaming and Spark KNN jobs.

- Train: 11,426 labeled sentences (`source/UIT-VSFC_train.csv` and `train.tsv`).
- Test: 3,166 labeled sentences (`source/UIT-VSFC_test.csv` and `queries.tsv`).
- Labels: `positive`, `negative`, and `neutral`.
- Train/test exact-text overlap: 0.
- Class counts are intentionally imbalanced: train 5,643 positive / 5,325
  negative / 458 neutral; test 1,590 positive / 1,409 negative / 167 neutral.

The raw CSV files come from the [`ura-hcmut/UIT-VSFC` Hugging Face dataset](https://huggingface.co/datasets/ura-hcmut/UIT-VSFC), a copy of the UIT-VSFC corpus. The dataset page specifies **CC BY-NC-SA 4.0**. The included converted TSV files are adaptations under the same license. Keep this attribution and license with copies or adaptations; commercial use is not permitted by this license.

Original work to cite:

Kiet Van Nguyen, Vu Duc Nguyen, Phu Xuan-Vinh Nguyen, Tham Thi-Hong Truong,
and Ngan Luu-Thuy Nguyen. “UIT-VSFC: Vietnamese Students’ Feedback Corpus for
Sentiment Analysis.” 2018 10th International Conference on Knowledge and
Systems Engineering (KSE 2018), Ho Chi Minh City, Vietnam.

Regenerate the TSV files from the included source splits with:

```bash
python3 scripts/prepare-sentiment-data.py
```

The dataset represents student feedback about education. It is a labeled,
varied Vietnamese sentiment benchmark, not a representative sample of every
Vietnamese text domain or of customer reviews.
