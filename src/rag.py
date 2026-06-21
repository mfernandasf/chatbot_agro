import os
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src import config

KB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "knowledge_base.md")


def _split_into_chunks(markdown_text: str) -> list[dict]:
    """Divide o markdown em chunks por cada seção '## Título'."""
    parts = re.split(r"\n##\s+", markdown_text)
    chunks = []
    for part in parts:
        part = part.strip()
        if not part or part.startswith("# "):
            continue
        lines = part.split("\n", 1)
        title = lines[0].strip()
        body = lines[1].strip() if len(lines) > 1 else ""
        if body:
            chunks.append({"title": title, "text": f"{title}\n{body}"})
    return chunks


class KnowledgeBase:
    """Índice TF-IDF em memória sobre os chunks da base de conhecimento."""

    def __init__(self, kb_path: str = KB_PATH):
        with open(kb_path, "r", encoding="utf-8") as f:
            raw_text = f.read()

        self.chunks = _split_into_chunks(raw_text)
        self.vectorizer = TfidfVectorizer(strip_accents="unicode", lowercase=True)
        self.matrix = self.vectorizer.fit_transform([c["text"] for c in self.chunks])

    def retrieve(self, query: str, top_k: int = config.RAG_TOP_K) -> list[dict]:
        if not query.strip():
            return []
        query_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self.matrix).flatten()
        ranked_idx = scores.argsort()[::-1][:top_k]
        results = []
        for idx in ranked_idx:
            if scores[idx] > 0:  # ignora trechos sem nenhuma relação
                results.append({**self.chunks[idx], "score": float(scores[idx])})
        return results


def format_context(chunks: list[dict]) -> str:
    if not chunks:
        return ""
    formatted = "\n\n".join(f"[{c['title']}]\n{c['text']}" for c in chunks)
    return (
        "Use as informações abaixo, extraídas da base de conhecimento "
        "agrícola, para fundamentar sua resposta quando forem relevantes. "
        "Não cite os títulos das seções literalmente para o usuário.\n\n"
        f"{formatted}"
    )