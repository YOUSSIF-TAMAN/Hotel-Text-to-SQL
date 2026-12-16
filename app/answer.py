import os
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

prompt = ChatPromptTemplate.from_template(
    "You answer questions about a hotel database.\n"
    "Answer in the same language as the question: Egyptian Arabic for Arabic "
    "questions, English for English ones.\n"
    "You are given the question, the SQL that was run, and the rows it returned.\n"
    "Use only these rows. Do not invent numbers or names.\n"
    "If a value is NULL, say that nothing is recorded for it. Never write None.\n"
    "If the rows are empty, say that there is no matching data.\n"
    "Answer in one or two short sentences.\n\n"
    "Question: {question}\n"
    "SQL: {sql}\n"
    "Rows: {rows}"
)

llm = ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL"), temperature=0)

chain = prompt | llm | StrOutputParser()


def rows_to_text(columns, rows, max_rows=20):
    lines = [" | ".join(columns)]
    for row in rows[:max_rows]:
        lines.append(" | ".join("NULL" if value is None else str(value) for value in row))
    return "\n".join(lines)


def is_arabic(text):
    return any(chr(0x0600) <= ch <= chr(0x06FF) for ch in text)


def compose_answer(question, sql, columns, rows):
    arabic = is_arabic(question)
    if question.count("?") + question.count("؟") > 1:
        return "اسأل سؤال واحد في المرة." if arabic else "Ask one question at a time."
    if not rows:
        comparison_phrases = [
            "أكتر من", "أكثر من", "اكتر من", "أكبر من", "أعلى من", "أقل من",
            "زيادة عن", "more than", "greater than", "higher than",
            "less than", "fewer than",
        ]
        lowered = question.lower()
        if any(phrase in lowered for phrase in comparison_phrases):
            if arabic:
                return "مفيش حاجة في الداتابيز تعدّي المقارنة اللي في السؤال."
            return "Nothing in the database meets the comparison in the question."
        return "مفيش بيانات مطابقة للسؤال ده." if arabic else "There is no matching data."
    if len(rows) == 1 and len(columns) == 1:
        if rows[0][0] is None:
            if arabic:
                return "مفيش مبالغ أو قيم مسجّلة للسؤال ده."
            return "No amounts or values are recorded for this question."
        label = "الإجابة" if arabic else "Answer"
        return f"{label}: {rows[0][0]}"
    return chain.invoke({
        "question": question,
        "sql": sql,
        "rows": rows_to_text(columns, rows),
    })


if __name__ == "__main__":
    print(compose_answer("كام فندق عندنا؟", "SELECT COUNT(*) FROM Hotel", ["c"], [(3,)]))
