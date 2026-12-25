import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import frontmatter

LINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
TAG_RE = re.compile(r"(?<![\w\[#/])#([^\W\d][\w/-]*)")
CODE_RE = re.compile(r"```.*?```|`[^`]*`", re.S)


@dataclass
class Note:
    path: str 
    title: str
    body: str
    tags: list[str]
    aliases: list[str]
    links: list[str]
    source: str
    updated: str
    digest: str


def _as_list(value) -> list[str]:
    if not value:
        return []
    return [str(v) for v in value] if isinstance(value, list) else [str(value)]


def parse_note(vault: Path, file: Path) -> Note:
    raw = file.read_text(encoding="utf-8-sig")
    post = frontmatter.loads(raw)
    plain = CODE_RE.sub("", post.content)
    tags = _as_list(post.get("tags")) + TAG_RE.findall(LINK_RE.sub("", plain))
    return Note(
        path=file.relative_to(vault).as_posix(),
        title=file.stem,
        body=post.content,
        tags=sorted(set(tags)),
        aliases=_as_list(post.get("aliases")),
        links=sorted({link.strip() for link in LINK_RE.findall(plain)}),
        source=str(post.get("source", "")),
        updated=str(post.get("updated", "")),
        digest=hashlib.sha256(raw.encode()).hexdigest(),
    )


def note_files(vault: Path) -> list[Path]:
    return sorted(
        f for f in vault.rglob("*.md")
        if not any(p.startswith(("_", ".")) for p in f.relative_to(vault).parts)
    )


def resolve_note_path(vault: Path, name: str) -> Path:
    vault = vault.resolve()
    name = name.strip().removeprefix("[[").removesuffix("]]").split("#")[0].split("|")[0]
    candidate = name if name.endswith(".md") else name + ".md"
    path = (vault / candidate).resolve()
    if not path.is_relative_to(vault):
        raise ValueError(f"path outside the vault: {name!r}")
    if path in note_files(vault):
        return path
    wanted = Path(name).name.removesuffix(".md").lower()
    for file in note_files(vault):
        names = [file.stem, *parse_note(vault, file).aliases]
        if wanted in (n.lower() for n in names) and file.resolve().is_relative_to(vault):
            return file
    raise ValueError(f"note not found: {name!r}")
