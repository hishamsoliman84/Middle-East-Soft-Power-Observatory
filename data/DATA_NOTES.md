# Notes on hand-entered data

Compiled 5 December 2026. Check and update these figures as new official releases come out.

## tourism.csv

Each country's **official annual total** for the year is entered in every month of that year, because no source publishes comparable *monthly* national figures for all eight countries. Within any one month all countries use the same kind of figure, so the comparison between them stays fair. Months in 2026 are left blank (tourism counts as missing, not zero) until full-year 2026 totals are published.

| Country | 2024 | 2025 | What the figure counts | Source |
| --- | --- | --- | --- | --- |
| UAE | 30.75M | 32.34M | Hotel guests, all emirates (includes domestic guests, so it overstates international arrivals) | Ministry of Economy and Tourism, via WAM / Gulf News |
| Saudi Arabia | 29.8M | 29.3M | Inbound international tourists (2024 derived from the reported -1.6% change) | Ministry of Tourism annual report 2025; OECD |
| Qatar | ~5.0M | 5.1M | Total visitor arrivals | Qatar Tourism annual report 2025 |
| Türkiye | 52.6M | 52.78M | Foreign arrivals (excludes Turkish citizens living abroad) | Ministry of Culture and Tourism |
| Egypt | 15.78M | ~19M | Tourist arrivals | Ministry of Tourism and Antiquities |
| Israel | 0.962M | 1.318M | Tourist entries | Central Bureau of Statistics / Ministry of Tourism |
| Iran | 7.4M | — | Foreign arrivals in Iranian year 1403 (Mar 2024–Mar 2025); no reliable 2025 total | Ministry of Cultural Heritage, Tourism and Handicrafts |
| Morocco | 17.4M | 19.8M | Arrivals including Moroccans living abroad (about half the total) | Ministry of Tourism |

Definitions differ (the UAE counts hotel guests, Morocco includes its diaspora). Treat the tourism pillar as indicative.

## sport_events.csv

Points per country per month for major international events hosted. A month with no event is 0. That is a real zero, not missing data.

- **5:** continental championships, FIFA youth World Cups, Formula 1 Grands Prix, world championships in major sports, multi-sport games
- **2:** other international events (tennis, golf, boxing, MotoGP, esports, club finals)

`sport_events_list.csv` lists every event behind the points. Events cancelled or moved in 2026 because of the regional war are **not** counted: the F1 Saudi Grand Prix, the Esports World Cup (moved to Paris), the WTA Finals (moved to Indian Wells) and the Finalissima in Qatar. The Qatar MotoGP is counted in November 2026, when it was actually held.
