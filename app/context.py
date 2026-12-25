from google.adk import Context, Event


def make_context_node(retriever):
    """Вузол графа: фрагменти бази знань (ЛР 2) потрапляють у стан для агентів."""
    def kb_context(ctx: Context, node_input) -> Event:
        hits = retriever(ctx.state.get("log", "")[:1500]) if retriever else []
        ctx.state["kb_sources"] = [{"path": h["path"], "title": h["title"]} for h in hits]
        ctx.state["kb_context"] = "\n".join(f"[[{h['title']}]] {h['text']}" for h in hits)
        return Event(output=node_input)
    return kb_context
