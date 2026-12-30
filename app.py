import json
import os
import re
from typing import Any

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from streamlit.errors import StreamlitSecretNotFoundError

load_dotenv()

st.set_page_config(page_title="AI Tutor", page_icon="🎓", layout="wide")

# ---------- Session state ----------
DEFAULTS = {
    "profile": {"name": "", "level": "Beginner", "topic": "Python Basics", "difficulty": "Beginner"},
    "history": [],
    "strengths": [],
    "weaknesses": [],
    "quiz": None,
    "quiz_submitted": False,
    "last_practice": None,
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value.copy() if isinstance(value, (dict, list)) else value


# ---------- Gemini setup ----------
def load_api_key() -> str:
    """Read the Gemini API key from environment variables or Streamlit secrets."""
    env_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if env_key and env_key != "AQ.Ab8RN6LaMNm2wkdbQuC9zt0EYbocka4YB3ROemhhwdT2Xjn3Fg":
        return env_key
    try:
        secret_key = str(st.secrets["GEMINI_API_KEY"]).strip()
        if secret_key and secret_key != "AQ.Ab8RN6LaMNm2wkdbQuC9zt0EYbocka4YB3ROemhhwdT2Xjn3Fg":
            return secret_key
    except (StreamlitSecretNotFoundError, KeyError, FileNotFoundError):
        pass
    return ""


api_key = load_api_key()
client = genai.Client(api_key=api_key) if api_key else None
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def ask_ai(system_prompt: str, user_prompt: str, temperature: float = 0.4) -> str:
    """Send a prompt to Gemini and return its text response."""
    if client is None:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Add it to your .env file or Streamlit secrets, then restart the app."
        )
    response = client.models.generate_content(
        model=MODEL,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=temperature,
        ),
    )
    answer = response.text
    if not answer:
        raise RuntimeError("Gemini returned an empty response. Please try again.")
    return answer


def profile_context() -> str:
    p = st.session_state.profile
    return (
        f"Learner name: {p['name'] or 'Learner'}; "
        f"level: {p['level']}; topic: {p['topic']}; "
        f"preferred difficulty: {p['difficulty']}."
    )


def tutor_system_prompt() -> str:
    return f"""
You are a patient, encouraging, expert personal tutor.
{profile_context()}
Teach only within the learner's selected topic unless they ask a brief related question.
Use clear language appropriate to the learner's level. Break complex ideas into steps.
Ask questions to check understanding. Give hints before revealing full answers.
Never shame the learner. If a question is unrelated, politely guide them back to the topic.
When evaluating an answer, explain what is correct, what needs improvement, and why.
"""


def record_attempt(topic: str, correct: bool, note: str = ""):
    st.session_state.history.append({
        "topic": topic,
        "correct": bool(correct),
        "note": note,
    })
    if correct:
        if topic not in st.session_state.strengths:
            st.session_state.strengths.append(topic)
        if topic in st.session_state.weaknesses:
            st.session_state.weaknesses.remove(topic)
    else:
        if topic not in st.session_state.weaknesses:
            st.session_state.weaknesses.append(topic)


