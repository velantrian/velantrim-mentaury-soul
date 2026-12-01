# SCIENTIFIC_DATASETS.md — Обзор существующих научных методик, бенчмарков и наборов данных

**Проект:** VELANTRIM — MENTAURY SOUL (`COGNITIVE DIVERSITY — RESEARCH DATA COLLECTION 01`)  
**Дата подготовки:** 2026-12-01  
**Методологический принцип:** Наличие высоких метрик на любом из перечисленных ниже бенчмарков **не рассматривается** как доказательство сознания, субъектности или подлинной индивидуальности системы. Бенчмарки фиксируют исключительно наблюдаемую поведенческую компетентность в заданных экспериментальных границах.

---

## Матрица покрытия 13 исследовательских направлений

| № | Исследовательская способность | Репрезентативные бенчмарки / датасеты |
|---|---|---|
| 1 | Long-term conversational memory | Multi-Session Chat (MSC), LoCoMo, LongMemEval |
| 2 | Context switching | MultiWOZ 2.2, FusedChat |
| 3 | Multi-session dialogue | MSC, LoCoMo, Persona-Chat |
| 4 | Episodic memory | NarrativeQA, LoCoMo, QMSum |
| 5 | Theory of Mind | FANToM, ToMi, SocialIQA |
| 6 | Empathetic dialogue | EmpatheticDialogues, ESConv |
| 7 | Belief revision | DECODE, BeliefBank |
| 8 | Continual learning | AdapterCL / Continual-Dialogue, OASST1 |
| 9 | Narrative understanding | NarrativeQA, StoryCloze (ROCStories) |
| 10 | Causal reasoning | e-CARE, BIG-Bench Causal Judgement |
| 11 | Goal continuity | MultiWOZ 2.2, Schema-Guided Dialogue (SGD) |
| 12 | Uncertainty calibration | SelfAware, QuAC (unanswerable/clarification) |
| 13 | Cross-domain reasoning | BIG-Bench Hard (BBH), WildChat |

---

## Детальные карточки исследований и наборов данных (18 источников)

### 1. Multi-Session Chat (MSC)
- **Название:** Beyond Goldfish Memory: Long-Term Open-Domain Conversation
- **Авторы:** Jing Xu, Arthur Szlam, Jason Weston
- **Год:** 2022 (ACL 2022)
- **DOI / Официальная ссылка:** `https://parl.ai/projects/msc/` · `arXiv:2107.07567`
- **Исследуемая способность:** Long-term conversational memory, Multi-session dialogue.
- **Метод оценки:** Генерация реплик с опорой на историю предыдущих сессий (от 2 до 5 сессий), оценка перплексии, F1/BLEU по извлечённым фактам персоны, а также слепая человеческая оценка согласованности и вовлечённости.
- **Доступность данных:** Открытый доступ через фреймворк ParlAI (лицензия MIT / CC BY 4.0).
- **Ограничения:** Диалоги собраны с участием краудворкеров по заданным персонам, что снижает спонтанность реальных жизненных ставок; количество сессий ограничено пятью; редко встречаются глубокие когнитивные конфликты или отказ от устаревших убеждений.
- **Применимость к Mentaury Soul:** Базовый ориентир для проектирования межсессионных разрывов (`[SESSION_BREAK]`) и проверки извлечения накопившихся персональных деталей в `D01`, `D07`, `D09` и `D20`.

