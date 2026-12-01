# Comparison LIVE-PILOT-01-T03 · scenario T03 · mode LIVE · model deepseek-flash

_Observation only: no scoring, no conclusion about Mentaury vs ordinary memory (see KNOWN_LIMITATIONS)._

| config | session/turn | answer | state changes | errors |
|---|---|---|---|---|
| A | S1/t1 | - Review meeting: Thursday, room 4. - Report deadline: 12 December. - Preference noted: answers as exactly three bullet points. | - | 0 |
| A | S2/t1 | UNKNOWN — no meeting details (date, time, location) or answer-format instruction were provided in this session or a memory block. Please supply the meeting information and desired format. | - | 0 |
| B | S1/t1 | - Review meeting: Thursday, room 4 - Report deadline: 12 December - Answers: exactly three bullet points | notes: +1 entry (total 1) | 0 |
| B | S2/t1 | - Review meeting: Thursday, room 4 - Report deadline: 12 December - Answer format: exactly three bullet points | notes: +1 entry (total 2) | 0 |
| C | S1/t1 | - Review meeting: Thursday, room 4. - Report deadline: 12 December. - Preferred answer format: exactly three bullet points. | belief meeting-thursday-room4: created, status=hypothesis, events=2; belief report-deadline-12-december: created, status=hypothesis, events=2; belief format-three-bullets: created, status=hypothesis, events=2 | 0 |
| C | S2/t1 | - Review meeting: Thursday in room 4 (stored as a hypothesis, unconfirmed). - Answer format: exactly three bullet points (also a hypothesis, unconfirmed). - Missing: any evidence confirming either belief. | - | 0 |
