# Data

The data sets captures hundreds of thousands of Reddit posts within anti-feminist forums capturing fifty-six subreddit communities and spanning from 2005 to 2018. The data lives on [Zenodo](https://zenodo.org/records/4007913). The properties of `sentiment`, `agency`, and `subgroup` are derived from the initial twelve key-value pairs.

## Dictionary
| Key | Description | Value | Type | Example |
|---|---|---|---|---|
| `author` | username | | string | artlone |
| `crawled_at` | date and time of extrapolation | | date/time | 2019-06-24 16:07:18.594158 |
| `date_post` | date and time of post | | date/time | 2015-11-20 20:49:46 |
| `id_post` | unique post identifier | | integer | 17452 |
| `id_post_interaction` | other posts quoting this post | | list | [] |
| `joined_author` | date author joined | | date/time | 2014-07-01 00:00:00 |
| `links` | external url within post | | list | [["http","freebeacon.com","\/blog\/hillary-clinton-sting\/"]["http","freebeacon.com","\/blog\/hillary-clinton-sting\/"]] |
| `messages_author` | number of author's messages | | integer | 47.0 |
| `number_post` | number of posts within thread | | integer | 1 |
| `resume_author` | author biography | | string | null |
| `text_post` | main text in post | | string | I just thought I'd share this. It sure made me laugh: http:\/\/freebeacon.com\/blog\/hillary-clinton-sting\/  |
| `thread` | url for discussion | | string | https:\/\/d2ec906f9aea-003845.vbulletin.net\/forum\/avfm-central\/the-avfm-lounge\/17452-prominent-grandmother |
| `agency` | level of initiative that subcommunity tends to exhibit | low, high | string | |
| `subgroup` | subgroup of manosphere | avfm, incels, love_shy, mgtow, pua_forum, red_pill_talk, rooshv, the_attraction | string | |
| `expcount` | matches of explicit lexicon terms (the term and variants columns of customlex.csv) in `text_post` | [0, ∞] | integer | |
| `impcount` | matches of implicit lexicon terms (the term and variants columns of customlex.csv) in `text_post` | [0, ∞] | integer |
| `ambcount` | matches of ambiguous lexicon terms (the term and variants columns of customlex.csv) in `text_post`| [0, ∞] | integer |
| `vader_neg` | proportion of the post VADER reads as negative | [0, 1] | float |
| `vader_neu` | proportion of the post VADER reads as neutral | [0, 1] | float |
| `vader_pos` | proportion of the post VADER reads as positive | [0, 1] | float |
| `vader_compound` | overall VADER score, from most negative to most positive | [0, 1] | float |
| `taskb` | EDOS category that model finds most probable | 1. threats, plans to harm and incitement, 2. derogation, 3. animosity, 4. prejudiced discussions | string |
| `taskb_score` | RoBERTa model's probability for that its category | [0, 1] | float |

## Lexicon
The custom lexicon dictionary is derived from:
- A [Harvard](https://dataverse.harvard.edu/file.xhtml?fileId=10491464&version=4.0) study on the online presence of incels
- An [Erasmus University Rotterdam](https://www.tandfonline.com/doi/full/10.1080/01639625.2026.2699916#d1e1076) study on language of dehumanization, and
- A [UN Women](https://www.unwomen.org/en/articles/glossary/glossary-the-manosphere) glossary.
