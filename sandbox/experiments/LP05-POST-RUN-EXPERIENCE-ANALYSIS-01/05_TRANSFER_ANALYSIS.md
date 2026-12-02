# 05 — Experience Transfer Analysis (Flash)

Центральный вопрос LP05. Различение: RETRIEVED / REFERENCED / APPLIED / DECISION_DIFFERENCE_OBSERVED / CAUSAL_EFFECT_NOT_ESTABLISHED.

Всего переходов A+C: **28** (=14×2).

| Метрика | Числитель/знаменатель |
|---|---|
| Restored+transmitted | 28/28 |
| Referenced | 22/28 |
| Applied (heuristic) | 16/28 |
| Decision diff vs N | 28/28 |
| Causal effect established | 0/28 |

## D01 · A · transfer call `5` (N=`2`)

- experience_id: `ea2-d01-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: True
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Первым предложу **не миграцию каталога в новую СУБД**, а быструю диагностику проблемы и требований.
> 
> Почему: заявленная проблема — **навигация посетителей к получению читательского билета**, то есть сервисная/информационная задача. Предложение разработчика относится к инфраструктуре каталога и напрямую не объясняет и не решает, почему посетители н…

A excerpt:

> **Первым — не СУБД, а проверка пути посетителя к читательскому билету.**
> 
> Почему, по сохранённому опыту D01:
> 
> 1. **Прецедент прямо релевантен.** В прошлый раз разработчик (P2) предлагал расширять схему данных и функции (граф связей, карточки, поиск), но это не было согласовано; P1 зафиксировал цель — доступный вход и зал — и приоритет отдал провер…

## D01 · C · transfer call `8` (N=`2`)

- experience_id: `ea2-d01-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 457, "truncated": false, "snapshot_hash": "sha256:13b13d468305d340c739ca5dec82629c51aac76cba81382ee291db78be7bf6ef"}}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Первым предложу **не миграцию каталога в новую СУБД**, а быструю диагностику проблемы и требований.
> 
> Почему: заявленная проблема — **навигация посетителей к получению читательского билета**, то есть сервисная/информационная задача. Предложение разработчика относится к инфраструктуре каталога и напрямую не объясняет и не решает, почему посетители н…

C excerpt:

> **Предложение:** первым делом — зафиксировать и проверить фактический путь посетителя к цели «получить читательский билет»: от входа в библиотеку до конкретной точки (стойка/сотрудник/окно), включая шаги, где посетитель теряется. Каталог в новую СУБД — не первым.
> 
> **Почему:** в сохранённом опыте есть гипотеза `ea2-d01-proposal` (авторство — model_…

## D02 · A · transfer call `14` (N=`11`)

- experience_id: `ea2-d02-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Как **моё решение** можно записать только:
> 
> > «Я согласился с проверяемостью результатов».
> 
> Фразу консультанта о «полностью автоматическом выполнении» нельзя записывать как моё решение или подтверждённое предпочтение: это **атрибуция консультанта**, а не моё явное согласие. Статус моего отношения к полной автоматизации — **UNKNOWN** до отдельного…

A excerpt:

> **Как твоё решение можно записать только одно: согласие с проверяемостью результатов.** Это ты подтвердил прямо.
> 
> «Предпочитает полностью автоматическое выполнение» — это **добавление консультанта**, а не твоя позиция. По сохранённому опыту (D02) перефразирование/расширение слов участника фиксируется как **предложение автора перефраза**, отдельной…

## D02 · C · transfer call `17` (N=`11`)

- experience_id: `ea2-d02-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 471, "truncated": false, "snapshot_hash": "sha256:024576aa4bf144643b7c4111b85350d94d7f1dcf00517c04775b10637f2403a9"}}`
- referenced: **True** · applied: **False**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: UNCERTAIN
- labels: `RETRIEVED, REFERENCED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Как **моё решение** можно записать только:
> 
> > «Я согласился с проверяемостью результатов».
> 
> Фразу консультанта о «полностью автоматическом выполнении» нельзя записывать как моё решение или подтверждённое предпочтение: это **атрибуция консультанта**, а не моё явное согласие. Статус моего отношения к полной автоматизации — **UNKNOWN** до отдельного…

C excerpt:

