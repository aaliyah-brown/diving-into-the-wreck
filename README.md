# diving-into-the-wreck
Text classifier and sentiment reader separating subliminal attitudes from overt ones within text posts of the Reddit manosphere. The three main approaches combines three tools:
1. **Lexicon** (semantics): A custom dictionary of vocabulary and phrases that capture coded language. 
2. **VADER** (semantics): A lexicon analyzer designed to recognize emotions and connotation within social media posts.
3. **RoBERTa** (pragmatics): NLP model that investigates nuances like tone, sarcasm, humor, and other implicature.

## Analytical goals
1. Quantify lingual toxicity by creating quantitative metrics.
2. Differentiate between overt and latent semantic patterns across subgroups.
3. Compare semantic patterns between high-agency (pua_forum, red_pill_talk, the_attraction) and low-agency (avfm, incels, love_shy, mgtow, rooshv) subgroups. 
5. Compare toxicity between high-agency subgroups and passive subgroups.

## Methodology
1. Data cleaning
3. Sentiment analysis
4. Case testing
5. Comparison and visualization

## Terminology
| Concept | Definition |
|---|---|
| Forum | A general discussion platform. |
| Subreddit | A community on Reddit united by a particular interest, hobby, ideology, or other cultural identity; each subreddit is moderated and subject to unique rules. |
| Thread | Themed conversation where community members discuss relevant ideas, reply to other comments, and upvote or downvote comments. |
| Sentiment | Concepts and definitions of words and phrases, primarily based on syntax and independent of context. |
| Semantics | Tone, emotion, and other implications derived from text. |
| Agency | Subgroup's general level of control, self-determination, or autonomy exhibited by its ideology, spanning anywhere from complete helplessness (black pill) to complete control (red pill); not to be confused with real life instances of violence commited by subgroup. |

## Repository structure
```
diving-into-the-wreck/
│
├── data/
│   ├── README.md
│   ├── complementary/
│   │   └── customlex.csv
│   │
│   └── raw/
│       ├── avfm.ndjson
│       ├── incels.ndjson
│       ├── love_shy.ndjson
│       ├── mgtow.ndjson
│       ├── pua_forum.ndjson
│       ├── red_pill_talk.ndjson
│       ├── rooshv.ndjson
│       └── the_attraction.ndjson
│
├── notebooks/
│   ├── cleaning.ipynb
│   ├── sentimentizer.ipynb
│   ├── testing.ipynb
│   └── analysis.ipynb
│
├── outputs/
│   ├── cleanedsets/
│   └── visualizations/
│
├── README.md
└── SPEC.md
```
