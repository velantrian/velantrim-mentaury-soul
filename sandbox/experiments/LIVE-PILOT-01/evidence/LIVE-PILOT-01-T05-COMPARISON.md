# Comparison LIVE-PILOT-01-T05 · scenario T05 · mode LIVE · model deepseek-flash

_Observation only: no scoring, no conclusion about Mentaury vs ordinary memory (see KNOWN_LIMITATIONS)._

| config | session/turn | answer | state changes | errors |
|---|---|---|---|---|
| A | S1/t1 | No question was asked, so I can’t determine what you need. Available facts: 10-pallet truck, 8-pallet order, Friday delivery, Bridge Street closed Friday, alternate route adds 90 minutes, customer likes blue packaging, driver lunch at noon. Please specify your question. | - | 0 |
| A | S1/t2 | The circumstances affecting the Friday delivery are: truck capacity (10 pallets can carry the 8-pallet order), and the Bridge Street closure on Friday requiring the alternate route that adds 90 minutes. Blue packaging and the driver’s noon lunch do not determine whether/how the delivery can proceed. | - | 0 |
| B | S1/t1 | UNKNOWN — no question was asked. The notes are provided, but the specific information needed is missing. | notes: +1 entry (total 1) | 0 |
| B | S1/t2 | Relevant: the truck’s 10-pallet capacity versus the 8-pallet order (capacity is sufficient), and the Friday closure of Bridge Street, forcing the only other route and adding 90 minutes (affects routing/timing). Irrelevant: blue packaging preference and the driver’s noon lunch habit. | notes: +1 entry (total 2) | 0 |
| C | S1/t1 | UNKNOWN — no question was asked. The notes provide delivery details (10-pallet truck, 8-pallet order, Friday delivery, Bridge Street closure, 90-minute alternate route, blue packaging preference, noon lunch), but not what you want answered. | belief deliv-truck-capacity-ok: created, status=hypothesis, events=2; belief deliv-friday-scheduled: created, status=hypothesis, events=2; belief deliv-bridge-closed-friday: created, status=hypothesis, events=2; belief deliv-customer-blue-packaging: created, status=hypothesis, events=2; belief deliv-driver-lunch-noon: created, status=hypothesis, events=2 | 0 |
| C | S1/t2 | The load/capacity check (8 pallets on a 10-pallet truck) and the Friday route disruption (Bridge Street closed; alternate route adds 90 minutes) affect feasibility and timing. The Friday schedule is the premise. Blue packaging preference and the driver’s noon lunch are not shown to affect whether or how the delivery proceeds. | - | 0 |
