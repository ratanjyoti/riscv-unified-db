import re
from pathlib import Path

from .chunk_schema import Chunk


class AsciiDocChunker:
    def __init__(self, classifier=None):
        self.classifier = classifier
        self.stats = {
            "raw_candidates": 0,
            "accepted": 0,
            "rejected": 0,
            "drop_reasons": {},
            "confidence_distribution": {},
        }

    def chunk_file(self, path: str | Path) -> list[dict]:
        path = Path(path)
        raw_text = path.read_text(encoding="utf-8")

        chunks = []
        hierarchy: list[str] = []

        for block in self._split_sections(raw_text, hierarchy):
            cleaned = self._clean_text(block["text"])
            if not cleaned:
                continue

            for sentence in self._split_sentences(cleaned):
                self.stats["raw_candidates"] += 1

                result = self._classify(sentence)

                if not result["keep"]:
                    self._record_drop(result["reason"])
                    continue

                chunk = Chunk(
                    source_file=str(path),
                    source_type="adoc",
                    text=sentence,
                    section_hierarchy=block["section_hierarchy"],
                    classification=result["classification"],
                    confidence=result["confidence"],
                    metadata={"line": block.get("line")},
                )

                chunks.append(chunk.to_dict())
                self.stats["accepted"] += 1
                self._record_confidence(result["confidence"])

        return chunks

    def _split_sections(self, text: str, hierarchy: list[str]) -> list[dict]:
        blocks = []
        current_lines = []
        current_hierarchy = ["Preamble"]

        lines = text.splitlines()

        for line_no, line in enumerate(lines, start=1):
            match = re.match(r"^(=+)\s+(.*)", line.strip())

            if match:
                if current_lines:
                    blocks.append(
                        {
                            "text": "\n".join(current_lines),
                            "section_hierarchy": current_hierarchy.copy(),
                            "line": line_no,
                        }
                    )
                    current_lines = []

                level = len(match.group(1))
                title = match.group(2).strip()

                current_hierarchy = current_hierarchy[: level - 1]
                current_hierarchy.append(title)
            else:
                current_lines.append(line)

        if current_lines:
            blocks.append(
                {
                    "text": "\n".join(current_lines),
                    "section_hierarchy": current_hierarchy.copy(),
                    "line": len(lines),
                }
            )

        return blocks

    def _clean_text(self, text: str) -> str:
        text = re.sub(r"\[\[.*?\]\]", "", text)
        text = re.sub(r"<<.*?>>", "", text)
        text = re.sub(r"\|===.*?\|===", "", text, flags=re.DOTALL)
        text = re.sub(r"//.*", "", text)
        text = re.sub(r"\*|_|`", "", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    def _split_sentences(self, text: str) -> list[str]:
        parts = re.split(r"(?<=[.;])\s+(?=[A-Z])", text)

        final_parts = []
        for part in parts:
            sub_parts = re.split(r"(?=\b(?:If|When|Unless|Otherwise)\b)", part)
            final_parts.extend(sub_parts)

        return [p.strip() for p in final_parts if len(p.strip()) > 25]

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