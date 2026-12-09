# Overview
Each of the four notebooks is dedicated to four steps: cleaning, preliminary sentiment analysis, case testing, and data visualization of aggregate scores.

## cleaning.ipynb
This notebook primes the raw forum data.
- Downloads each forum's data file from this repository, once, and reuses the saved copy after that.
- Removes posts that have no text, and any post that appears more than once.
- Labels each post with the forum it came from and that forum's agency level, either "low" or "high", meaning how much control or self-determination its community expresses.
- Saves the cleaned data for each forum in a compact file format (parquet) that loads quickly, and prints a short report of how many posts were kept and removed per forum.

## sentimentizer.ipynb
This notebook completes three levels of sentiment analysis.
- Reads `<forum>_clean.parquet` from `Downloads/cleaned`.
- Reads in `customlex.csv` and adds `expcount`, `impcount`, and `ambcount`, each capturing the number of times a term of each subtlety level appears in `text_post`.
- Performs [VADER](https://github.com/cjhutto/vadersentiment) sentiment analysis and adds `vader_neg`, `vader_neu`, `vader_pos`, and `vader_compound`, each scoring the degree of negative, neutral, positive, and overall connotation within `text_post`.
- Deploys a [RoBERTa](https://huggingface.co/lct-rug-2022/edos-2023-baseline-roberta-base-label_category) model trained on the [EDOS](https://github.com/rewire-online/edos) data set and adds `taskb` with the model's top label for each post. Task B categorizes `text_post` into four groups: 1. threats, plans to harm and incitement, 2. derogation, 3. animosity, and 4. prejudiced discussions.

## testing.ipynb
This notebook runs twelve tests and reports whether tests pass.
- Runs six unit tests for each lexicon scorer using made-up text posts, in-memory files, and `StubClassifier`, which imitates EDOS RoBERTa.
- Runs six functional to verify that pipeline ingests 25% of raw data from GitHub, maintains column structure, and adds new columns.

## analysis.ipynb
This notebook applies the sentiment rules to the data from `sentimentizer.ipynb`. 
- Reads scored parquet files from downloads and assigns `sentiment` value: `overt`, `subliminal`, `ambiguous`, or `NaN`.

| Value | Conditions |
|---|---|
| `overt` | `expcount > impcount` AND `vader_compound <= -0.5` AND Task B is 1 or 2 |
| `subliminal` | `impcount > expcount` AND Task B is 3 or 4 |
| `ambiguous` | `ambcount > expcount` AND `ambcount > impcount` |

- Evaluates posts with multiple sentiments in the priority order of `overt`, then `subliminal`, then `ambiguous`. 
- Writes two output files:
1. `output/<forum>_analyzed.parquet`: the scored columns plus `sentiment`, which are not committed to GitHub.
2. `output/aggregate/`: small count tables per forum, per agency level and per Task B
  category, plus a table of overlapping rules.

