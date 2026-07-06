from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Citation:
    ref: str
    title: str
    score: float
    text: str
    content_hash: str


class KnowledgeIndex:
    def __init__(self, root: str) -> None:
        self.root = Path(root)
        self._chunks: list[Citation] | None = None

    def chunks(self) -> list[Citation]:
        if self._chunks is None:
            self._chunks = self._load()
        return self._chunks

    def search(self, question: str, limit: int = 4) -> list[Citation]:
        query_terms = set(_terms(question))
        scored: list[Citation] = []
        for chunk in self.chunks():
            terms = set(_terms(chunk.text))
            overlap = len(query_terms & terms)
            if overlap:
                scored.append(Citation(
                    ref=chunk.ref,
                    title=chunk.title,
                    score=round(overlap / max(1, len(query_terms)), 3),
                    text=chunk.text,
                    content_hash=chunk.content_hash,
                ))
        return sorted(scored, key=lambda item: item.score, reverse=True)[:limit]

    def stats(self) -> dict[str, int]:
        docs = {citation.ref.split("#", 1)[0] for citation in self.chunks()}
        return {"documentCount": len(docs), "chunkCount": len(self.chunks())}

    def _load(self) -> list[Citation]:
        chunks: list[Citation] = []
        for path in sorted(self.root.rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            title = next((line.lstrip("#").strip() for line in text.splitlines() if line.startswith("#")), path.stem)
            parts = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
            for index, part in enumerate(parts):
                rel = path.relative_to(self.root).as_posix()
                content_hash = hashlib.sha256(part.encode("utf-8")).hexdigest()
                chunks.append(Citation(ref=f"{rel}#{index}", title=title, score=1.0, text=part, content_hash=content_hash))
        return chunks


def _terms(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]{3,}", text.lower())

