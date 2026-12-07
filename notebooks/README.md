# Overview
Each of the four notebooks is dedicated to four steps: cleaning, sentiment analysis, testing, and data visualization.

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
This notebook runs six unit tests and six functional tests.

## analysis.ipynb
This notebook applies the sentiment rules to the data from `sentimentizer.ipynb`. 
