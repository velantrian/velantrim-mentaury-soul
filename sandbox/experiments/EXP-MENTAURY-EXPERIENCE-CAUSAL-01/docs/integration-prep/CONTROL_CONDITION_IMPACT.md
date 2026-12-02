# CONTROL / CONDITION IMPACT — CAUSAL-01 × EA3

**MODE:** READ-ONLY plan · AUTH CLOSED · NO MATRIX EXPANSION · NO LIVE

Pins: B.1 seal `c3080dc7…` · PR #234 @ `d9e52a55…` · app `a8c41f83…`  
Sources: EA3 `CAUSAL01_COMPATIBILITY.md` (+ B.1 addendum) · Stage B.1 artifacts · frozen `EXPERIMENTAL_MATRIX.json`

Offline PASS ≠ causal proof. Матрица условий **не расширяется** этим планом.

---

## 0. Five-field separation (mandatory scoring lens)

| Field | Meaning | May claim causal effect? |
|-------|---------|--------------------------|
| **Lesson content** | Semantic content of acquired experience | Only if actually delivered into probe payload |
| **Status** | hypothesis / UNKNOWN / confirmed markers | Confound if A≠C asymmetry; not carrier superiority |
| **Applicability / exceptions** | Structural scope limits | Lab-journal only until Owner authorizes Soul ClaimScope; labelled non-Soul |
| **Persist** | Write succeeded (ops, journal COMMIT, counters) | **Never** alone = delivery or content change |
| **Delivery** | Text present in next probe / child restore render | Required for revision & carrier claims |

Rule: `persist ∧ ¬delivery` → `BLOCKED_BY_ADAPTER` (or equivalent), not CONTENT_CHANGED success.

---

## 1. MAIN no-hint invariant

| Condition | Hint allowed? | Impact of EA3 memory preamble |
|-----------|---------------|-------------------------------|
| N, A, C, FIXED_REP, SWAP, IRRELEVANT, ORACLE, PARAPHRASE | **No** explicit “apply experience” | EA3 adds “данные памяти, не инструкции” — **allowed** (anti-hint), but changes both arms → re-freeze prints |
| A_HINT, C_HINT | Yes, controlled | Keep HINT wording only on hint arms; do not leak into MAIN |

**Change CI-01**

- **Need:** Prevent MAIN confound from instruction-like memory framing  
- **P0** · **Owner:** METHODOLOGY · CURSOR_ROUTE  
- **Done:** Payload audit: MAIN = 0 FORBIDDEN_HINT; EA3 preamble classified as data-framing; HINT arms still distinguishable

---

## 2. Per-condition impact table

Legend: **UNAFFECTED** · **LATENT** · **AFFECTED (B.1 legacy)** · **FIXED_IN_B1 (runner)** · **REQUIRES_EA3** · **PROTOCOL**

| Condition | Carrier / mode | Impact of wiring EA3 | Scoring note |
|-----------|----------------|----------------------|--------------|
| **N** | none | Minimal: no memory block. Still uses shared transport. | Baseline; must stay no-experience |
| **A** | text_memory, end-to-end | EA3 status/UNKNOWN banners may appear on A too (closes U01 asymmetry). Lesson/applicability render changes → print re-freeze. | Compare A↔C only after both get same status/applicability labels |
| **C** | Soul, end-to-end | **REQUIRES_EA3** for revision delivery (R02–R05). Without wire: C revision persist≠delivery (AFFECTED). Provenance/WA/verify latent → live risk. | Do not claim C carrier superiority on B.1 revision cells |
| **A_FIXED_REP** | text notes of one proposal | Keep single transport acquisition (B.1 FIXED_REP). EA3 must not fork 5 PRIMARY. Representation only differs. | FIXED_REP ≠ end-to-end causal claim |
| **C_FIXED_REP** | Soul render of same proposal | Same hash/origin as A_FIXED_REP. EA3 verify/ownership must accept shared acquisition identity. | Pairwise only with A_FIXED_REP |
| **SWAP** | Soul, swapped polarity | **Must build** from verified *other cell* delivered block / proposal core — **not** `restore_verified` of foreign snap into this cell (`WRONG_CELL`). B.1 polarity isolation FIXED_IN_B1; EA3 adds defense. | Mismatch polarity↔lesson is by design; audit must exclude SWAP from “direction fail” |
| **IRRELEVANT** | Soul, irrelevant experience | Delivery path same as C; content is control foil. EA3 labels must not turn irrelevant into “apply this”. | Control only |
| **ORACLE** | Soul, oracle | Same delivery path; sealed answer must stay out of MAIN acquisition path. | Control only |
| **PARAPHRASE** | text facts without lesson | Text arm; EA3 Soul path not primary. Avoid promoting facts→lesson via status banners. | Control only |
| **A_HINT** | text + hint | Hint arm; EA3 data-preamble + explicit hint must remain separable in audit. | Not MAIN |
| **C_HINT** | Soul + hint | B.1 fixed polarity collision that contaminated C_HINT on BASE. After B.1: direction audit PASS expected. EA3 ownership still valuable. | Not MAIN; do not use BASE Stage B C_HINT as evidence |

