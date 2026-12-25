
import re

MIN_EVENTS, MAX_EVENTS = 3, 15
MIN_ACTIONS, MAX_ACTIONS = 2, 6

TIMESTAMP = re.compile(
    r"(?<!\d)(?:(\d{4}-\d{2}-\d{2})[ T])?([01]\d|2[0-3]):([0-5]\d)(?::([0-5]\d))?(?!\d)")
SECRET = re.compile(
    r"(?i)\b(password|passwd|token|api[_-]?key|secret)(\s*[=:]\s*)(\S+)")
NO_OWNER = {"", "-", "?", "tbd", "n/a", "none", "unknown", "невідомо", "не визначено"}


def redact(text: str) -> str:
    """Прибирає паролі й ключі з журналу до того, як його побачить модель."""
    return SECRET.sub(r"\1\2[REDACTED]", text)


def time_key(value: str) -> tuple | None:
    """'2026-12-20T14:02' -> ('2026-12-20', 14, 2, 0); None, якщо це не час."""
    match = TIMESTAMP.fullmatch(str(value).strip().strip("[]"))
    if not match:
        return None
    date, hour, minute, second = match.groups()
    return date or "", int(hour), int(minute), int(second or 0)


def log_times(log: str) -> set[tuple]:
    return {time_key(m.group(0)) for m in TIMESTAMP.finditer(log)}


def timeline_issues(timeline: dict, log: str) -> list[str]:
    """Кількість подій, наявність часу в журналі та впорядкованість."""
    events = (timeline or {}).get("events") or []
    issues = []
    if not MIN_EVENTS <= len(events) <= MAX_EVENTS:
        issues.append(f"Потрібно {MIN_EVENTS}-{MAX_EVENTS} подій, отримано {len(events)}.")
    known = log_times(log)
    keys = []
    for i, event in enumerate(events, 1):
        key = time_key(event.get("time", ""))
        if key is None or key not in known:
            issues.append(f"Подія {i}: часу '{event.get('time', '')}' немає в журналі.")
        else:
            keys.append(key)
    if keys != sorted(keys):
        issues.append("Події не впорядковані за часом.")
    return issues


def repair_timeline(timeline: dict, log: str) -> dict:
    """Остання спроба: код відкидає вигадані події та сортує решту."""
    known = log_times(log)
    events = [e for e in (timeline or {}).get("events") or []
              if time_key(e.get("time", "")) in known]
    events.sort(key=lambda e: time_key(e["time"]))
    return {"events": events[:MAX_EVENTS]}


def action_issues(postmortem: dict) -> list[str]:
    """Є дії, кожна має відповідального і термін."""
    actions = (postmortem or {}).get("actions") or []
    issues = []
    if not MIN_ACTIONS <= len(actions) <= MAX_ACTIONS:
        issues.append(f"Потрібно {MIN_ACTIONS}-{MAX_ACTIONS} дій, отримано {len(actions)}.")
    for i, item in enumerate(actions, 1):
        if not str(item.get("action", "")).strip():
            issues.append(f"Дія {i}: порожній опис.")
        if str(item.get("owner", "")).strip().lower() in NO_OWNER:
            issues.append(f"Дія {i}: не вказано відповідального.")
        if str(item.get("due", "")).strip().lower() in NO_OWNER:
            issues.append(f"Дія {i}: не вказано термін.")
    return issues