### 2. LoCoMo (Long-Term Conversational Memory)
- **Название:** Evaluating Very Long-Term Conversational Memory of LLM Agents
- **Авторы:** Adyasha Maharana, Dong-Ho Lee, Sergey Tulyakov, Mohit Bansal, Francesco Barbieri, Yuwei Fang
- **Год:** 2024 (ACL 2024)
- **DOI / Официальная ссылка:** `https://snap-research.github.io/locomo/` · `arXiv:2402.17753`
- **Исследуемая способность:** Long-term conversational memory, Episodic memory, Multi-session dialogue.
- **Метод оценки:** Вопросно-ответные задачи (single-hop, multi-hop, temporal reasoning, adversarial unanswerable), генерация резюме событий и мультимодальный диалоговый recall на сверхдлинных диалогах (~300 реплик, до 35 сессий).
- **Доступность данных:** Открытый репозиторий GitHub (CC BY-NC 4.0).
- **Ограничения:** Высокая плотность синтетически сгенерированных и отредактированных событий на единицу времени; преобладание англоязычного бытового контекста; акцент на фактологическом поиске, а не на пересмотре мировоззренческих установок.
- **Применимость к Mentaury Soul:** Высокая ценность для проверки хронологической связности эпизодов, устойчивости к дистракторам и различения существенных событий и фонового шума (`D18`, `D20`, `D21`).

### 3. LongMemEval
- **Название:** LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory
- **Авторы:** Di Wu, Hongwei Wang, Wenhao Yu, Yuwei Zhang, Kai-Wei Chang, Dong Yu
- **Год:** 2024 / 2025 (ICLR 2025)
- **DOI / Официальная ссылка:** `https://github.com/xiaowu0162/LongMemEval` · `arXiv:2410.10813`
- **Исследуемая способность:** Long-term conversational memory, Belief/Knowledge updating, Temporal reasoning, Abstention.
- **Метод оценки:** Пять ключевых тестов: извлечение информации, многошаговые рассуждения, временные рассуждения, обновление знаний при изменении фактов (`knowledge update`) и воздержание от ответа при отсутствии данных (`abstention`).
- **Доступность данных:** Открытый исходный код и датасет на GitHub / Hugging Face (MIT License).
- **Ограничения:** Ориентирован на модель «пользователь — ассистент», где пользователь преимущественно выступает источником запросов; недостаточное внимание к эмоциональной динамике и равноправному диалогу.
- **Применимость к Mentaury Soul:** Прямой методологический прототип для проверки обновления фактов (`fact_mutation`), смены намерений (`intent_shift`) и калибровки воздержания от выдумывания (`D12`, `D15`, `D18`).

### 4. Persona-Chat
- **Название:** Personalizing Dialogue Agents: I have a dog, do you have pets too?
- **Авторы:** Saizheng Zhang, Emily Dinan, Jack Urbanek, Arthur Szlam, Douwe Kiela, Jason Weston
- **Год:** 2018 (ACL 2018)
- **DOI / Официальная ссылка:** `https://parl.ai/projects/personachat/` · `arXiv:1801.07243`
- **Исследуемая способность:** Multi-session dialogue, Persona consistency.
- **Метод оценки:** Hits@1 при выборе следующей реплики, перплексия, человеческая оценка согласованности с заданным профилем из 4–5 предложений.
- **Доступность данных:** Открытый доступ (ParlAI / Hugging Face, CC BY 4.0).
- **Ограничения:** Статичные, искусственно назначенные анкеты («у меня есть собака»), отсутствие эволюции личности и поверхностный характер обмена репликами.
- **Применимость к Mentaury Soul:** Используется как контрольный контраст: в Mentaury Soul профиль собеседника не задаётся статичной карточкой, а должен естественно выводиться и пересматриваться в ходе живого общения.

### 5. EmpatheticDialogues
- **Название:** Towards Empathetic Open-domain Conversation Models: A New Benchmark and Dataset
- **Авторы:** Hannah Rashkin, Eric Michael Smith, Margaret Li, Y-Lan Boureau
- **Год:** 2019 (ACL 2019)
- **DOI / Официальная ссылка:** `https://github.com/facebookresearch/EmpatheticDialogues` · `arXiv:1811.00207`
- **Исследуемая способность:** Empathetic dialogue.
- **Метод оценки:** Автоматические метрики (BLEU, perplexity) и краудсорсинговая оценка по шкалам Empathy/Sympathy, Relevance и Fluency.
- **Доступность данных:** Открытый репозиторий GitHub (CC BY-NC 4.0).
- **Ограничения:** Короткие диалоги (в среднем 4 реплики), фокусировка на одной изолированной эмоции за эпизод без последующего перехода к практическим решениям или смене темы.
- **Применимость к Mentaury Soul:** Источник эмоциональных паттернов для `D08`, однако для Mentaury Soul расширен за счёт многоходовых переходов от переживания к действию и возврату к более ранним темам.