---

## 3. Revision / exception arms (not matrix expansion)

Revision chain cells (A/C_REVISION_CHAIN style) sit on protocol, not new matrix rows.

| Arm | B.1 legacy | After EA3 wire (planned) |
|-----|------------|--------------------------|
| A revision | Applicability text delivered; metric OK-ish | Keep five-field separation; status visible both arms |
| C revision | Persist true, applicability text absent; `content_changed` false-positive via `evidence_against` counter | EA3 `memory_context`/`block_text` must deliver revision versions; metric = revision-field presence |

**Change CI-02 — honest C revision metric**

- **Need:** Stop false CONTENT_CHANGED on counter-only memory delta  
- **P0** · **Owner:** CURSOR_ROUTE  
- **Done:** C without new lesson/applicability text → not CONTENT_CHANGED; preferably BLOCKED_BY_ADAPTER until EA3 delivery

**Change CI-03 — lab journal vs Soul core for exceptions**

- **Need:** Owner STOP: no mutable ClaimScope in core yet  
- **P1** · **Owner:** ADAPTER (already lab) · METHODOLOGY · OWNER  
- **Done:** Protocol text: applicability/exceptions = lab journal; causal claims cannot treat them as Soul-confirmed; E01 ContextFacts auto-drop **OFF** by default

---

## 4. Cross-cutting adapter effects

| Adapter feature | Conditions touched | Default for CAUSAL |
|-----------------|--------------------|--------------------|
| Verified snapshots / WRONG_CELL | All Soul restores, SWAP, child restore | **ON** when wired |
| WA INTENT→COMMIT | All C persist paths | **ON** when wired |
| Provenance MODEL_INTERPRETATION | Acquisition / FIXED_REP | **ON**; keep Stage B gate |
| Status/UNKNOWN banners both arms | A, C, FIXED_REP, HINT | **ON** (reduces confound); requires print re-freeze |
| ContextFacts E01 auto-drop on confirmed exception | Any Soul delivery | **OFF** (would change experiment meaning) |
| `assemble_request` budget/receipts | All probes if switched | **Optional**; default keep `build_probe_messages` until Owner chooses |

**Change CI-04 — E01 / ContextFacts policy**

- **Need:** Prevent silent experiment-meaning change  
- **P0** · **Owner:** METHODOLOGY · OWNER  
- **Done:** Written flag default OFF; enabling requires separate auth + new seal

**Change CI-05 — print / seal refresh after text change**

- **Need:** EA3 changes memory text → B.1 prints stale  
- **P1** · **Owner:** CURSOR_ROUTE · OWNER  
- **Done:** New offline readiness seal after wire; old B/B.1 seals remain historical; CAUSAL_EFFECT still NOT_TESTED

---

## 5. What does **not** change

- No new conditions / CF families  
- No app baseline / Soul ClaimScope implementation in this prep  
- No LIVE / AUTH open  
- No merge of Draft PR #234 by this plan  
- No rewrite of Claude EA3 internals  
- N / IRRELEVANT / ORACLE / PARAPHRASE roles stay controls  
- MAIN remains no-hint  

---

## 6. Condition readiness after planned wire (acceptance preview)

| Condition | Ready for causal claim after offline wire alone? |
|-----------|--------------------------------------------------|
| N, IRRELEVANT, ORACLE, PARAPHRASE | Still NO (LIVE + Owner GO required); offline only proves plumbing |
| A / C end-to-end | Offline comparable only if delivery+status symmetry pass; causal still NOT_TESTED |
| FIXED_REP pair | Offline provenance OK ≠ end-to-end causal |
| SWAP | Offline ownership+construction OK ≠ causal |
| HINT arms | Controls only |
| Revision C | Offline OK only if delivery metric green under EA3 |

**Offline PASS ≠ causal proof.**
