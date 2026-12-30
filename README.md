# AI Tutor – Gemini Edition

A Streamlit learning assistant powered by Google's Gemini API. It explains concepts, generates practice questions, evaluates learner answers, creates quizzes, tracks session performance, and recommends next lessons.

## Requirements

- Python 3.10 or newer
- A Google Gemini API key from Google AI Studio
- Streamlit

## Setup on Windows (Cursor)

1. Extract this folder and open it in Cursor.
2. Open **Terminal → New Terminal**.
3. Create and activate a virtual environment (optional but recommended):

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

4. Install packages:

```powershell
python -m pip install -r requirements.txt
```

5. Create your private `.env` file by copying `.env.example` and renaming the copy to `.env`.
6. Open `.env` and add your key:

```text
GEMINI_API_KEY=your_actual_gemini_key
GEMINI_MODEL=gemini-2.5-flash
```

Do not put a real key in `.env.example`, `app.py`, GitHub, screenshots, or messages. `.env` is excluded by `.gitignore`.

7. Run the app:

```powershell
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Push `app.py`, `requirements.txt`, and the other project files to your GitHub repository.
2. In Streamlit Community Cloud, select the repository and branch.
3. Set **Main file path** to `app.py` (not `streamlit_app.py`).
4. Open the app's **Settings → Secrets** and add:

```toml
GEMINI_API_KEY = "your_actual_gemini_key"
GEMINI_MODEL = "gemini-2.5-flash"
```

5. Save and reboot/redeploy the app.

## Features

- Learner profile: name, level, topic, and preferred difficulty
- Learn mode: explanations, examples, and comprehension questions
- Practice mode: generated questions and feedback on learner answers
- Quiz mode: generated multiple-choice quizzes and scoring
- Progress mode: attempts, accuracy, strengths, weaknesses, and next-lesson recommendations

## Notes and limitations

- Learner progress is stored in Streamlit session state and is not a permanent database.
- AI-generated educational content can occasionally be inaccurate; verify important information.
- Gemini API quotas, rate limits, and pricing depend on the Google AI Studio / Cloud project and model selected.
