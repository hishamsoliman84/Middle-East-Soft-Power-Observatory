# Middle East Soft Power Observatory

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25517649.svg)](https://doi.org/10.5281/zenodo.25517649)

A monthly index of soft presence for 11 Middle East countries (the six GCC states plus Türkiye, Egypt, Israel, Iran and Morocco), with a public interactive website. It updates itself once a month and costs nothing to run.

> **Status:** live on real data since December 2026, covering 11 countries from January 2024. 2026 tourism and aid totals are added in February and April 2027; Bahrain's news data are still missing, so its composite is partial.

## What's in this folder

| Path | What it is |
| --- | --- |
| `index.html` | The whole website: charts, weight sliders, country profiles, English/Arabic toggle, CSV download. No build step. |
| `data/indicators.json` | Monthly values per country and pillar. Written by the pipeline. |
| `data/events.json` | Hand-curated events log (English + Arabic). Edit by hand. |
| `data/tourism.csv`, `data/aid.csv` | Annual tourism arrivals and OECD aid figures, entered by hand (the year's total in each month). |
| `data/sport_events.csv`, `data/sport_events_list.csv` | Monthly sport-event points and the list of events behind them, entered by hand. |
| `data/DATA_NOTES.md` | Sources and definitions for every hand-entered figure. |
| `event_study.py` | The analysis behind the research article (tables and figures). |
| `pipeline.py` | Pulls GDELT, Wikipedia and OpenAlex, reads the hand-entered CSVs, and writes `data/indicators.json`. Standard library only. |
| `.github/workflows/monthly-update.yml` | Runs the pipeline on the 5th of every month and saves the result. |

## Set up (about 30 minutes, once)

1. **Create a GitHub repository** (a college organisation is best) and upload everything in this folder, including the hidden `.github` folder.
2. **Turn on the website:** Settings → Pages → Source: *Deploy from a branch* → Branch: `main`, folder `/ (root)`. The site appears at `https://<org>.github.io/<repo>/` within a minute or two.
3. **Allow the job to save data:** Settings → Actions → General → Workflow permissions → *Read and write permissions*.
4. **First run:** Actions → *Monthly data update* → *Run workflow*. It backfills from January 2024. GDELT often refuses requests from GitHub's shared servers (HTTP 429), so run it again until every country has news data; each run only asks for what is missing.
5. **Optional custom address:** ask college IT for a subdomain and add it under Settings → Pages → Custom domain.

## Every month (about 15 minutes)

1. Before the 5th, add last month's points to `data/sport_events.csv` and the events to `data/sport_events_list.csv`: 5 for a senior world or continental championship in an Olympic sport or cricket, a FIFA youth World Cup, a Formula 1 race or multi-sport games; 2 for other international events (see `data/DATA_NOTES.md`). A month with no listed event is 0. Check that recurring events already on the list are included again whenever they are held.
2. Add any major events to `data/events.json`, with an Arabic line in `event_ar`.
3. The job runs on the 5th. Check the Actions tab shows a green tick, then open the site.

If a run fails, GitHub emails the repository owner and the site keeps the last good data. *Run workflow* retries it.

## Once a year

- **February:** add the previous year's tourism totals to `data/tourism.csv` (same value in every month of that year).
- **April:** add the OECD's preliminary aid figures for the previous year to `data/aid.csv`.
- **Whenever Elcano publishes:** update the `EGPI` scores and the year in the benchmark section of `event_study.py`, rerun it, and update the correlation quoted here and in the website's method section.

## Run it on your own computer

```bash
python pipeline.py            # fetch real data (needs internet)
python -m http.server 8000    # then open http://localhost:8000
```

Opening `index.html` by double-clicking won't load the data, because browsers block local file reads. Use the server command above.

## Method in brief

Each month, every pillar is turned into a z-score across the countries covered, combined with the weights (media volume 15%, media tone 15%, digital attention 15%, tourism 15%, sport and events 10%, aid 15%, science 15%), and scored as 50 + 10 × the weighted average z-score, using the pillars available that month. The average score is therefore about 50, and the standard deviation across countries has ranged from 4.3 to 6.5 (January 2024 to November 2026); it is not rescaled to 10. A score based on less than 75% of the pillar weight available that month is marked with an asterisk as partial. The default weights are set by the author's judgement and benchmarked against the Elcano Global Presence Index, not fitted to it: 2025 averages have a Spearman rank correlation of 0.90 with Elcano's 2025 overall scores (10 countries, Bahrain excluded; Elcano's score also includes economic and military presence). `event_study.py` reproduces this and tests Elcano's own expert-survey weights. Scores are relative to the group, so a country can fall because others rose. Attention is not attraction: media tone partly corrects for negative coverage, but not fully.

## How to cite

Soliman, H. (2026). *Middle East Soft Power Observatory* (Version 1.0.1) [Data set and interactive]. Zenodo. https://doi.org/10.5281/zenodo.25517649

Later versions each get their own DOI on Zenodo; cite the version you used. Source code: https://github.com/hishamsoliman84/Middle-East-Soft-Power-Observatory GitHub's "Cite this repository" button (from `CITATION.cff`) gives the reference in APA and BibTeX.

## Authorship and AI use

The observatory was designed and is led by Hisham Soliman, who chose the countries and indicators, developed the crisis-diplomacy indicator and the research design, verified the hand-entered data against its sources (see `data/DATA_NOTES.md`), and interprets the results. Claude (Anthropic), an AI assistant, wrote the data pipeline, website and analysis code under his direction and compiled published tourism, aid and sport figures for verification.

## Licences

- **Code** (`pipeline.py`, `index.html`, `event_study.py`, workflow files): MIT licence, see `LICENSE`.
- **Data** (everything in `data/`): Creative Commons Attribution 4.0 (CC BY 4.0), see `data/LICENSE-DATA.md`. Reuse freely, with attribution.
