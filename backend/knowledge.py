"""Knowledge source loader and the search_career_paths tool.

career_paths.md lives in its own folder (../knowledge) and is split into one
section per `## ` heading: the four career paths plus the "Choosing a path"
guide. A question is scored against each section, with extra weight on the
section title and its Keywords line, and the best matches are returned.
"""

import os
import re
from pathlib import Path

from langchain.tools import tool

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "knowledge" / "career_paths.md"
KNOWLEDGE_PATH = Path(os.getenv("KNOWLEDGE_PATH", DEFAULT_PATH))

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "can", "do", "does", "for", "from",
    "how", "i", "in", "is", "it", "me", "my", "of", "on", "or", "should", "so",
    "that", "the", "to", "what", "which", "with", "you", "your", "want", "need",
    "become", "know", "have", "get", "into", "about", "would", "like", "am",
}

# Common short forms users type, expanded so they hit the document's wording.
SYNONYMS = {
    "ds": "data scientist",
    "mle": "machine learning engineer",
    "ml": "machine learning",
    "ai": "ai engineer",
    "genai": "generative ai",
    "llms": "llm",
    "k8s": "kubernetes",
    "devops": "devops mlops",
    "analyst": "analyst data scientist",
}

# Extra trigger words for the non-path "Choosing a path" section.
CHOOSING_KEYWORDS = (
    "choose choosing which path suits suit best background switch switching "
    "change move recommend recommendation unsure fresher graduate interest "
    "compare difference versus vs"
)


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9+#/.-]+", text.lower()) if t not in STOPWORDS]


def _load_sections() -> list[dict]:
    text = KNOWLEDGE_PATH.read_text(encoding="utf-8")
    sections = []
    for chunk in re.split(r"(?m)^## ", text)[1:]:
        title, _, body = chunk.partition("\n")
        title = title.strip()
        if title.lower() == "at a glance":
            continue  # overview, used only as the fallback below
        kw_match = re.search(r"\*\*Keywords:\*\*(.+)", body)
        keywords = kw_match.group(1) if kw_match else ""
        if title.lower().startswith("choosing"):
            keywords += " " + CHOOSING_KEYWORDS
        sections.append({
            "title": title,
            "content": f"## {title}\n{body.strip()}",
            "title_tokens": set(_tokens(title)),
            "keyword_phrases": [k.strip().lower() for k in keywords.split(",") if k.strip()],
            "keyword_tokens": set(_tokens(keywords)),
            "body_tokens": _tokens(body),
        })
    return sections


def _overview() -> str:
    text = KNOWLEDGE_PATH.read_text(encoding="utf-8")
    m = re.search(r"(?ms)^## At a glance.*?(?=^## )", text)
    return m.group(0).strip() if m else ""


SECTIONS = _load_sections()


def search(query: str, max_sections: int = 2) -> list[dict]:
    """Return the sections that best match the query, best first."""
    q = query.lower()
    for short, full in SYNONYMS.items():
        q = re.sub(rf"\b{re.escape(short)}\b", f"{short} {full}", q)
    q_tokens = _tokens(q)

    scored = []
    for s in SECTIONS:
        score = 0.0
        for phrase in s["keyword_phrases"]:  # whole keyword phrases, e.g. "ml engineer"
            if " " in phrase and phrase in q:
                score += 6
        for t in q_tokens:
            if t in s["title_tokens"]:
                score += 4
            if t in s["keyword_tokens"]:
                score += 3
            score += min(s["body_tokens"].count(t), 3) * 0.5
        scored.append((score, s))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[0][0] if scored else 0
    if top <= 0:
        return []
    return [s for score, s in scored[:max_sections] if score >= top * 0.5]


@tool
def search_career_paths(query: str) -> str:
    """Search the CareerBuddy knowledge base of career paths in Data Science, AI and ML
    (Data Scientist, Machine Learning Engineer, AI Engineer, MLOps Engineer, and a guide
    for choosing between them). Returns the matching sections with role, prerequisites,
    mandatory skills, good-to-have skills, career progression, first steps and keywords.
    Use a query that names the path(s) and/or the user's background and skills."""
    results = search(query)
    if not results:
        return (
            "No section matched this query closely. Overview of all paths:\n\n"
            + _overview()
        )
    return "\n\n---\n\n".join(s["content"] for s in results)
