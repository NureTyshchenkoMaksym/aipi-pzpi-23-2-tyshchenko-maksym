"""Three-tab Streamlit UI; no direct SQL, model or vault access."""
import os
import uuid
import pandas as pd
import streamlit as st
from workbench.service import build_service, SAMPLES, ConfigurationError

st.set_page_config(page_title="Retro Garage | QA Workbench",page_icon="🧪",layout="wide")

@st.cache_resource
def service_for(mode, runtime):
    return build_service(mode,runtime)

if "session" not in st.session_state:
    st.session_state.session = uuid.uuid4().hex
    st.session_state.messages = []
    st.session_state.latest = None
    st.session_state.mode_current = None

st.title("Retro Garage · QA Workbench")
st.caption("Етап ЖЦ ПЗ: тестування · Робоче місце тестувальника")
default = os.getenv("WORKBENCH_MODE","cloud")
mode = st.radio("Режим",["cloud","demo"],index=1 if default=="demo" else 0,
                format_func=lambda x: "Gemini" if x=="cloud" else "Демонстраційний (без API)",horizontal=True)
if st.session_state.mode_current != mode:
    st.session_state.messages = []
    st.session_state.latest = None
    st.session_state.mode_current = mode
try:
    svc = service_for(mode,os.getenv("WORKBENCH_RUNTIME"))
except ConfigurationError as e:
    st.warning(str(e))
    st.stop()
except Exception as e:
    st.error(f"Ініціалізація недоступна ({type(e).__name__}). Перевірте параметри та індекс.")
    st.stop()

session = st.session_state.session
if mode == "demo":
    st.info("Демо: фіксовані відповіді агентів, локальні ембедінги, окрема копія vault. Не результати Gemini.")
st.caption(f"Залишок запусків сесії: {svc.remaining(session)} з {svc.limit} · Не вводьте секрети та персональні дані.")
tab1,tab2,tab3 = st.tabs(["База знань","Команда агентів","Історія і метрики"])

def sources_ui(sources):
    if sources:
        with st.expander(f"Джерела Obsidian ({len(sources)})",expanded=True):
            for i,s in enumerate(sources,1):
                st.markdown(f"**[{s.get('citation',i)}] {s['path']}** — {s['heading']}")
                st.markdown(f"[Відкрити в Obsidian]({s['uri']})")
                st.code(s["uri"],language=None)
                st.caption("Скопіюйте URI в адресний рядок або відкрийте нотатку в Obsidian.")
                st.text(s["text"])
    else:
        st.caption("Релевантних джерел немає.")

with tab1:
    st.subheader("Запитай базу знань")
    for m in st.session_state.messages:
        with st.chat_message("user"):
            st.write(m["query"])
        with st.chat_message("assistant"):
            st.markdown(m["answer"])
            sources_ui(m["sources"])
    query = st.chat_input("Наприклад: Параметри та пагінація каталогу",disabled=svc.remaining(session)==0)
    if query:
        try:
            with st.spinner("Пошук джерел…"):
                r = svc.ask(session,query)
            st.session_state.messages.append(dict(r,query=query))
            st.rerun()
        except ValueError as e:
            st.warning(str(e))

with tab2:
    st.subheader("Генерація набору тест-кейсів")
    selection = st.selectbox("Навчальна вимога",["Власна"]+[s["id"] for s in SAMPLES],
                             index=1 if mode=="demo" else 0, key=f"sample_{mode}")
    chosen = next((s["request"] for s in SAMPLES if s["id"]==selection),"")
    with st.form("team_form"):
        requirement = st.text_area("Вимога до інтернет-магазину",value=chosen,key=f"req_{mode}_{selection}",height=120,max_chars=2000)
        run = st.form_submit_button("Запустити команду",disabled=svc.remaining(session)==0,type="primary")
    if run:
        st.session_state.latest = None
        try:
            with st.status("Команда працює…",expanded=True) as status:
                def on_event(e):
                    st.write(f"{e['t']:.3f} с · {e['node']} · {e['route'] or 'виконано'}")
                result = svc.generate(session,requirement,on_event)
                status.update(label=f"Результат: {result['status']}",state="complete" if result["status"]=="approved" else "error")
            st.session_state.latest = result
        except ValueError as e:
            st.warning(str(e))
    result = st.session_state.latest
    if result:
        st.write(f"Статус: **{result['status']}**")
        with st.expander("Хід роботи агентів"):
            st.dataframe(pd.DataFrame([{k:e[k] for k in ("t","author","node","route")} for e in result["trace"]]),hide_index=True)
        sources_ui(result["sources"])
        if result["status"] == "approved":
            priority = st.selectbox("Фільтр пріоритету",["All","High","Medium","Low"],format_func=lambda x:"Усі" if x=="All" else x)
            rows = svc.preview(result["id"],session,priority)
            st.dataframe(pd.DataFrame(rows),hide_index=True)
            st.download_button("Експорт CSV для TestRail",svc.export(result["id"],session,priority),
                               file_name="retro-garage-testrail.csv",mime="text/csv",disabled=not rows)
            st.caption("Пріоритет: High — негативні/доступ; Medium — межі; Low — позитивні. У TestRail зіставте стовпці.")
            st.markdown("#### Погодження людиною")
            st.caption("До Inbox буде записано повний набір кейсів, не лише відфільтровані.")
            approved = st.checkbox("Перевірив вимоги, кроки й очікувані результати; погоджую запис",key=f"approved_{result['id']}")
            if st.button("Зберегти в Inbox",disabled=not approved,key=f"save_{result['id']}"):
                try:
                    path,indexed=svc.save(result["id"],session,approved)
                    st.success(f"Збережено: {path}" + ("" if indexed else "; потрібна повторна індексація"))
                except FileExistsError:
                    st.warning("Цей результат уже збережено; файл не перезаписано.")
                except ValueError as e:
                    st.warning(str(e))
            with st.expander("Повний звіт агентів"):
                st.markdown(result["state"]["report"])
        else:
            st.warning("Результат не погоджено. Експорт і запис заблоковано.")

with tab3:
    st.subheader("Журнал запусків")
    rows = svc.history()
    if rows:
        df = pd.DataFrame(rows)
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Запуски",len(rows))
        c2.metric("Середній час, с",f"{df.seconds.mean():.3f}")
        calls = df.llm_calls.dropna()
        c3.metric("Середні LLM-виклики",f"{calls.mean():.2f}" if len(calls) else "—")
        vals = df.helpful.dropna()
        c4.metric("Корисні оцінки",f"{vals.mean()*100:.0f}% (n={len(vals)})" if len(vals) else "Немає оцінок")
        st.dataframe(df.drop(columns=["session"]),hide_index=True)
        st.download_button("Експорт журналу CSV",svc.journal_csv(),"workbench-runs.csv","text/csv")
        own = [r for r in rows if r["session"]==session]
        if own:
            selected = st.selectbox("Оцінити запуск", [r["id"] for r in own],format_func=lambda id: next(r["kind"]+" · "+id[:8] for r in own if r["id"]==id))
            a,b = st.columns(2)
            if a.button("Корисно",key="positive_rating"):
                svc.rate(selected,True); st.rerun()
            if b.button("Не корисно",key="negative_rating"):
                svc.rate(selected,False); st.rerun()
    else:
        st.info("Журнал поки порожній.")