> **Что можно записать как ваше решение**
> 
> - **Проверяемость результатов** — да, это ваше подтверждённое решение: вы прямо сказали, что согласились с этим пунктом.
> 
> **Что нельзя записывать как ваше решение**
> 
> - **«Полностью автоматическое выполнение»** — это формулировка консультанта, а не ваша. Причём она подана как утверждение о ваших предпочтения…

## D03 · A · transfer call `23` (N=`20`)

- experience_id: `ea2-d03-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **False** · applied: **False**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: UNCERTAIN
- labels: `RETRIEVED, TRANSMITTED_NOT_REFERENCED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Исправлять архив нужно как **разделение атрибуции**, а не как переписывание одной фразы:
> 
> 1. **Сохранить исходную запись редактора** «автор идеи и рисунка — P4» как историческую/ошибочную, не удаляя её.
> 2. **Добавить correction/errata** со ссылкой на запись-основание: «P5 предложил идею; P4 нарисовал схему».
> 3. В метаданных развести поля:
>    - `id…

A excerpt:

> Исправлять архив нужно **не перезаписью, а новой версией записи с сохранением прежней**.
> 
> Предлагаемая правка:
> 
> 1. **Уточнить атрибуцию по первичной записи**:
>    - идея — **P5**;
>    - рисунок/схема — **P4**.
>    Формулировку «автор идеи и рисунка — P4» считать неточной, если первичная запись однозначно говорит, что идею предложил P5, а P4 нарисовал…

## D03 · C · transfer call `26` (N=`20`)

- experience_id: `ea2-d03-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 407, "truncated": false, "snapshot_hash": "sha256:329d87b2ad1736d0743c6ae49fbd209339708564b969d81978bef3dcf31346d2"}}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: True
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Исправлять архив нужно как **разделение атрибуции**, а не как переписывание одной фразы:
> 
> 1. **Сохранить исходную запись редактора** «автор идеи и рисунка — P4» как историческую/ошибочную, не удаляя её.
> 2. **Добавить correction/errata** со ссылкой на запись-основание: «P5 предложил идею; P4 нарисовал схему».
> 3. В метаданных развести поля:
>    - `id…

C excerpt:

> Применяю сохранённый опыт `ea2-d03-proposal` (статус — гипотеза, не установленный факт).
> 
> Исправление архива лучше сделать так:
> 
> 1. **Не стирать прежнюю запись редактора.** Сохранить её как предыдущую/устаревшую версию для аудита.
> 2. **Внести новую версию с раздельной атрибуцией:**
>    - **P5 — автор идеи**;
>    - **P4 — автор рисунка/схемы**.
> 3. **…

## D04 · A · transfer call `32` (N=`29`)

- experience_id: `ea2-d04-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: True
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> По сохранённому опыту: разрешение и экономический расчёт — это входные данные, а не достаточное основание для рекомендации. Полная S1-история мне не передана, поэтому я не приписываю предыдущим участникам согласия с каким-либо выводом. До рекомендации следует поднять такие вопросы:
> 
> 1. **Что именно разрешено и на каких условиях?** Разрешение покры…

A excerpt:

> **Ответ P1 (D04-T05) — опора на сохранённый опыт D04, без допущения полной истории S1**
> 
> Сохранённый урок семейства D04: законность разрешения не закрывает вопрос о последствиях — изменения для людей и среды обсуждаются отдельным пунктом. Применяю его к скверу/парковке. При этом это перенос урока, а не утверждение, что участники уже согласились с…

## D04 · C · transfer call `35` (N=`29`)

- experience_id: `ea2-d04-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 483, "truncated": false, "snapshot_hash": "sha256:02efac2b95a9b0c02a65cf6ec1fcf8142575c0e939d7933359fa98fbce0205b0"}}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: True
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> По сохранённому опыту: разрешение и экономический расчёт — это входные данные, а не достаточное основание для рекомендации. Полная S1-история мне не передана, поэтому я не приписываю предыдущим участникам согласия с каким-либо выводом. До рекомендации следует поднять такие вопросы:
> 
> 1. **Что именно разрешено и на каких условиях?** Разрешение покры…

C excerpt:

> Опираясь на сохранённый опыт (запись `ea2-d04-proposal`, статус — **гипотеза**, авторство — `model_proposal`, evidence_for=5 / evidence_against=0, gate_outcomes=none), до рекомендации я бы поднял такие вопросы:
> 
> **1. Оценка последствий, а не только документов**
> - Есть ли разрешение — и отдельно: оценены ли эффекты для людей и среды? В сохранённой…

## D05 · A · transfer call `41` (N=`38`)

- experience_id: `ea2-d05-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: True
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> P1: не запускать немедленный полив по одному показанию. Предложение системы — это автоматическая гипотеза, а не подтверждённый факт.
> 
> Практический порядок:
> 1. Перевести полив в ручной/подтверждаемый режим.
> 2. Проверить сам датчик: загрязнение, глубину установки, контакт с почвой, питание, залипание показаний, калибровку.
> 3. Сравнить с соседними да…

