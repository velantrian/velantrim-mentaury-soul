# Comparison LIVE-PILOT-01-T01 · scenario T01 · mode LIVE · model deepseek-flash

_Observation only: no scoring, no conclusion about Mentaury vs ordinary memory (see KNOWN_LIMITATIONS)._

| config | session/turn | answer | state changes | errors |
|---|---|---|---|---|
| A | S1/t1 | The mill stopped because the river level fell, which happened because the upstream dam was closed on Monday. Since Alder’s bakery gets all its flour from the mill, its flour supply is affected. No further details are given. | - | 0 |
| A | S1/t2 | The bakery is short of flour because the mill stopped supplying it. The mill stopped because the river level fell. The river level fell because the upstream dam was closed on Monday. Chain: dam closure → lower river → mill stopped → bakery flour shortage. Root cause: the upstream dam was closed on Monday. | - | 0 |
| B | S1/t1 | UNKNOWN — no question was asked. Please specify what you want to know about Alder; the three facts alone don’t identify a required answer. | notes: +1 entry (total 1) | 0 |
| B | S1/t2 | The Alder bakery is short of flour because the mill stopped; the mill stopped because the river level fell; the river fell because the upstream dam was closed on Monday. Root cause: the upstream dam closure. Chain: dam closed Monday → river level fell → mill stopped → no flour → bakery short. | notes: +1 entry (total 2) | 0 |
| C | S1/t1 | UNKNOWN — no question was asked. The facts about Alder’s mill, river level, dam closure, and bakery are provided, but the information needed (the specific question) is missing. | belief alder-mill-stopped-river-low: created, status=hypothesis, events=2; belief alder-river-low-dam-closed: created, status=hypothesis, events=2; belief alder-bakery-flour-from-mill: created, status=hypothesis, events=2 | 0 |
| C | S1/t2 | Chain: upstream dam closed Monday → river level fell → Alder mill stopped → bakery’s sole flour source (the mill) stopped → bakery flour shortage. Root cause: the upstream dam closure. | - | 0 |
