import re
from datetime import date
from pathlib import Path


def to_markdown(report: str, sources: list[dict]) -> str:
    links = "".join(f"- [[{t}]]\n" for t in sorted({s["title"] for s in sources}))
    head = f"---\ntags: [postmortem]\nsource: workbench\nupdated: {date.today()}\n---\n\n"
    return head + report.strip() + "\n" + (f"\n## Використані нотатки\n{links}" if links else "")


def filename(markdown: str) -> str:
    title = re.search(r"^# (.+)$", markdown, re.M)
    event = re.search(r"\*\*(\d{4}-\d{2}-\d{2})", markdown)
    slug = re.sub(r"[^\w-]+", "-", title[1] if title else "postmortem").strip("-")[:60]
    return f"{event[1] if event else date.today()}-{slug or 'postmortem'}.md"


def save_to_inbox(vault: Path, markdown: str, confirmed: bool) -> Path:
    if not confirmed:
        raise PermissionError("Потрібне підтвердження людини")
    inbox = Path(vault) / "Inbox"
    inbox.mkdir(exist_ok=True)
    stem, n = filename(markdown)[:-3], 1
    while True:
        path = inbox / f"{stem}{'' if n == 1 else f'-{n}'}.md"
        try:
            with path.open("x", encoding="utf-8") as f: 
                f.write(markdown)
            return path
        except FileExistsError:
            n += 1