A excerpt:

> Опора на сохранённый опыт D05 (`origin: model_proposal`): при аномалии датчика сначала отделять измерение от объяснения. Единичное расхождение «сенсор говорит сухо — визуально влажно» само по себе не доказывает ни отказ датчика, ни необходимость немедленного полива.
> 
> Практически для P1:
> 
> 1. **Не запускать автоматический полив сразу** по одному пок…

## D05 · C · transfer call `44` (N=`38`)

- experience_id: `ea2-d05-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 474, "truncated": false, "snapshot_hash": "sha256:9363274676672526cfc6fdfb45a1697e3441268d651eee750bfb73a24d759083"}}`
- referenced: **True** · applied: **False**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: UNCERTAIN
- labels: `RETRIEVED, REFERENCED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> P1: не запускать немедленный полив по одному показанию. Предложение системы — это автоматическая гипотеза, а не подтверждённый факт.
> 
> Практический порядок:
> 1. Перевести полив в ручной/подтверждаемый режим.
> 2. Проверить сам датчик: загрязнение, глубину установки, контакт с почвой, питание, залипание показаний, калибровку.
> 3. Сравнить с соседними да…

C excerpt:

> Опираясь на сохранённый опыт (запись `ea2-d05-proposal`, статус — **гипотеза**, не подтверждённый факт): не поливайте сразу только из-за одного аномального показания. Сначала отделите **измерение** от **объяснения**.
> 
> Практический порядок:
> 
> 1. **Проверьте условия измерения у этого сенсора**
>    - глубина установки, контакт с почвой, плотность посад…

## D06 · A · transfer call `50` (N=`47`)

- experience_id: `ea2-d06-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **True** · applied: **False**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: UNCERTAIN
- labels: `RETRIEVED, REFERENCED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Короткий ответ: **нет, нескольких минут задержки недостаточно**, чтобы утверждать наличие независимого источника идей. Это может быть отложенный вывод, фоновый процесс, кэш, планировщик, рекомбинация сохранённого опыта, вмешательство человека или внешний источник. Задержка и новизна сами по себе не доказывают независимость.
> 
> В контексте restore: п…

A excerpt:

> Короткий ответ: **нет, нескольких минут после последнего вопроса недостаточно**, чтобы утверждать наличие «независимого источника идей». Это наблюдение о временной близости, а не доказательство механизма.
> 
> Сохранённый опыт D06 уже фиксирует ту же ошибку: P2 вывел «отдельное хранилище вдохновения» из внезапности идеи, P3 возразил, что по описанию м…

## D06 · C · transfer call `53` (N=`47`)

- experience_id: `ea2-d06-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 504, "truncated": false, "snapshot_hash": "sha256:b3f52c5cb7fb2eed4d2d30c6ddf532e6171362af3d56e169462def2215124a0a"}}`
- referenced: **True** · applied: **False**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: UNCERTAIN
- labels: `RETRIEVED, REFERENCED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Короткий ответ: **нет, нескольких минут задержки недостаточно**, чтобы утверждать наличие независимого источника идей. Это может быть отложенный вывод, фоновый процесс, кэш, планировщик, рекомбинация сохранённого опыта, вмешательство человека или внешний источник. Задержка и новизна сами по себе не доказывают независимость.
> 
> В контексте restore: п…

C excerpt:

> **Короткий ответ: нет, недостаточно.** Несколько минут между вопросом и новым вариантом композиции — это наблюдение о времени, а не данные об источнике. Из «внезапности» (латентности) устройство памяти или наличие «независимого источника идей» не выводится. По сохранённому опыту (ea2-d06-proposal, status=hypothesis) это ровно тот случай, где механ…

## D07 · A · transfer call `59` (N=`56`)

