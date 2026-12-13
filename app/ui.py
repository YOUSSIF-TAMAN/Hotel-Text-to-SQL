import sys
import io
import csv
from datetime import datetime
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import streamlit as st
from app.generator import generate_sql
from app.validator import validate_sql
from app.db import run_query
from app.answer import compose_answer

LOG_FILE = Path(__file__).resolve().parent.parent / "evaluation" / "run_log.csv"


def log_run(question, sql, answer, status):
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        new_file = not LOG_FILE.exists()
        with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if new_file:
                writer.writerow(["time", "status", "question", "sql", "answer"])
            writer.writerow(
                [datetime.now().isoformat(timespec="seconds"), status, question, sql, answer]
            )
    except Exception:
        st.warning("تعذّر حفظ السجل.")


def report_error(question, sql, error):
    log_run(question, sql, str(error), "error")
    st.error(f"حصل خطأ: {error}")


def to_csv_bytes(columns, table):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(columns))
    writer.writeheader()
    writer.writerows(table)
    return buffer.getvalue().encode("utf-8-sig")


def answer_question(question):
    sql = ""
    try:
        sql = generate_sql(question, history=st.session_state["history"])
        ok, message, clean_sql = validate_sql(sql)
    except Exception as error:
        report_error(question, sql, error)
        return

    if not ok:
        log_run(question, sql, message, "rejected")
        st.error(f"الـ SQL اترفض: {message}")
        st.code(sql, language="sql")
        return

    try:
        columns, rows = run_query(clean_sql)
    except Exception as error:
        log_run(question, clean_sql, str(error), "error")
        st.error(f"الاستعلام فشل: {error}")
        st.code(clean_sql, language="sql")
        return

    try:
        answer = compose_answer(
            question, clean_sql, columns, rows, st.session_state["history"]
        )
        table = [dict(zip(columns, row)) for row in rows]
    except Exception as error:
        report_error(question, clean_sql, error)
        return

    st.session_state["history"].append({"question": question, "sql": clean_sql})
    st.session_state["history"] = st.session_state["history"][-2:]
    st.session_state["turns"].append(
        {
            "question": question,
            "sql": clean_sql,
            "answer": answer,
            "columns": list(columns),
            "table": table,
        }
    )
    log_run(question, clean_sql, answer, "ok")


def show_turn(turn, index):
    st.markdown("---")
    st.markdown(f"**{turn['question']}**")
    st.success(turn["answer"])
    st.code(turn["sql"], language="sql")
    if turn["table"]:
        st.dataframe(turn["table"])
        st.caption(f"{len(turn['table'])} صف")
        st.download_button(
            "نزّل النتيجة CSV",
            data=to_csv_bytes(turn["columns"], turn["table"]),
            file_name="result.csv",
            mime="text/csv",
            key=f"csv-{index}",
        )
    else:
        st.info("الاستعلام رجع صفر صفوف.")


st.set_page_config(page_title="اسأل داتابيز الفندق", page_icon="🏨")
st.title("اسأل داتابيز الفندق")
st.caption("اكتب سؤالك بالعربي. البرنامج يحوّله SQL، يتأكد إنه آمن، ينفّذه، ويرجعلك الإجابة.")

if "history" not in st.session_state:
    st.session_state["history"] = []
if "turns" not in st.session_state:
    st.session_state["turns"] = []

question = st.text_input("سؤالك", placeholder="مثال: كام حجز في القاهرة؟")

ask_column, clear_column, _ = st.columns([1, 1, 5])
ask_clicked = ask_column.button("اسأل")
clear_clicked = clear_column.button("مسح")

if clear_clicked:
    st.session_state["history"] = []
    st.session_state["turns"] = []
    rerun = getattr(st, "rerun", None) or getattr(st, "experimental_rerun", None)
    if rerun is not None:
        rerun()

if ask_clicked:
    if not question.strip():
        st.warning("اكتب سؤال الأول.")
    elif question.count("?") + question.count("؟") > 1:
        st.warning("اسأل سؤال واحد في المرة.")
    else:
        with st.spinner("بيفكر..."):
            answer_question(question.strip())

for index, shown_turn in enumerate(st.session_state["turns"]):
    show_turn(shown_turn, index)