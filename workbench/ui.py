import streamlit as st

MAX_RUNS = 5


def render(service):
    st.title("Робоче місце SRE: постмортем інциденту")
    kb, team, history = st.tabs(["База знань", "Команда агентів", "Історія і метрики"])
    with kb:
        with st.form("ask"):
            question = st.text_input("Питання", key="question")
            asked = st.form_submit_button("Запитати")
        if asked and question.strip():
            try:
                st.session_state.answer = service.ask(question)
            except Exception as exc:
                st.error(f"Помилка: {type(exc).__name__}")
        if answer := st.session_state.get("answer"):
            st.markdown(answer["text"])
            for s in answer["sources"]:
                st.markdown(f"- [{s['title']}]({service.note_url(s['path'])})")
    with team:
        upload = st.file_uploader("Файл журналу", type=["log", "txt"])
        typed = st.text_area("або вставте журнал", key="log", height=200)
        log = upload.getvalue().decode("utf-8", "replace") if upload else typed
        used = st.session_state.get("runs", 0)
        st.caption(f"Запусків за сесію: {used}/{MAX_RUNS}")
        if st.button("Запустити команду", key="run", disabled=used >= MAX_RUNS) and log.strip():
            st.session_state.runs = used + 1
            st.session_state.pop("result", None)
            with st.status("Агенти працюють…", expanded=True) as status:
                try:
                    st.session_state.result = service.run_team(log, status.write)
                    status.update(label="Готово", state="complete")
                except Exception as exc:
                    status.update(label=f"Помилка: {type(exc).__name__}", state="error")
        if result := st.session_state.get("result"):
            if not result["markdown"]:
                st.warning("Журнал відхилено перевіркою (40–6000 символів, кілька подій з часом).")
            else:
                st.subheader("Часова шкала")
                st.dataframe(result["timeline"], hide_index=True)
                text = st.text_area("Постмортем (можна редагувати)", result["markdown"],
                                    height=400, key=f"md{result['id']}")
                st.download_button("Завантажити .md", text, service.filename(text))
                ok = st.checkbox("Я перевірив(ла) результат", key=f"ok{result['id']}")
                if st.button("Зберегти в базу знань", key="save", disabled=not ok):
                    st.success(f"Збережено: {service.approve(text, ok).name}")
            st.caption("👍: хронологія збігається з журналом, причина підтверджена доказами, "
                       "дії мають відповідального й пріоритет. 👎: є вигадані факти чи дати, "
                       "хибна причина або бракує важливих дій.")
            rating = st.radio("Оцінка", ["👍", "👎"], index=None, horizontal=True,
                              key=f"rate{result['id']}")
            if rating:
                service.rate(result["id"], int(rating == "👍"))
    with history:
        st.dataframe(service.history(), hide_index=True)
        st.download_button("Експорт CSV", service.history_csv(), "runs.csv")
