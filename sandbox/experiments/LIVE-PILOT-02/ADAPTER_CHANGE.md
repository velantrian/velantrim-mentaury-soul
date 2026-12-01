# Lab adapter LIVE-PILOT-02

Изменён только workroot unpack `obslab/llm.py::DEFAULT_PARAMS`:

- thinking enabled + reasoning_effort=max
- max_tokens ceiling 65536 (runner задаёт адаптивно ниже; auth ceiling 131072)

Ядро Soul не изменялось. Архивы Continuity в Git не перепаковывались.
