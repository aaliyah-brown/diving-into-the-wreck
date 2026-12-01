## Overview
Each of the four notebooks is dedicated to four steps: cleaning, sentiment analysis, testing, and data visualization.

## 1. `cleaning.ipynb`

This notebook primes the raw forum data.

- Downloads each forum's data file from this repository, once, and reuses the saved copy after that.
- Removes posts that have no text, and any post that appears more than once.
- Labels each post with the forum it came from and that forum's agency level, either "low" or "high", meaning how much control or self-determination its community expresses.
- Saves the cleaned data for each forum in a compact file format (parquet) that loads quickly, and prints a short report of how many posts were kept and removed per forum.