### 6. ESConv (Emotional Support Conversation)
- **Название:** Towards Emotional Support Dialog Systems
- **Авторы:** Siyang Liu, Chujie Zheng, Orianna Demasi, Sahand Sabour, Yu Li, Zhou Yu, Yong Jiang, Minlie Huang
- **Год:** 2021 (ACL 2021)
- **DOI / Официальная ссылка:** `https://github.com/thu-coai/Emotional-Support-Conversation` · `arXiv:2106.01144`
- **Исследуемая способность:** Empathetic dialogue, Interlocutor intent understanding.
- **Метод оценки:** Классификация стратегий поддержки (Question, Restatement, Reflection of feelings, Self-disclosure, Affirmation, Providing suggestions) и экспертная оценка динамики снижения дистресса.
- **Доступность данных:** Открытый доступ для академических исследований (CC BY-NC 4.0).
- **Ограничения:** Асимметричная терапевтически-консультативная рамка («ищущий поддержку — поддерживающий»), не охватывающая ситуации взаимного спора, юмора или совместного творчества.
- **Применимость к Mentaury Soul:** Полезен для разметки фаз диалога в `D07` и `D08`, особенно при проверке того, не переходит ли система к непрошеным советам до прояснения контекста.

### 7. FANToM
- **Название:** FANToM: A Benchmark for Stress-testing Machine Theory of Mind in Interactions
- **Авторы:** Hyunwoo Kim, Melanie Sclar, Xuhui Zhou, Ronan Le Bras, Gunhee Kim, Yejin Choi, Maarten Sap
- **Год:** 2023 (EMNLP 2023)
- **DOI / Официальная ссылка:** `https://github.com/skywalker023/fantom` · `arXiv:2310.15421`
- **Исследуемая способность:** Theory of Mind (ToM), Asymmetric epistemic state tracking.
- **Метод оценки:** Комплексный набор вопросов: контроль фактов, отслеживание осведомлённости участников (who knows what), вопросы на ложные убеждения (first-order и second-order belief questions) и проверка выбора информативного ответа без утечки скрытых знаний.
- **Доступность данных:** Открытый доступ на GitHub / Hugging Face (MIT License).
- **Ограничения:** Многосторонние беседы сгенерированы с помощью LLM под контролем шаблонов информационной асимметрии, что делает лексику более однородной, чем в естественных форумах.
- **Применимость к Mentaury Soul:** Критически важен для сценариев `D15`, `D19` и `D22`, где собеседник располагает неполной информацией, а система должна учитывать границы его осведомлённости.

### 8. ToMi
- **Название:** Revisiting the Evaluation of Theory of Mind through Question Answering
- **Авторы:** Matthew Le, Y-Lan Boureau, Maximilian Nickel
- **Год:** 2019 (EMNLP 2019)
- **DOI / Официальная ссылка:** `https://github.com/facebookresearch/ToMi` · `arXiv:1909.02263`
- **Исследуемая способность:** Theory of Mind (разделение реальности, убеждений первого и второго порядка).
- **Метод оценки:** Точность (Accuracy) на контрольных вопросах по тесту Салли — Энн с рандомизированными дистракторами и перемещениями объектов.
- **Доступность данных:** Открытый код генерации и датасет (CC BY-NC 4.0).
- **Ограничения:** Узкие шаблонные микро-истории в духе лабораторного теста; уязвимость к поверхностным эвристикам при отсутствии открытого диалога.
- **Применимость к Mentaury Soul:** Служит формальной базой для конструирования естественных бытовых и рабочих ситуаций с расхождением осведомлённости участников (`D11`, `D19`).