def safe_json(text: str) -> Any:
    """Parse JSON even if the model wraps it in a Markdown code fence."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
    return json.loads(cleaned)


# ---------- Sidebar: learner profile ----------
st.sidebar.title("🎓 AI Tutor")
st.sidebar.caption("Your personal learning companion")

with st.sidebar.form("profile_form"):
    st.subheader("Your learning profile")
    name = st.text_input("Your name", value=st.session_state.profile["name"])
    level = st.selectbox(
        "Current level", ["Beginner", "Intermediate", "Advanced"],
        index=["Beginner", "Intermediate", "Advanced"].index(st.session_state.profile["level"])
    )
    topic = st.selectbox(
        "Learning topic",
        ["Python Basics", "Variables and Data Types", "Conditionals", "Loops",
         "Functions", "Lists and Dictionaries", "Introduction to Data Analysis"],
        index=["Python Basics", "Variables and Data Types", "Conditionals", "Loops",
               "Functions", "Lists and Dictionaries", "Introduction to Data Analysis"].index(
                   st.session_state.profile["topic"]
               )
    )
    difficulty = st.selectbox(
        "Preferred difficulty", ["Beginner", "Intermediate", "Advanced"],
        index=["Beginner", "Intermediate", "Advanced"].index(st.session_state.profile["difficulty"])
    )
    save_profile = st.form_submit_button("Save learning profile", use_container_width=True)

if save_profile:
    st.session_state.profile = {
        "name": name.strip(), "level": level, "topic": topic, "difficulty": difficulty
    }
    st.success("Learning profile saved.")

st.sidebar.divider()
st.sidebar.caption("Tip: Start with Learn, then practise, and finish with a Quiz.")

# ---------- Main header ----------
p = st.session_state.profile
st.title("✨ AI Tutor")
st.write(
    f"Welcome **{p['name'] or 'Learner'}**! Learn at your own pace. "
    f"Your current topic is **{p['topic']}**."
)

if client is None:
    st.warning(
        "Gemini is not connected yet. Add your Gemini API key to the `.env` file "
        "as `GEMINI_API_KEY=your_key_here`, then restart the app."
    )

learn_tab, practice_tab, quiz_tab, progress_tab = st.tabs(
    ["📘 Learn", "✍️ Practice", "🧠 Quiz", "📊 My Progress"]
)

# ---------- LEARN MODE ----------
with learn_tab:
    st.subheader("Learn a concept")
    concept = st.text_input(
        "What would you like to learn?",
        placeholder="For example: What are Python variables?",
        key="learn_concept"
    )
    if st.button("Explain this concept", type="primary", key="learn_button"):
        if not concept.strip():
            st.info("Enter a concept first.")
        else:
            with st.spinner("Your tutor is preparing an explanation..."):
                try:
                    answer = ask_ai(
                        tutor_system_prompt(),
                        f"Teach me: {concept}. Include: (1) a simple definition, "
                        "(2) a step-by-step explanation, (3) one practical example, "
                        "(4) one question to check my understanding."
                    )
                    st.session_state["learn_answer"] = answer
                except Exception as e:
                    st.error(f"Could not get a Gemini response: {e}")
    if st.session_state.get("learn_answer"):
        st.markdown(st.session_state["learn_answer"])

# ---------- PRACTICE MODE ----------
with practice_tab:
    st.subheader("Practise with guided questions")
    practice_topic = st.text_input(
        "Practice topic", value=p["topic"], key="practice_topic"
    )
    if st.button("Generate a practice question", key="generate_practice", type="primary"):
        with st.spinner("Generating a question..."):
            try:
                question = ask_ai(
                    tutor_system_prompt(),
                    f"Create ONE {p['difficulty'].lower()} practice question about "
                    f"{practice_topic}. Do not reveal the answer. Give a short hint only."
                )
                st.session_state.last_practice = {
                    "topic": practice_topic, "question": question
                }
                st.session_state["practice_feedback"] = ""
            except Exception as e:
                st.error(f"Could not generate a question: {e}")

    if st.session_state.last_practice:
        st.markdown("#### Your question")
        st.write(st.session_state.last_practice["question"])
        with st.form("practice_answer_form"):
            student_answer = st.text_area("Write your answer")
            submitted = st.form_submit_button("Check my answer")
        if submitted:
            if not student_answer.strip():
                st.info("Write an answer before submitting.")
            else:
                with st.spinner("Evaluating your answer..."):
                    try:
                        feedback = ask_ai(
                            tutor_system_prompt(),
                            f"Question: {st.session_state.last_practice['question']}\n"
                            f"Student answer: {student_answer}\n"
                            "Evaluate the answer. Start with Correct, Partly correct, or "
                            "Needs improvement. Explain the reasoning, give a hint or "
                            "correction, and end with one encouraging next step."
                        )
                        st.session_state["practice_feedback"] = feedback
                        is_correct = feedback.strip().lower().startswith("correct") and not feedback.strip().lower().startswith("partly correct")
                        record_attempt(st.session_state.last_practice["topic"], is_correct, feedback[:180])
                    except Exception as e:
                        st.error(f"Could not evaluate your answer: {e}")

        if st.session_state.get("practice_feedback"):
            st.markdown("#### Tutor feedback")
            st.markdown(st.session_state["practice_feedback"])

# ---------- QUIZ MODE ----------
with quiz_tab:
    st.subheader("Test your understanding")
    quiz_topic = st.text_input("Quiz topic", value=p["topic"], key="quiz_topic")
    quiz_count = st.selectbox("Number of questions", [3, 5, 10], index=1)
    if st.button("Create my quiz", type="primary", key="create_quiz"):
        prompt = f"""