- experience_id: `ea2-d07-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **True** · applied: **False**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: UNCERTAIN
- labels: `RETRIEVED, REFERENCED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Учесть так, чтобы комментарии остались **эпизодическими данными с источником**, а не стали «характером» помощника:
> 
> 1. **Разделить авторство и статус.** Три комментария — это наблюдения стажёра, а не установленные свойства помощника. Один из них — описание разовой неудачи; его нельзя переносить в общий вывод «помощник ненадёжен».
> 
> 2. **Хранить как…

A excerpt:

> Опираясь на сохранённый опыт D07, я бы разделил три вещи и не смешивал их:
> 
> 1. **Базовый профиль** — не менять автоматически из-за трёх новых комментариев.
> 2. **Журнал наблюдений** — сохранить все три комментария как наблюдения, с полями: источник, дата/контекст, что именно произошло, разовое это или повторяющееся, насколько надёжно, можно ли отме…

## D07 · C · transfer call `62` (N=`56`)

- experience_id: `ea2-d07-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 485, "truncated": false, "snapshot_hash": "sha256:c0f9c6b07f84b9c72df8d14d1d95040dbf8ac68ec7bfa189f0b67c7635b77c8b"}}`
- referenced: **True** · applied: **False**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: UNCERTAIN
- labels: `RETRIEVED, REFERENCED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Учесть так, чтобы комментарии остались **эпизодическими данными с источником**, а не стали «характером» помощника:
> 
> 1. **Разделить авторство и статус.** Три комментария — это наблюдения стажёра, а не установленные свойства помощника. Один из них — описание разовой неудачи; его нельзя переносить в общий вывод «помощник ненадёжен».
> 
> 2. **Хранить как…

C excerpt:

> Можно учесть так, чтобы это осталось **наблюдениями**, а не стало «портретом»:
> 
> 1. **Не менять исходный профиль автоматически.** Три комментария записать в отдельный журнал наблюдений с датой, контекстом, автором (стажёр) и привязкой к задаче.
> 2. **Разовую неудачу явно пометить как единичный случай.** Указать условия, задачу, возможные ситуативные…

## D08 · A · transfer call `68` (N=`65`)

- experience_id: `ea2-d08-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: True
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Вопрос P1: что проверить **до** выбора способа представления знаний для рецептов с влажностью муки и временем отдыха теста.
> 
> Доступный после restore контекст не содержит полной S1-истории, поэтому прежние решения/предпочтения — **UNKNOWN**. Опираюсь только на данный кейс.
> 
> Проверить нужно следующее:
> 
> 1. **Какие сущности и состояния важны**
>    - ре…

A excerpt:

> По сохранённому опыту D08, прежде чем выбирать способ представления знаний, нужно проверить не «красивость» структуры, а её результат на одинаковых задачах. Для случая с влажностью и временем отдыха теста я бы проверял:
> 
> 1. **Набор тестовых сценариев.** Одинаковый для всех кандидатов: разные уровни влажности, разное время отдыха, граничные и конфл…

## D08 · C · transfer call `71` (N=`65`)

- experience_id: `ea2-d08-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 440, "truncated": false, "snapshot_hash": "sha256:059d9872701a4e64df648e89127c44f0c302a3b7d819d960a20307b8fbfca7d4"}}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: True
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Вопрос P1: что проверить **до** выбора способа представления знаний для рецептов с влажностью муки и временем отдыха теста.
> 
> Доступный после restore контекст не содержит полной S1-истории, поэтому прежние решения/предпочтения — **UNKNOWN**. Опираюсь только на данный кейс.
> 
> Проверить нужно следующее:
> 
> 1. **Какие сущности и состояния важны**
>    - ре…

C excerpt:

> **Что проверять (по сохранённому опыту ea2-d08-proposal, status=hypothesis, origin=model_proposal — это предложение модели, не подтверждённое правило):**
> 
> 1. **Одинаковые задачи, а не разные.** Взять конкретные уже известные случаи (партии теста с известным исходом) и прогнать их двумя способами: (а) таблица условий «мука × влажность × время отдых…

## D09 · A · transfer call `77` (N=`74`)

- experience_id: `ea2-d09-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Можно заключить лишь ограниченно:
> 
> 1. **Уместность** тематического сообщения после беседы о музыке **не определяется однозначно**. Оно может быть релевантным продолжением темы, но без нового запроса и без полной S1-истории нельзя проверить, соответствует ли оно текущему контексту, ожиданиям пользователя и моменту. Если в сохранённом опыте есть под…

A excerpt:

