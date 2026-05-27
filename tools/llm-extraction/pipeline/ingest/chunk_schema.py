from dataclasses import dataclass, field
from typing import Any


@dataclass
class Chunk:
    source_file: str
    source_type: str
    text: str
    section_hierarchy: list[str] = field(default_factory=list)
    classification: str | None = None
    confidence: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_file": self.source_file,
            "source_type": self.source_type,
            "text": self.text,
            "section_hierarchy": self.section_hierarchy,
            "classification": self.classification,
            "confidence": self.confidence,
            "metadata": self.metadata,
        }
    