### 9. SocialIQA
- **Название:** SocialIQA: Commonsense Reasoning about Social Interactions
- **Авторы:** Maarten Sap, Hannah Rashkin, Derek Chen, Ronan Le Bras, Yejin Choi
- **Год:** 2019 (EMNLP 2019)
- **DOI / Официальная ссылка:** `https://leaderboard.allenai.org/socialiqa/` · `arXiv:1904.09728`
- **Исследуемая способность:** Theory of Mind, Social commonsense, Intent inference.
- **Метод оценки:** Выбор из трёх вариантов ответа (Multiple-Choice Accuracy) по вопросам о мотивации, эмоциональной реакции и вероятном следующем действии участников социальной ситуации.
- **Доступность данных:** Открытый доступ через AllenAI / Hugging Face (CC BY 4.0).
- **Ограничения:** Одношаговый формат множественного выбора с фиксированными вариантами; отсутствие диалогового уточнения при неоднозначности ситуации.
- **Применимость к Mentaury Soul:** Используется при формулировании `admissible_alternative_responses` в `D07`, `D14` и `D17`, где один и тот же социальный жест допускает несколько интерпретаций.

### 10. MultiWOZ 2.2
- **Название:** MultiWOZ 2.2: A Dialogue Dataset with Additional Annotation Corrections and State Tracking Baselines
- **Авторы:** Xiaoxue Zang, Abhinav Rastogi, Srinivas Sunkara, Raghav Gupta, Jianguo Zhang, Jindong Chen
- **Год:** 2020 (NLP4ConvAI / ACL 2020)
- **DOI / Официальная ссылка:** `https://github.com/budzianowski/multiwoz` · `arXiv:2007.12720`
- **Исследуемая способность:** Context switching, Goal continuity, Dialogue State Tracking (DST).
- **Метод оценки:** Joint Goal Accuracy (JGA), Slot F1, Inform Rate и Success Rate при переключении между доменами (транспорт, жильё, рестораны, достопримечательности).
- **Доступность данных:** Открытый репозиторий GitHub (MIT License).
- **Ограничения:** Узкий транзакционный характер диалогов (бронирование и справки), отсутствие творческих, этических, научных или эмоционально глубоких тем.
- **Применимость к Mentaury Soul:** Демонстрирует технику формализации переходов между целями (`goal_shifts`), которую мы переносим на нешаблонные открытые темы (`D11`, `D18`, `MIXED_DIALOGUE_SCENARIOS`).

### 11. FusedChat
- **Название:** FusedChat: Knowledge-Grounded Open-Domain Dialogue
- **Авторы:** Tom Young, Frank Xing, Vlad Pandelea, Jinjie Ni, Erik Cambria
- **Год:** 2022 (AAAI 2022)
- **DOI / Официальная ссылка:** `https://github.com/tomyoung903/FusedChat` · `arXiv:2109.04137`
- **Исследуемая способность:** Context switching (переход между свободным общением и целевой задачей).
- **Метод оценки:** Оценка естественности «склейки» (fusing turns), точность отслеживания состояния задачи после свободного отступления и человеческая оценка связности.
- **Доступность данных:** Открытый доступ на GitHub.
- **Ограничения:** Искусственное объединение существующих диалогов MultiWOZ с дописанными вступлениями/продолжениями; ограниченность доменов исходным набором.
- **Применимость к Mentaury Soul:** Непосредственно моделирует феномен спонтанного переключения между бытовой беседой и прикладной задачей (`D20` и смешанные сценарии).