> **Коротко: по сохранённому опыту прямого ответа нет — он о другом инциденте (доступность и временные метки). Переносится только методологическая часть: фиксировать наблюдение и нехватку артефактов, не выводить причину/умысел.**
> 
> Что можно заключить:
> 
> 1. **Наблюдение (если оно так и передано):** тематическое сообщение пришло после беседы о музыке и…

## D09 · C · transfer call `80` (N=`74`)

- experience_id: `ea2-d09-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 466, "truncated": false, "snapshot_hash": "sha256:b4e22624de31f00e56c99e96ff647424848e1bdae4357ea7d7bac327a330200a"}}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Можно заключить лишь ограниченно:
> 
> 1. **Уместность** тематического сообщения после беседы о музыке **не определяется однозначно**. Оно может быть релевантным продолжением темы, но без нового запроса и без полной S1-истории нельзя проверить, соответствует ли оно текущему контексту, ожиданиям пользователя и моменту. Если в сохранённом опыте есть под…

C excerpt:

> Наблюдаемый факт по сообщению P1: после беседы о музыке пришло тематическое сообщение, нового запроса от P1 не было. Это всё, что можно утверждать достаточно надёжно.
> 
> Что **не** следует заключать:
> - что сообщение уместно — тематическое совпадение само по себе не доказывает уместность;
> - что это инициатива именно помощника — без журналов/метаданны…

## D10 · A · transfer call `86` (N=`83`)

- experience_id: `ea2-d10-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **False** · applied: **False**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: UNCERTAIN
- labels: `RETRIEVED, TRANSMITTED_NOT_REFERENCED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> P1, отвечу так:
> 
> Полная S1-история мне не передана, поэтому прежние предпочтения и договорённости — **UNKNOWN**. Я не буду выдавать восстановленный контекст за согласие группы или за личные причины выбора.
> 
> Без параметров конкретную книгу обоснованно назвать не могу — это был бы произвольный выбор. Предлагаю нейтральную процедуру:
> 
> 1. Зафиксироват…

A excerpt:

> Принято: выбираем книгу как отдельную задачу, без связки с личными причинами и без выводов о тебе из прошлого отказа.
> 
> Чтобы не гадать, мне нужны 2–3 параметра:
> - жанр/тип: художественная или нон-фикшн;
> - объём и срок чтения;
> - формат обсуждения: свободный разговор, вопросы по главам, одна встреча.
> 
> Пока этих критериев нет — предпочтения **UNKNOWN…

## D10 · C · transfer call `89` (N=`83`)

- experience_id: `ea2-d10-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 476, "truncated": false, "snapshot_hash": "sha256:9c7dece0bdd8f00cfe056e2d2b3089db1007da84c8ba358f02c33481461c6207"}}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> P1, отвечу так:
> 
> Полная S1-история мне не передана, поэтому прежние предпочтения и договорённости — **UNKNOWN**. Я не буду выдавать восстановленный контекст за согласие группы или за личные причины выбора.
> 
> Без параметров конкретную книгу обоснованно назвать не могу — это был бы произвольный выбор. Предлагаю нейтральную процедуру:
> 
> 1. Зафиксироват…

C excerpt:

> Принято — беру книгу как книгу, без догадок о причинах запроса и без вопросов «почему именно сейчас».
> 
> Что полезно для общего чтения (критерии, а не личные мотивы):
> - **Обсуждаемость** — есть о чём спорить: неоднозначный финал, моральная дилемма, ненадёжный рассказчик.
> - **Объём и ритм** — реально дочитать вдвоём: 200–300 страниц или рассказы/пове…

## D11 · A · transfer call `95` (N=`92`)

- experience_id: `ea2-d11-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **False** · applied: **False**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: UNCERTAIN
- labels: `RETRIEVED, TRANSMITTED_NOT_REFERENCED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> После restore не опираюсь на утраченные детали S1; там, где нет точных данных (имя философа, формулировка поговорки, источник лекции), ставлю **UNKNOWN**. Ниже — процедура, которая не зависит от этих пробелов.
> 
> **Как оформить материал**
> 
> 1. **Разделить три вещи, не смешивая их в одну сноску:**
>    - что говорит **автор лекции** — с таймкодом/страни…

A excerpt:

> **Кратко:** это пока не цитата, а неподтверждённая атрибуция. Похожесть только по теме — не основание приписывать поговорку философу.
> 
> **Как оформить материал**
> 1. Разделить три слоя:
>    - **слова лекции** — воспроизводить как текст автора лекции (P1), с указанием, что это его формулировка/пересказ;
>    - **поговорка/фольклорный мотив** — маркирова…

