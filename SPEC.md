# Spec

## Goal and user
This program examines forum posts within the Reddit manosphere. Each post will be classified into an agency level depending on the subcommunity in which it lives. Then, each post will be labeled as subliminally harmful or overtly threatening. The end goal is to accurately perform sentiment analysis by identifying keywords and key phrases that signal distinct, unambiguous indicators. 

## Input
`avfm.ndjson` `incels.ndjson` `love_shy.ndjson` `mgtow.ndjson` `pua_forum.ndjson` `red_pill_talk.ndjson` `rooshv.ndjson` `the_attraction.ndjson` 

## Output
- Cleaned fragments of datasets with original columns, plus `agency`, `subgroup`, `expcount`, `impcount`, `ambcount`, `vader_neg`, `vader_neu`, `vader_pos`, `vader_compound`, `taskb`, and `taskb_score`.
- Comparative visualizations to contextualize the Reddit manosphere discourse.

## Rules

### Classification process
The results from each of the sentiment analysis tools are generalized into three broad categories: overt, subliminal, and ambiguous. Ultimately, each post receives one `sentiment` value, or none. If a post meets more than one rule, the order overt, then subliminal, then ambiguous decides. Overt and subliminal cannot both apply, so the order only matters for posts that are also ambiguous. A post that meets no rule has an empty `sentiment`.

There are strict conjugation and alternative conditions for the output from each analysis tool. At least two of the conditions must be true together. 

| Sentiment | Definition | `lexmatcher`, `envader`, and `robertatizer` conditions | 
|---|---|---|
| Overt | Explicitly demeaning, insulting, dehumanizing, or expressing hostility toward women; Direct gendered insults or explicit claims of female inferiority. | `expcount` > `impcount` AND `vader_compound` ≤ -0.5 AND (`taskb` = 1. threats, plans to harm and incitement OR `taskb` = 2. derogation)|
| Subliminal | Communicates negative assumptions, contempt, or gender-based hostility indirectly through implication, stereotypes, coded language, or rhetorical framing; Presenting women as inherently manipulative or incapable of rational decision-making. | `impcount` > `expcount` AND (`taskb` = 3. animosity OR (`taskb` = 4. prejudiced discussions) |
| Ambiguous | Discusses gender, relationships, or manosphere terminology without expressing derogatory meaning. Criticizing a particular dating trend without generalizing about women. Includes unclear sentiment | `ambcount` > `expcount` AND `ambcount` > `impcount` |

## Requirements

### Unit requirements

**UR-1**: `lexmatcher` counts whole-string, case-insensitive matches under each term's subtlety.
| Test | Input | Expectation |
|---|---|---|
| UT-1.1 |	"Gamma GAMMA gamma", "gammas and gamma-ray", "regamma" | `ambcount` is 3, 0, 0, and the explicit and implicit counts are all 0 |
| UT-1.2 |	"Alpha ALPHAS alpha-male. Beta, betas and BETTAS. Gamma." and "nothing relevant here" | First text: 3 explicit, 3 implicit, 1 ambiguous. Second text: 0, 0, 0. |

**UR-2**: `envader` returns the four VADER scores in valid ranges. These use the real VADER and are skipped if it's not installed.
| Test | Input | Expectation |
|---|---|---|
| UT-2.1 |	Three texts with index 5, 6, 7: a loving one, a hateful one, and "The meeting is on Thursday." | Exactly the four columns in order, index kept, neg/neu/pos each 0 to 1 and summing to about 1, compound within -1 to 1 |
| UT-2.2 |	"I love this wonderful, amazing day!" and "I hate this terrible, awful thing." | Positive compound above 0.05, negative below -0.05, positive higher than negative |

**UR-3**: `robertatizer` returns the top Task B category and its probability. These use a stub in place of the model.
| Test | Input | Expectation |
|---|---|---|
| UT-3.1 | Stub answers 2. derogation at 0.81. Texts: 200 "a"s (index 10) and "short post" (index 11). Cap of 50 characters. | Columns taskb, taskb_score; index kept; both rows 2. derogation and 0.81; the model never sees more than 50 characters |
| UT-3.2 | Stub answers LABEL_1 at 0.6, with renaming LABEL_1 to derogation and add_taskb_score = False | Only a `taskb` column, with the value derogation |

### Functional requirements

**FR-1**: only the first 25% of rows are scored, rounded up.
| Test | Input | Expectation |
|---|---|---|
| FT-1.1 | A 40-row file  | 10 rows scored, ids 0 to 9, in order |
| FT-1.2 | A 1-row file and a 7-row file | 1 row and 2 rows |

**FR-2**: original columns kept, nine new ones appended.
| Test | Input | Expectation |
|---|---|---|
| FT-2.1 | A 20-row file with 8 original columns | Output columns are the 8 originals, then expcount, impcount, ambcount, the four vader_ columns, taskb, taskb_score |
| FT-2.2 | The same file |  The 5 scored rows have identical values in all 8 original columns |

**FR-3**: the lexicon comes from GitHub, with a clear error if missing.
| Test | Input | Expectation |
|---|---|---|
| FT-3.1 | A GitHub page link, plus a local server standing in for GitHub | The link becomes the raw.githubusercontent.com address, and the downloaded lexicon equals the local copy |
| FT-3.2 | A lexicon address the server doesn't have | FileNotFoundError whose message mentions 404|

## Performance budget 
Program must handle 5.93 GB of data in increments without exceeding available system memory. Each stage saves its result to disk, so later stages never re-read the raw data.

## In scope
- Information only within `raw` folder.
- Cleaned Reddit data for usability and clarity. 
- Sentiment analysis only for `text_posts`.
- Comparison of aggregate, not individual user, findings.

## Out of scope
- Finding correlation of Reddit usage to real-world violence. 
- Proving causation between Reddit activity and real-world violence. 
- Determining motives, characteristics, or true identities of individual users. 
- Tracking live updates or edits made to existing text posts. 
- Comparing individual Reddit users against other individuals.

## Pipeline architecture
This activity diagram maps the flow of subsequent functions and the output that each component hands off.
```
data/raw/*.ndjson  (8 files, tracked with Git LFS)
        │  downloaded once, cached in raw_cache/
        ▼
notebooks/data_cleaning.ipynb ──► ~/Downloads/cleaned/<subgroup>_clean.parquet
        │  first 25% of rows of each file, in file order
        ▼
notebooks/sentimentizer.ipynb ◄── data/complementary/customlex.csv
        │                          (repo copy, GitHub only if missing)
        └──► ~/Downloads/scored/<subgroup>_scored.parquet
        │
        ▼
notebooks/analysis.ipynb      applies the overt / subliminal / ambiguous rules
        ├──► output/<subgroup>_analyzed.parquet   scored columns + `sentiment`
        │                                         (local only, git-ignored: has post text and usernames)
        └──► output/aggregate/agg_*.parquet, agg_meta.json
                                                  (counts only, committed to GitHub)
        │
        ▼
output/dashboard.py           Streamlit dashboard, reads output/aggregate/
        │
        ▼
Streamlit Community Cloud     public app deployed from the GitHub repo

notebooks/testing.ipynb  ──►  loads code from the sentimentizer stage and tests it
```
