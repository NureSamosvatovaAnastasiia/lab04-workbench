import re
from dataclasses import dataclass

from .vault import Note

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
WIKI_RE = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")


@dataclass
class Chunk:
    id: str
    heading: str  
    text: str 
    embed_text: str 


def _sections(body: str):
    stack: list[tuple[int, str]] = []
    lines: list[str] = []
    in_code = False
    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        match = None if in_code else HEADING_RE.match(line)
        if match:
            yield [t for _, t in stack], "\n".join(lines).strip()
            level = len(match[1])
            stack = [s for s in stack if s[0] < level] + [(level, match[2])]
            lines = []
        else:
            lines.append(line)
    yield [t for _, t in stack], "\n".join(lines).strip()


def _split(text: str, limit: int) -> list[str]:
    parts, current = [], ""
    for paragraph in re.split(r"\n\s*\n", text):
        if current and len(current) + len(paragraph) + 2 > limit:
            parts.append(current)
            current = ""
        current = f"{current}\n\n{paragraph}".strip()
        while len(current) > limit:  # один абзац довший за ліміт
            cut = current.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            parts.append(current[:cut])
            current = current[cut:].strip()
    return parts + [current] if current else parts


def chunk_note(note: Note, chunk_chars: int = 1200) -> list[Chunk]:
    chunks: list[Chunk] = []
    for headings, text in _sections(note.body):
        heading = " > ".join(headings) or note.title
        for part in _split(text, chunk_chars):
            context = (f"Нотатка: {note.title}\nРозділ: {heading}\n"
                       f"Теги: {', '.join(note.tags)}\n\n")
            clean = WIKI_RE.sub(lambda m: m[2] or m[1], part)
            chunks.append(Chunk(f"{note.path}::{len(chunks)}", heading, part, context + clean))
    return chunks
