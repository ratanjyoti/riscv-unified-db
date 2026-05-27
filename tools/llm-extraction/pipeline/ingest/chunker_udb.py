from pathlib import Path
from typing import Any

import yaml

from .chunk_schema import Chunk


class UDBChunker:
    def __init__(self, classifier=None):
        self.classifier = classifier
        self.stats = {
            "raw_candidates": 0,
            "accepted": 0,
            "rejected": 0,
            "drop_reasons": {},
            "confidence_distribution": {},
        }

    def chunk_directory(self, directory: str | Path) -> list[dict]:
        directory = Path(directory)
        chunks = []

        for path in directory.rglob("*.yaml"):
            chunks.extend(self.chunk_file(path))

        return chunks

    def chunk_file(self, path: str | Path) -> list[dict]:
        path = Path(path)

        with path.open(encoding="utf-8") as file:
            data = yaml.safe_load(file) or {}

        text_units = self._extract_text_units(data)
        chunks = []

        for text in text_units:
            self.stats["raw_candidates"] += 1
            result = self._classify(text)

            if not result["keep"]:
                self._record_drop(result["reason"])
                continue

            chunk = Chunk(
                source_file=str(path),
                source_type="udb",
                text=text,
                section_hierarchy=[str(data.get("kind", "unknown"))],
                classification=result["classification"],
                confidence=result["confidence"],
                metadata={
                    "name": data.get("name"),
                    "kind": data.get("kind"),
                    "definedBy": data.get("definedBy"),
                },
            )

            chunks.append(chunk.to_dict())
            self.stats["accepted"] += 1
            self._record_confidence(result["confidence"])

        return chunks

    def _extract_text_units(self, data: dict[str, Any]) -> list[str]:
        fields = []

        for key in ["name", "kind", "description", "definedBy"]:
            value = data.get(key)
            if value:
                fields.append(f"{key}: {value}")

        if not fields:
            return []

        return ["\n".join(fields)]

    def _classify(self, text: str) -> dict:
        if self.classifier:
            return self.classifier.classify(text)

        return {
            "keep": True,
            "reason": None,
            "classification": "unknown",
            "confidence": 0.5,
        }

    def _record_drop(self, reason: str | None) -> None:
        self.stats["rejected"] += 1
        reason = reason or "unknown"
        self.stats["drop_reasons"][reason] = self.stats["drop_reasons"].get(reason, 0) + 1

    def _record_confidence(self, confidence: float | None) -> None:
        key = str(confidence)
        self.stats["confidence_distribution"][key] = (
            self.stats["confidence_distribution"].get(key, 0) + 1
        )