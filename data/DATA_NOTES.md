# Notes on hand-entered data

Compiled 5 December 2026; Oman, Kuwait and Bahrain added 8 December 2026. Check and update these figures as new official releases come out.

## tourism.csv

Each country's **official annual total** for the year is entered in every month of that year, because no source publishes comparable *monthly* national figures for all the countries covered. Within any one month all countries use the same kind of figure, so the comparison between them stays fair. Months in 2026 are left blank (tourism counts as missing, not zero) until full-year 2026 totals are published.

| Country | 2024 | 2025 | What the figure counts | Source |
| --- | --- | --- | --- | --- |
| UAE | 30.75M | 32.34M | Hotel guests, all emirates (includes domestic guests, so it overstates international arrivals) | Ministry of Economy and Tourism, via WAM / Gulf News |
| Saudi Arabia | 29.7M | 29.3M | Inbound international tourists | Ministry of Tourism annual statistical reports 2024 and 2025; OECD |
| Qatar | 5.08M | 5.1M | Total visitor arrivals. The 2024 count is the one published at year end (5,076,640); the 3.7% growth reported for 2025 implies a later revision to about 4.9M, but no revised count was found | Qatar Tourism |
| Türkiye | 52.6M | 52.78M | Foreign arrivals (excludes Turkish citizens living abroad) | Ministry of Culture and Tourism |
| Egypt | 15.78M | ~19M | Tourist arrivals | Ministry of Tourism and Antiquities |
| Israel | 0.962M | 1.318M | Tourist entries | Central Bureau of Statistics / Ministry of Tourism |
| Iran | 7.4M | — | Foreign arrivals in Iranian year 1403 (Mar 2024–Mar 2025); no reliable 2025 total | Ministry of Cultural Heritage, Tourism and Handicrafts |
| Morocco | 17.4M | 19.8M | Arrivals including Moroccans living abroad (about half the total) | Ministry of Tourism |
| Oman | 3.89M | 3.966M | Total visitors | National Centre for Statistics and Information (NCSI) |
| Bahrain | 14.9M | 15.2M | Total visitors, more than half of them day visitors (mostly via the Saudi causeway) | Bahrain Tourism and Exhibitions Authority / national portal |
| Kuwait | — | — | No reliable recent total published; left blank | — |

Checked against official releases on 24 December 2026; version 1.0.2 corrected Saudi Arabia 2024 (was 29.8M), Qatar 2024 (was 5.0M) and Oman 2025 (was 4.0M).

Definitions differ (the UAE counts hotel guests, Morocco includes its diaspora). Treat the tourism pillar as indicative.

## aid.csv

Official development assistance (ODA) in **USD millions**, current prices, grant-equivalent basis, from the OECD's April 2026 note on preliminary ODA in 2025 (DCD(2026)8). Saudi Arabia is not in that note, so its figure comes from the OECD's Development Co-operation Profiles. As with tourism, the annual figure is entered in every month of the year, and 2026 is blank until the OECD publishes 2026 figures (preliminary data each April, final data each December).

| Country | 2024 | 2025 | Note |
| --- | --- | --- | --- |
| UAE | 2,084 | 3,409 | 2025 preliminary |
| Saudi Arabia | 5,600 | 5,600 | **2025 repeats the 2024 figure**: Saudi Arabia was not in the OECD's preliminary 2025 release. Replace it when the figure is published. |
| Qatar | 702 | 911.2 | 2025 preliminary |
| Türkiye | 7,398 | 7,522 | 2025 preliminary |
| Israel | 315 | 308.8 | 2025 preliminary |
| Kuwait | 259 | 217.6 | 2025 preliminary |
| Egypt, Iran, Morocco, Oman, Bahrain | 0 | 0 | They don't report donor ODA to the OECD, so they are entered as 0 (Oman and Bahrain do give some aid, but no comparable figure is published) |

Version 1.0.2 replaced the earlier preliminary 2024 figures (UAE 1,700; Kuwait 1,000; Qatar 656.3; Türkiye 7,400; Israel 324.2) with the OECD's revised ones, and used unrounded 2025 figures for the UAE and Türkiye.

Sources: OECD (2026), Preliminary official development assistance levels in 2025, Table 2 (2024) and Table 1 (2025), https://one.oecd.org/document/DCD(2026)8/en/pdf; OECD Development Co-operation Profiles, https://www.oecd.org/en/topics/sub-issues/development-co-operation-profiles.html. The aid pillar no longer uses IATI, so no API key is needed.

## crisis_diplomacy (automatic, not in the default composite)

Monthly GDELT news volume for each country together with any of: mediation, mediator, ceasefire, negotiations, "peace talks", evacuation, "humanitarian corridor". It is stored as its own pillar for research use (the crisis-diplomatic presence sub-indicator proposed in the manuscript) and does not affect the website's scores. Belligerents (Israel, Iran) score high because ceasefire talks are about them, so compare mediators with each other, or use the share of a country's total coverage (crisis_diplomacy ÷ media_volume).

## sport_events.csv

Points per country per month for selected major international events hosted. The list is not exhaustive. A month with no listed event is 0; read it as "no selected event", not as proof that nothing was hosted. Long events count in each month in which a main stage was played.

- **5:** senior world or continental championships in sports on the Paris 2024 Olympic programme, and in cricket; FIFA youth World Cups; Formula 1 Grands Prix; multi-sport games
- **2:** all other listed events (for example youth continental championships, championships in other sports, regional cups, tennis, golf, boxing, UFC numbered events, MotoGP, esports, club finals)

`sport_events_list.csv` lists every event behind the points. Events cancelled or moved in 2026 because of the regional war are **not** counted: the F1 Saudi Arabian Grand Prix, the Esports World Cup (moved to Paris), the WTA Finals (moved to Indian Wells), the Finalissima in Qatar, the F1 Bahrain Grand Prix and the WEC 8 Hours of Bahrain (replaced by Monza). The Six Kings Slam in Riyadh was moved from October to late December 2026. The Qatar MotoGP is counted in November 2026, when it was held.

Version 1.0.2 added 26 entries (recurring events that had been missed, and championships that met the rule but were not listed), stated the scoring rule above, and moved the FIFA Arab Cup from 5 to 2 points to follow it.
