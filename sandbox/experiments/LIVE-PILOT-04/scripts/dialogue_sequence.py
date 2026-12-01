#!/usr/bin/env python3
"""Лабораторная возможность принимать последовательности реплик с метаданными.

Не загружает конфиденциальные диалоги. Не имитирует отсутствующие реплики.
Не отправляет данные в DeepSeek / публичный GitHub.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator


REQUIRED_TURN_FIELDS = ("turn_id", "author", "timestamp_utc", "source", "text")


@dataclass
class DialogueTurn:
    turn_id: str
    author: str
    timestamp_utc: str
    source: str
    text: str
    context: dict[str, Any] | None = None

    def to_value(self) -> dict[str, Any]:
        return {
            "turn_id": self.turn_id,
            "author": self.author,
            "timestamp_utc": self.timestamp_utc,
            "source": self.source,
            "text": self.text,
            "context": self.context or {},
        }


class DialogueSequenceError(ValueError):
    pass


def validate_turn(obj: dict[str, Any]) -> DialogueTurn:
    missing = [k for k in REQUIRED_TURN_FIELDS if k not in obj]
    if missing:
        raise DialogueSequenceError(f"missing fields: {missing}")
    for k in REQUIRED_TURN_FIELDS:
        if not isinstance(obj[k], str) or not obj[k].strip():
            raise DialogueSequenceError(f"{k} must be non-empty string")
    ctx = obj.get("context")
    if ctx is not None and not isinstance(ctx, dict):
        raise DialogueSequenceError("context must be object when present")
    return DialogueTurn(
        turn_id=obj["turn_id"],
        author=obj["author"],
        timestamp_utc=obj["timestamp_utc"],
        source=obj["source"],
        text=obj["text"],
        context=ctx,
    )


def load_dialogue_sequence(path: Path) -> list[DialogueTurn]:
    """Читает jsonl последовательность. Пустые строки пропускает. Не додумывает реплики."""
    turns: list[DialogueTurn] = []
    seen: set[str] = set()
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise DialogueSequenceError(f"line {i}: json error: {exc}") from exc
        turn = validate_turn(obj)
        if turn.turn_id in seen:
            raise DialogueSequenceError(f"duplicate turn_id: {turn.turn_id}")
        seen.add(turn.turn_id)
        turns.append(turn)
    return turns


def iter_by_author(turns: list[DialogueTurn], author: str) -> Iterator[DialogueTurn]:
    for t in turns:
        if t.author == author:
            yield t


def separate_participants(turns: list[DialogueTurn]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for t in turns:
        out.setdefault(t.author, []).append(t.to_value())
    return out


def readiness_note() -> dict[str, Any]:
    return {
        "capability": "dialogue_sequence_jsonl",
        "accepts": list(REQUIRED_TURN_FIELDS) + ["context?"],
        "does_not": [
            "auto-fetch Notion/confidential dialogues",
            "invent missing historical turns",
            "push dialogues to DeepSeek or public GitHub",
        ],
        "next_input_expected_from": "ChatGPT corpus packaging (separate)",
    }