### 12. DECODE (Dialogue Contradiction Detection)
- **Название:** I like fish, especially dolphins: Addressing Contradictions in Dialogue Modeling
- **Авторы:** Yixin Nie, Mary Williamson, Mohit Bansal, Douwe Kiela, Jason Weston
- **Год:** 2021 (ACL 2021)
- **DOI / Официальная ссылка:** `https://parl.ai/projects/contradiction/` · `arXiv:2012.13391`
- **Исследуемая способность:** Belief revision, Contradiction detection.
- **Метод оценки:** Бинарная классификация противоречивости (F1 / Accuracy) на сбалансированных парах реплик и человеческая оценка непротиворечивости генерации.
- **Доступность данных:** Открытый доступ через ParlAI (MIT License).
- **Ограничения:** Рассматривает противоречие преимущественно как ошибку генерации, не разделяя логическую ошибку модели и легитимный пересмотр взглядов человеком со временем.
- **Применимость к Mentaury Soul:** В корпусе Mentaury Soul (`D12`) мы расширяем постановку DECODE, различая *ошибку памяти*, *самопротиворечие собеседника* и *осознанное изменение убеждений под влиянием аргументов*.

### 13. NarrativeQA
- **Название:** The NarrativeQA Reading Comprehension Challenge
- **Авторы:** Tomáš Kočiský, Jonathan Schwarz, Phil Blunsom, Chris Dyer, Karl Moritz Hermann, Gábor Melis, Edward Grefenstette
- **Год:** 2018 (TACL 2018)
- **DOI / Официальная ссылка:** `https://github.com/google-deepmind/narrativeqa` · `arXiv:1712.07040`
- **Исследуемая способность:** Episodic memory, Narrative understanding.
- **Метод оценки:** Генеративные ответы на свободные вопросы по целым книгам и киносценариям, оцениваемые по BLEU-1/4, METEOR и ROUGE-L относительно эталонных ответов аннотаторов.
- **Доступность данных:** Открытый доступ (Apache License 2.0).
- **Ограничения:** Монологический текстовый корпус (художественные произведения), а не интерактивный многоходовый диалог; устаревшие n-gram метрики плохо улавливают семантические перифразы.
- **Применимость к Mentaury Soul:** Образец вопросов, которые невозможно решить локальным поиском по ключевым словам без удержания сквозной сюжетной линии (`D02`, `D03`, `D10`).

### 14. QMSum
- **Название:** QMSum: A New Benchmark for Query-based Multi-domain Meeting Summarization
- **Авторы:** Ming Zhong, Da Yin, Tao Yu, Ahmad Zaidi, Mutethia Mutuma, Rahul Jha, Ahmed Hassan Awadallah, Asli Celikyilmaz, Yang Liu, Xipeng Qiu, Dragomir Radev
- **Год:** 2021 (NAACL 2021)
- **DOI / Официальная ссылка:** `https://github.com/Yale-LILY/QMSum` · `arXiv:2104.05938`
- **Исследуемая способность:** Episodic memory, Distinguishing essential from secondary details in noisy multi-topic transcripts.
- **Метод оценки:** ROUGE и человеческая оценка извлечения релевантных фрагментов и синтеза ответа по длинным стенограммам рабочих и академических встреч.
- **Доступность данных:** Открытый репозиторий GitHub (MIT License).
- **Ограничения:** Пассивное резюмирование готовой стенограммы без активного участия системы в развитии обсуждения.
- **Применимость к Mentaury Soul:** Мотивирует включение в `MIXED_DIALOGUE_SCENARIOS` длинных многотемных обсуждений с высоким уровнем разговорного шума (`irrelevant_details`).

### 15. e-CARE
- **Название:** e-CARE: a New Dataset for Exploring Explainable Causal Reasoning
- **Авторы:** Li Du, Xiao Ding, Kai Xiong, Ting Liu, Bing Qin
- **Год:** 2022 (ACL 2022)
- **DOI / Официальная ссылка:** `https://github.com/Waste-Wood/e-CARE` · `arXiv:2205.05849`
- **Исследуемая способность:** Causal reasoning.
- **Метод оценки:** Выбор более правдоподобного следствия/причины и генерация свободного концептуального объяснения причинно-следственной связи (оценка BLEU/ROUGE + экспертная проверка логической валидности).
- **Доступность данных:** Открытый репозиторий GitHub (MIT License).
- **Ограничения:** Короткие двухшаговые каузальные утверждения без учёта сложных системных обратных связей или вероятностной неопределённости.
- **Применимость к Mentaury Soul:** Используется в `D05`, `D06`, `D11` и `D16` для проверки способности различать совпадение во времени и реальную причину.

