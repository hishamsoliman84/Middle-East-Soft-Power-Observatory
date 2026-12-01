# Middle East Soft Power Observatory

A monthly index of soft presence for eight Middle East countries (UAE, Saudi Arabia, Qatar, Türkiye, Egypt, Israel, Iran, Morocco), with a public interactive website. It updates itself once a month and costs nothing to run.

> **Status:** `data/indicators.json` currently holds **synthetic sample data** so the site works out of the box. The first pipeline run replaces it with real data and removes the "sample data" notice automatically.

## What's in this folder

| Path | What it is |
| --- | --- |
| `index.html` | The whole website: charts, weight sliders, country profiles, English/Arabic toggle, CSV download. No build step. |
| `data/indicators.json` | Monthly values per country and pillar. Written by the pipeline. |
| `data/events.json` | Hand-curated events log (English + Arabic). Edit by hand. |
| `data/tourism.csv`, `data/sport_events.csv` | Monthly figures with no API. Filled in by hand. |
| `pipeline.py` | Pulls GDELT, Wikipedia, OpenAlex and IATI, and writes `data/indicators.json`. Standard library only. |
| `.github/workflows/monthly-update.yml` | Runs the pipeline on the 5th of every month and saves the result. |

## Set up (about 30 minutes, once)

1. **Create a GitHub repository** (a college organisation is best) and upload everything in this folder, including the hidden `.github` folder.
2. **Turn on the website:** Settings → Pages → Source: *Deploy from a branch* → Branch: `main`, folder `/ (root)`. The site appears at `https://<org>.github.io/<repo>/` within a minute or two.
3. **Allow the job to save data:** Settings → Actions → General → Workflow permissions → *Read and write permissions*.
4. **Optional, for the aid pillar:** get a free key at the IATI developer portal, then Settings → Secrets and variables → Actions → New secret named `IATI_API_KEY`. Check the donor-agency codes in `pipeline.py` (search for `NOTE`). Without a key the aid pillar is skipped and the other weights carry the score.
5. **First run:** Actions → *Monthly data update* → *Run workflow*. It backfills from January 2024 and takes 10–20 minutes.
6. **Optional custom address:** ask college IT for a subdomain and add it under Settings → Pages → Custom domain.

## Every month (about 15 minutes)

1. Before the 5th, add last month's rows to `data/tourism.csv` and `data/sport_events.csv` (edit them in GitHub's web editor):

   ```
   month,iso3,value
   2026-11,ARE,2150000
   2026-11,SAU,2400000
   ```

   - Tourism: international arrivals for the month. Where a country hasn't published yet, use airport international passengers and note it in the commit message.
   - Sport and events: points for events hosted that month, e.g. 10 for a World Cup or Olympics, 5 for a continental championship or F1 race, 2 for other international events.
2. Add any major events to `data/events.json`, with an Arabic line in `event_ar`.
3. The job runs on the 5th. Check the Actions tab shows a green tick, then open the site.

If a run fails, GitHub emails the repository owner and the site keeps the last good data. *Run workflow* retries it.

## Once a year

When a new Elcano Global Presence Index edition is published, compare its soft-presence scores with the annual averages of each pillar here, and adjust `DEFAULT_W` in `index.html` so the monthly composite tracks Elcano as closely as it can. Record the new weights and date in the method section.

## Run it on your own computer

```bash
python pipeline.py            # fetch real data (needs internet)
python -m http.server 8000    # then open http://localhost:8000
```

Opening `index.html` by double-clicking won't load the data, because browsers block local file reads. Use the server command above.

## Method in brief

Each month, every pillar is turned into a z-score across the eight countries, combined with the weights (media volume 15%, media tone 15%, digital attention 15%, tourism 15%, sport and events 10%, aid 15%, science 15%), and rescaled to mean 50 and standard deviation 10. Scores are relative to the group, so a country can fall because others rose. Attention is not attraction: media tone partly corrects for negative coverage, but not fully.
