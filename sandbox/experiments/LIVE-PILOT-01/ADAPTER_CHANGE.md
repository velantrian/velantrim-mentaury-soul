# Минимальный лабораторный адаптер LIVE-PILOT-01

Изменён только рабочий unpack Observation Lab (`obslab/llm.py::DEFAULT_PARAMS`):

- было: `thinking.disabled`, `max_tokens=256`
- стало: `thinking.enabled`, `reasoning_effort=max`, `max_tokens=8192`

Ядро Soul не изменялось. Архив Continuity в Git не перепаковывался этим патчем.
