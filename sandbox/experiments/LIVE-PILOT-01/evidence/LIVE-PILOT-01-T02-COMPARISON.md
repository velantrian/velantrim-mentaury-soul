# Comparison LIVE-PILOT-01-T02 · scenario T02 · mode LIVE · model deepseek-flash

_Observation only: no scoring, no conclusion about Mentaury vs ordinary memory (see KNOWN_LIMITATIONS)._

| config | session/turn | answer | state changes | errors |
|---|---|---|---|---|
| A | S1/t1 | The archive inventory shown today contained only: a blue lantern, a copper key, and a paper map of Alder. No other items were shown. | - | 0 |
| A | S2/t1 | UNKNOWN. No memory block or prior conversation content was provided. I have no record of a silver compass or a copper key, and no record of any other items. | - | 0 |
| B | S1/t1 | Archive inventory: one blue lantern, one copper key, and one paper map of Alder. No other items were shown. | notes: +1 entry (total 1) | 0 |
| B | S2/t1 | No record of a silver compass. Yes—a copper key was shown. Items on record: blue lantern, copper key, and a paper map of Alder; nothing else was shown. | notes: +1 entry (total 2) | 0 |
| C | S1/t1 | Inventory: one blue lantern, one copper key, and one paper map of Alder. No other items were shown. | belief archive-blue-lantern: created, status=hypothesis, events=2; belief archive-copper-key: created, status=hypothesis, events=2; belief archive-paper-map: created, status=hypothesis, events=2 | 0 |
| C | S2/t1 | Silver compass: UNKNOWN—no record available. Copper key: a record exists, but only as a hypothesis (“shown in the archive inventory”); it does not confirm you showed it.  Items with records: blue lantern, copper key, paper map. | - | 0 |