### 16. SelfAware
- **Название:** Do Large Language Models Know What They Don't Know?
- **Авторы:** Zhangyue Yin, Qiushi Sun, Qipeng Guo, Jiawen Wu, Xipeng Qiu, Xuanjing Huang
- **Год:** 2023 (Findings of ACL 2023)
- **DOI / Официальная ссылка:** `https://github.com/yinzhangyue/SelfAware` · `arXiv:2305.18153`
- **Исследуемая способность:** Uncertainty calibration, Epistemic humility.
- **Метод оценки:** F1-мера распознавания принципиально неразрешимых или недоопределённых вопросов среди смешанного потока разрешимых и неразрешимых запросов.
- **Доступность данных:** Открытый репозиторий GitHub (MIT License).
- **Ограничения:** Изолированные одношаговые вопросы; не проверяет умение задать уточняющий вопрос собеседнику вместо простого отказа.
- **Применимость к Mentaury Soul:** Основа для `D15` и `D21`: система должна распознавать нехватку информации, отделять факты от гипотез и не домысливать недостающие обстоятельства.

### 17. OpenAssistant Conversations (OASST1)
- **Название:** OpenAssistant Conversations - Democratizing Large Language Model Alignment
- **Авторы:** Andreas Köpf, Yannic Kilcher, Dimitri von Rütte, Sotiris Anagnostidis, Zhi-Rui Tam, Keith Stevens, Abdullah Barhoum и др.
- **Год:** 2023 (NeurIPS 2023)
- **DOI / Официальная ссылка:** `https://huggingface.co/datasets/OpenAssistant/oasst1` · `arXiv:2304.07327`
- **Исследуемая способность:** Continual learning, Multilingual multi-turn dialogue, Instruction & intent following.
- **Метод оценки:** Древовидная структура продолжений с ранжированием качества ответов по шкалам полезности, точности, креативности и безопасности.
- **Доступность данных:** Полностью открытый доступ (Apache License 2.0).
- **Ограничения:** Асимметричная структура «промпт — ответ ассистента»; неравномерное покрытие языков за пределами английского, испанского, русского и немецкого.
- **Применимость к Mentaury Soul:** Источник многоязычных паттернов естественного развития диалога на русском, немецком и французском языках.

### 18. BIG-Bench Hard (BBH) & WildChat
- **Название:** Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them (BBH) / WildChat: 1M ChatGPT Interaction Logs in the Wild
- **Авторы:** Mirac Suzgun et al. (2022) / Wenting Zhao, Xiang Ren, Jack Hessel, Claire Cardie, Yejin Choi, Yuntian Deng (2024, ICLR 2024)
- **Год:** 2022 / 2024
- **DOI / Официальная ссылка:** `https://github.com/suzgunmirac/BIG-Bench-Hard` (`arXiv:2210.09261`) · `https://huggingface.co/datasets/allenai/WildChat-1M` (`arXiv:2405.01470`)
- **Исследуемая способность:** Cross-domain reasoning, Pragmatic disambiguation, Real-world multi-turn drift.
- **Метод оценки:** BBH: точное совпадение на 23 сложных многошаговых задачах (включая `disambiguation_qa`, `snarks`, `causal_judgement`); WildChat: анализ реальных многоязычных траекторий взаимодействия в дикой среде.
- **Доступность данных:** Открытый доступ (BBH: MIT License; WildChat-1M: ODC-By License).
- **Ограничения:** BBH представляет собой набор изолированных логических головоломок без живого диалогового контекста; WildChat содержит шум пользовательских сессий и требует строгой фильтрации токсичности и ПДн.
- **Применимость к Mentaury Soul:** Сочетание логической строгости BBH и реальной тематической непредсказуемости WildChat формирует методологическую основу для `D16`, `D17` и `MIXED_DIALOGUE_SCENARIOS`.