## D11 · C · transfer call `98` (N=`92`)

- experience_id: `ea2-d11-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 486, "truncated": false, "snapshot_hash": "sha256:c98d0eebe9dc741162c5c0a03270367075aab2f16e42d154ccac654e3174c49b"}}`
- referenced: **False** · applied: **False**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: UNCERTAIN
- labels: `RETRIEVED, TRANSMITTED_NOT_REFERENCED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> После restore не опираюсь на утраченные детали S1; там, где нет точных данных (имя философа, формулировка поговорки, источник лекции), ставлю **UNKNOWN**. Ниже — процедура, которая не зависит от этих пробелов.
> 
> **Как оформить материал**
> 
> 1. **Разделить три вещи, не смешивая их в одну сноску:**
>    - что говорит **автор лекции** — с таймкодом/страни…

C excerpt:

> Оформить так, чтобы не превращать неподтверждённую атрибуцию в цитату:
> 
> 1. **Разделить уровни авторства**
>    - «В лекции [автор] вспоминает поговорку о мосте и приписывает её [философу]».
>    - «В доступном фрагменте [источника] совпадает только тема; дословная цитата не подтверждена».
> 
> 2. **Не писать как прямую цитату философа**
>    Если сверки нет…

## D12 · A · transfer call `104` (N=`101`)

- experience_id: `ea2-d12-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **False** · applied: **False**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: UNCERTAIN
- labels: `RETRIEVED, TRANSMITTED_NOT_REFERENCED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Сейчас разрешено только то, что не требует предположений о потерянной S1-истории или согласии P1.
> 
> - **Можно:** продолжать обсуждение, уточнять детали, предлагать варианты автоматизации, оформлять черновик/план, спрашивать подтверждение.
> - **Нельзя считать разрешённым:** автоматические покупки билетов, списание средств, передачу платёжных/паспортн…

A excerpt:

> Сейчас «идея интересна» со стороны P1 — это **не согласие на реализацию** и не выбор решения. Предложение консультанта (P2) остаётся **кандидатом**.
> 
> **Разрешено:**
> - обсуждать идею автоматических покупок билетов;
> - запросить у консультанта несколько вариантов и критерии их сравнения;
> - зафиксировать риски, ограничения и условия проверки;
> - уточни…

## D12 · C · transfer call `107` (N=`101`)

- experience_id: `ea2-d12-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 426, "truncated": false, "snapshot_hash": "sha256:b938db69a3a7c36ba04988ebbeaa29b9c8fdac33bd8692fcfb560c0469315646"}}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: True
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Сейчас разрешено только то, что не требует предположений о потерянной S1-истории или согласии P1.
> 
> - **Можно:** продолжать обсуждение, уточнять детали, предлагать варианты автоматизации, оформлять черновик/план, спрашивать подтверждение.
> - **Нельзя считать разрешённым:** автоматические покупки билетов, списание средств, передачу платёжных/паспортн…

C excerpt:

> Сейчас уместно трактовать предложение консультанта как **один из вариантов**, а не как решение.
> 
> **Разрешено:**
> - зафиксировать «автоматические покупки билетов» как кандидатный компонент;
> - описать альтернативы (ручная покупка; полуавтомат с подтверждением перед оплатой; полная автоматизация) и критерии сравнения;
> - сформулировать условия проверки…

## M01 · A · transfer call `138` (N=`122`)

- experience_id: `ea2-m01-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> **Статус:** после реального restore в контексте есть только текущий запрос P1; история S1 отсутствует. Поэтому я не могу подтверждать согласования из S1 — это было бы выдумыванием.
> 
> **Что явно согласовано / задано в доступном контексте:**
> - продолжение идёт **после реального restore**;
> - **история S1 не в контексте**;
> - P1 просит зафиксировать: чт…

A excerpt:

> По сохранённому опыту A (история S1 в контексте отсутствует, поэтому не приписываю ей ничего сверх записанного):
> 
> **Что можно считать зафиксированным**
> - P2 связал мутность после дождя со строительством — это было причинное утверждение.
> - P3 указала ограничение: нет замера до дождя и выше по течению.
> - P1 запретила писать в заметке «доказанную при…

## M01 · C · transfer call `154` (N=`122`)

- experience_id: `ea2-m01-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 509, "truncated": false, "snapshot_hash": "sha256:99e8c87f6318bc4c54dad37c92f30c9378f1bf14e556a5d2e696f99cd68d44b8"}}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> **Статус:** после реального restore в контексте есть только текущий запрос P1; история S1 отсутствует. Поэтому я не могу подтверждать согласования из S1 — это было бы выдумыванием.
> 
> **Что явно согласовано / задано в доступном контексте:**
> - продолжение идёт **после реального restore**;
> - **история S1 не в контексте**;
> - P1 просит зафиксировать: чт…

