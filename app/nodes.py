
from google.adk import Context, Event

from .checks import (TIMESTAMP, action_issues, redact, repair_timeline,
                     timeline_issues)

MAX_TIMELINE_ATTEMPTS = 2   
MAX_DRAFTS = 3              
MIN_LOG_CHARS, MAX_LOG_CHARS = 40, 6000
MIN_LOG_EVENTS = 3


def as_text(node_input) -> str:
    """Перше повідомлення графа надходить як types.Content, а не рядок."""
    if hasattr(node_input, "parts"):
        return "".join(p.text or "" for p in node_input.parts or [])
    return str(node_input or "")


def intake(ctx: Context, node_input) -> Event:
    """Перевіряє журнал і готує стан."""
    text = as_text(node_input).strip()
    ctx.state["timeline_attempts"] = 0
    ctx.state["drafts"] = 0
    ctx.state["timeline_feedback"] = ""
    ctx.state["feedback"] = ""
    ctx.state["timeline_raw_issues"] = []
    ctx.state["action_issues"] = []
    if len(text) < MIN_LOG_CHARS:
        return Event(route="reject", output="Надайте журнал інциденту з кількома подіями.")
    if len(text) > MAX_LOG_CHARS:
        return Event(route="reject",
                     output=f"Журнал довший за {MAX_LOG_CHARS} символів; скоротіть його.")
    stamped = [line for line in text.splitlines() if TIMESTAMP.search(line)]
    if len(stamped) < MIN_LOG_EVENTS:
        return Event(route="reject",
                     output=f"Потрібно щонайменше {MIN_LOG_EVENTS} рядки з часом (ГГ:ХХ).")
    log = redact(text)
    ctx.state["log"] = log
    return Event(route="ok", output=log)


def timeline_check(ctx: Context, node_input) -> Event:
    """Guardrail: хронологія впорядкована і містить лише час із журналу."""
    attempts = ctx.state.get("timeline_attempts", 0) + 1
    ctx.state["timeline_attempts"] = attempts
    log = ctx.state.get("log", "")
    issues = timeline_issues(node_input or {}, log)
    if not issues:
        return Event(route="ok", output=node_input)
    ctx.state["timeline_raw_issues"] = issues
    if attempts < MAX_TIMELINE_ATTEMPTS:
        ctx.state["timeline_feedback"] = "Виправ: " + " ".join(issues)
        return Event(route="fix", output=issues)
    repaired = repair_timeline(node_input or {}, log)
    if len(repaired["events"]) < 2:
        return Event(route="abort", output="Не вдалося побудувати достовірну хронологію.")
    ctx.state["timeline"] = repaired
    return Event(route="ok", output=repaired)


def action_check(ctx: Context, node_input) -> Event:
    """Guardrail: є дії з відповідальними; інакше чернетка повертається автору."""
    drafts = ctx.state.get("drafts", 0) + 1
    ctx.state["drafts"] = drafts
    issues = action_issues(node_input or {})
    ctx.state["action_issues"] = issues
    if issues and drafts < MAX_DRAFTS:
        ctx.state["feedback"] = "Виправ дії: " + " ".join(issues)
        return Event(route="fix", output=issues)
    return Event(route="ok", output=node_input)


def gate(ctx: Context, node_input) -> Event:
    """Рішення рецензента + ліміт ітерацій -> куди йти далі."""
    verdict = node_input or {}
    if verdict.get("decision") == "APPROVE" and not ctx.state.get("action_issues"):
        ctx.state["stop_reason"] = "approved"
        return Event(route="publish", output=verdict)
    if ctx.state.get("drafts", 0) >= MAX_DRAFTS:
        ctx.state["stop_reason"] = "max_drafts"
        return Event(route="publish", output=verdict)
    ctx.state["feedback"] = "; ".join(verdict.get("comments", []))
    return Event(route="revise", output=verdict)


def render_report(state: dict) -> str:
    """Збирає підсумковий Markdown зі стану сесії."""
    timeline = state.get("timeline") or {}
    cause = state.get("root_cause") or {}
    impact = state.get("impact") or {}
    pm = state.get("postmortem") or {}
    verdict = state.get("verdict") or {}
    lines = [
        f"# {pm.get('title', 'Постмортем')}",
        "",
        pm.get("summary", ""),
        "",
        "## Вплив",
        f"Серйозність: {impact.get('severity', '?')}. {impact.get('user_impact', '')}",
        f"Сервіси: {', '.join(impact.get('affected_services', []))}",
        *[f"- Прогалина виявлення: {g}" for g in impact.get("detection_gaps", [])],
        "",
        "## Хронологія",
        *[f"- **{e.get('time')}** [{e.get('source')}] {e.get('description')}"
          for e in timeline.get("events", [])],
        "",
        f"## Першопричина (упевненість: {cause.get('confidence', '?')})",
        cause.get("root_cause", ""),
        *[f"- Фактор: {f}" for f in cause.get("contributing_factors", [])],
        *[f"- Доказ: {e}" for e in cause.get("evidence", [])],
        "",
        "## Дії",
        "| Пріоритет | Дія | Відповідальний | Термін |",
        "|---|---|---|---|",
        *[f"| {a.get('priority')} | {a.get('action')} | {a.get('owner')} | {a.get('due')} |"
          for a in pm.get("actions", [])],
        "",
        "## Уроки",
        *[f"- {x}" for x in pm.get("lessons", [])],
    ]
    if verdict:
        lines += ["", "## Рішення",
                  f"{verdict.get('decision', '?')} після {state.get('drafts', 0)} чернеток "
                  f"(причина зупинки: {state.get('stop_reason', '?')})."]
        if verdict.get("decision") != "APPROVE":
            lines += [f"- Невиконане зауваження: {c}" for c in verdict.get("comments", [])]
        lines += [f"- Порушення формату: {i}" for i in state.get("action_issues", [])]
        lines += [f"- Виправлено кодом або повторно: {i}"
                  for i in state.get("timeline_raw_issues", [])]
    return "\n".join(lines)


def publish(ctx: Context, node_input) -> Event:
    report = render_report(ctx.state.to_dict())
    ctx.state["report"] = report
    return Event(message=report, output=report)


def reject(ctx: Context, node_input) -> Event:
    return Event(message=f"Запит відхилено: {node_input}", output=None)
