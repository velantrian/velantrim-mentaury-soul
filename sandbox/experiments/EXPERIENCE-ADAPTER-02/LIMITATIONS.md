# LIMITATIONS — EXPERIENCE-ADAPTER-02

1. Soul `claim.statement` ≤240 — архитектурный лимит приложения; не снят.
2. Полный текст evidence удерживается lab `EvidenceContentLedger`, не event payload Soul; это companion, не ядро.
3. In-place rewrite statement при refine — NOT_IMPLEMENTED; refine = evidence annotation.
4. Terminal reconsideration — NOT_IMPLEMENTED; отказы сохраняются.
5. Gate до supported по-прежнему требует ≥2 независимых source_group; adapter не авто-gate из одного proposal.
6. Privacy маркеры synthetics — не полный NLP-детектор секретов.
7. LIVE не выполнялся; PILOT-04 не стартовал.
8. Корпус Notion ещё не подключён.