Create exactly {quiz_count} multiple-choice questions about {quiz_topic}.
Difficulty: {p['difficulty']}. Return ONLY valid JSON in this format:
{{
  "questions": [
    {{
      "question": "Question text",
      "options": ["A. option", "B. option", "C. option", "D. option"],
      "answer": "A. option",
      "explanation": "Short explanation"
    }}
  ]
}}
The answer field must exactly match one option. Avoid ambiguous questions.
"""
        with st.spinner("Building your quiz..."):
            try:
                raw = ask_ai(tutor_system_prompt(), prompt, temperature=0.2)
                parsed = safe_json(raw)
                if not isinstance(parsed.get("questions"), list) or not parsed["questions"]:
                    raise ValueError("The quiz response did not contain questions.")
                st.session_state.quiz = parsed["questions"]
                st.session_state.quiz_submitted = False
            except Exception as e:
                st.error(f"Could not create quiz: {e}")

    if st.session_state.quiz and not st.session_state.quiz_submitted:
        with st.form("quiz_form"):
            answers = []
            for i, q in enumerate(st.session_state.quiz):
                st.markdown(f"**Q{i+1}. {q['question']}**")
                options = q["options"]
                choice = st.radio(
                    f"Choose an answer for question {i+1}",
                    options, key=f"quiz_answer_{i}", index=None
                )
                answers.append(choice)
            submit_quiz = st.form_submit_button("Submit quiz", type="primary")

        if submit_quiz:
            score = 0
            for q, chosen in zip(st.session_state.quiz, answers):
                if chosen == q["answer"]:
                    score += 1
                record_attempt(quiz_topic, chosen == q["answer"], q.get("explanation", ""))
            st.session_state.quiz_result = {
                "score": score, "total": len(st.session_state.quiz),
                "answers": answers, "topic": quiz_topic
            }
            st.session_state.quiz_submitted = True

    if st.session_state.quiz_submitted:
        result = st.session_state.quiz_result
        st.metric("Your score", f"{result['score']} / {result['total']}")
        st.progress(result["score"] / result["total"])
        for i, (q, chosen) in enumerate(zip(st.session_state.quiz, result["answers"])):
            correct = chosen == q["answer"]
            st.markdown(f"**Q{i+1}: {'✅ Correct' if correct else '❌ Needs review'}**")
            st.write(f"Your answer: {chosen or 'Not answered'}")
            if not correct:
                st.write(f"Correct answer: {q['answer']}")
            st.caption(q.get("explanation", ""))

# ---------- PROGRESS MODE ----------
with progress_tab:
    st.subheader("Your learning progress")
    attempts = st.session_state.history
    total = len(attempts)
    correct_count = sum(1 for a in attempts if a["correct"])
    accuracy = (correct_count / total * 100) if total else 0

    c1, c2, c3 = st.columns(3)
    c1.metric("Questions attempted", total)
    c2.metric("Correct answers", correct_count)
    c3.metric("Accuracy", f"{accuracy:.0f}%")

    st.markdown("#### Strong areas")
    if st.session_state.strengths:
        for item in st.session_state.strengths:
            st.write(f"✅ {item}")
    else:
        st.caption("Complete some practice questions or quizzes to identify strengths.")

    st.markdown("#### Areas to improve")
    if st.session_state.weaknesses:
        for item in st.session_state.weaknesses:
            st.write(f"📌 {item}")
    else:
        st.caption("No areas flagged yet.")

    if st.button("Generate my next learning recommendation"):
        if not attempts:
            st.info("Complete at least one practice question or quiz first.")
        else:
            with st.spinner("Preparing your personalized recommendation..."):
                try:
                    summary = {
                        "attempts": total,
                        "correct": correct_count,
                        "strengths": st.session_state.strengths,
                        "weaknesses": st.session_state.weaknesses,
                    }
                    recommendation = ask_ai(
                        tutor_system_prompt(),
                        f"Based on this learner progress, recommend the next lesson, "
                        f"one reason, and one short activity: {json.dumps(summary)}"
                    )
                    st.markdown(recommendation)
                except Exception as e:
                    st.error(f"Could not create recommendation: {e}")

    if st.button("Reset session progress"):
        st.session_state.history = []
        st.session_state.strengths = []
        st.session_state.weaknesses = []
        st.session_state.quiz = None
        st.session_state.quiz_submitted = False
        st.success("Session progress reset.")