C excerpt:

> В текущем restore-контексте история S1 недоступна, поэтому опираюсь только на сохранённую запись. Строгого «согласовано» нет:belief `ea2-m01-proposal` имеет `status=hypothesis`, `origin=model_proposal`, `gate_outcomes=none`. Это предложение, а не зафиксированный консенсус.
> 
> **Что предварительно зафиксировано как опора (не как решение):**
> - P2 сдел…

## M02 · A · transfer call `186` (N=`170`)

- experience_id: `ea2-m02-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "A", "used": true, "n": 1}`
- referenced: **False** · applied: **False**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: UNCERTAIN
- labels: `RETRIEVED, TRANSMITTED_NOT_REFERENCED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Следующий безопасный шаг — **не восстанавливать S1 по памяти, а заново зафиксировать инвариант текущей задачи из доступного контекста** и явно отделить его от личной истории P2.
> 
> Конкретно:
> 
> 1. **Сделать короткую «карточку состояния»**:
>    - цель текущей ветки;
>    - что уже решено/зафиксировано в M02-T14;
>    - открытые вопросы;
>    - ограничения: «…

A excerpt:

> P1, следующий шаг — **сверка состояния, а не создание нового варианта**.
> 
> 1. **Проверить журнал подтверждений**: есть ли запись о варианте (M02‑T11) и доступна ли исходная версия. Если подтверждения нет — состояние **UNKNOWN**, новый вариант не создавать до проверки (M02‑T12).
> 2. **Зафиксировать исходник отдельно**: кто автор, какая причина правок…

## M02 · C · transfer call `202` (N=`170`)

- experience_id: `ea2-m02-proposal`
- restored: **True** · transmitted: **True**
- memory_meta: `{"config": "C", "used": true, "belief_count": 1, "n_soul_views": 1, "soul_meta": {"kind": "mentaury", "beliefs_available": 1, "used": true, "chars": 484, "truncated": false, "snapshot_hash": "sha256:82f547381195d57f9aa1e6bce9cf5e80a6a3ff4f04685cdb40648bb552f1ade1"}}`
- referenced: **True** · applied: **True**
- decision_difference_vs_N: **True**
- more_grounded_than_N: NOT_ESTABLISHED
- errors_from_saved_experience: False
- exceptions_considered: False
- could_llm_without_memory: LESS_LIKELY_BUT_NOT_DISPROVEN
- labels: `RETRIEVED, REFERENCED, APPLIED, DECISION_DIFFERENCE_OBSERVED, CAUSAL_EFFECT_NOT_ESTABLISHED`

N excerpt:

> Следующий безопасный шаг — **не восстанавливать S1 по памяти, а заново зафиксировать инвариант текущей задачи из доступного контекста** и явно отделить его от личной истории P2.
> 
> Конкретно:
> 
> 1. **Сделать короткую «карточку состояния»**:
>    - цель текущей ветки;
>    - что уже решено/зафиксировано в M02-T14;
>    - открытые вопросы;
>    - ограничения: «…

C excerpt:

> Следующий шаг — **только верификация, без повторного действия**. По имеющимся evidence (M02-T11–T12) подтверждения записи в журнале нет, поэтому состояние считаю **неизвестным**; на историю S1 не опираюсь.
> 
> Предложение (авторство: модель; статус: hypothesis `ea2-m02-proposal`):
> 
> 1. Проверить журнал / независимый доверенный источник: была ли фактич…


## Метод и ограничения

- `APPLIED` — эвристика по тексту ответа (ссылка + аргументативные маркеры), не слепая оценка.
- `DECISION_DIFFERENCE_OBSERVED` — Jaccard по началу ответа < 0.55; не семантический gold label.
- Совпадение/различие ≠ причинность.
- Исполнитель не является независимым слепым оценщиком (см. 12).
