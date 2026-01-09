# ai_interviewer.py
import streamlit as st
import requests
import time
import json
import re
import os
from typing import List, Dict

# ---------- Helper: Gemini API caller (using the snippet you provided) ----------
def call_gemini(prompt_text: str, api_key: str, temperature: float = 0.2, max_output_tokens: int = 512) -> str:
    """
    Sends a simple text prompt to Gemini (gemini-2.0-flash via the REST endpoint)
    and returns the model's text result (or raises an exception).
    """
    if not api_key:
        raise ValueError("No API key provided")

    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
    headers = {
        "Content-Type": "application/json"
    }
    params = {"key": api_key}

    data = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt_text}
                ]
            }
        ],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_output_tokens
        }
    }

    try:
        resp = requests.post(url, headers=headers, params=params, json=data, timeout=30)
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Network error calling Gemini: {e}")

    if resp.status_code >= 400:
        try:
            err = resp.json().get("error", {})
            msg = err.get("message") or err.get("status") or resp.text
        except Exception:
            msg = resp.text
        raise RuntimeError(f"Gemini API error ({resp.status_code}): {msg}")

    j = resp.json()
    try:
        # If candidates are empty due to safety, surface promptFeedback if present
        if not j.get("candidates"):
            pf = j.get("promptFeedback")
            raise RuntimeError(f"No candidates returned. Prompt feedback: {pf}")
        text = j["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        raise RuntimeError(f"Failed to parse Gemini response: {e}\nFull response: {j}")
    return text.strip()

# ---------- Streamlit UI ----------
st.set_page_config(page_title="AI Interviewer", layout="centered")
st.title("🤖 AI Interviewer (Streamlit + Gemini)")

# ---------- Configure API Key (hardcoded or environment) ----------
# Put your Gemini API key directly in the string below OR set GEMINI_API_KEY as an environment variable.
# Example: API_KEY = "AIza...your-key..."
API_KEY = "AIzaSyAWzSqq_Blv3EhivFxhbEBLEu2vYsnxv8s"

with st.sidebar:
    st.header("Interview settings")
    subject = st.text_input("Subject / Role (e.g. 'Frontend Engineer - React')", value="General Software Engineering")
    total_minutes = st.slider("Total interview time (minutes)", min_value=1, max_value=30, value=10, help="Max allowed time for the interview")
    # Default to Technical only to avoid personal-experience prompts for technical subjects like DBMS
    followup_style = st.selectbox("Question style", ["Behavioral & Technical", "Technical only", "Behavioral only", "Case study"], index=1)
    max_questions = st.number_input("Max number of questions (app will stop earlier if time runs out)", min_value=1, max_value=50, value=8)
    st.markdown("---")
    st.markdown("Instructions:\n- Click **Start Interview** to begin.\n- Submit each answer, then click **Next / Continue**.\n- When finished click **End Interview** to get review & score from the AI.")

# ---- Session state initialization ----
if "started" not in st.session_state:
    st.session_state.started = False
if "start_time" not in st.session_state:
    st.session_state.start_time = None
if "qa" not in st.session_state:
    st.session_state.qa = []  # list of dicts: {"q":..., "a":..., "q_time":..., "a_time":...}
if "current_q" not in st.session_state:
    st.session_state.current_q = None
if "question_index" not in st.session_state:
    st.session_state.question_index = 0
if "interview_ended" not in st.session_state:
    st.session_state.interview_ended = False
if "transcript" not in st.session_state:
    st.session_state.transcript = {}
if "review_result" not in st.session_state:
    st.session_state.review_result = None

# Utility: clear any answer_* widgets from previous runs
def _clear_answer_widgets():
    for k in list(st.session_state.keys()):
        if isinstance(k, str) and k.startswith("answer_"):
            try:
                st.session_state.pop(k)
            except Exception:
                pass

# Utility: robust JSON extractor for model output
def _extract_json(text: str):
    """Best-effort JSON extractor that tolerates code fences and minor trailing commas.
    Returns a Python object or raises on failure.
    """
    # 1) If wrapped in ```json ... ``` or ``` ... ``` take the inner content
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fence:
        text = fence.group(1).strip()

    # 2) Normalize smart quotes to straight quotes
    text = text.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'")

    def _loads_try(s: str):
        return json.loads(s)

    # 3) First attempt: raw
    try:
        return _loads_try(text)
    except Exception:
        pass

    # 4) Try to extract the largest {...} block
    m = re.search(r"\{[\s\S]*\}", text)
    if m:
        candidate = m.group(0)
        # Remove trailing commas before closing braces/brackets
        candidate = re.sub(r",\s*(\})", r"\1", candidate)
        candidate = re.sub(r",\s*(\])", r"\1", candidate)
        # Try again
        try:
            return _loads_try(candidate)
        except Exception:
            # As a last resort, replace single quotes with double quotes where appropriate
            candidate2 = re.sub(r"'([^']*)'", lambda m: '"' + m.group(1).replace('"','\\"') + '"', candidate)
            return _loads_try(candidate2)
    # If nothing matched, raise a clear error
    snippet = text if len(text) <= 500 else text[:500] + "..."
    raise ValueError(f"Could not parse JSON from model output. Snippet: {snippet}")

# ---------- Controls ----------
col1, col2 = st.columns(2)
with col1:
    if st.button("Start Interview", key="start_btn"):
        if (not API_KEY) or ("PASTE_YOUR_GEMINI_API_KEY_HERE" in API_KEY):
            st.error("Set your Gemini API key in the code (API_KEY) or via the GEMINI_API_KEY environment variable.")
        else:
            st.session_state.started = True
            st.session_state.start_time = time.time()
            st.session_state.qa = []
            st.session_state.current_q = None
            st.session_state.question_index = 0
            st.session_state.interview_ended = False
            st.session_state.transcript = {}
            st.session_state.review_result = None
            # Clear any stale inputs
            _clear_answer_widgets()
            st.success("Interview started! Use the controls below to continue.")
            st.rerun()

with col2:
    if st.button("End Interview", key="end_btn"):
        if not st.session_state.started:
            st.warning("Interview hasn't started yet.")
        else:
            st.session_state.interview_ended = True
            st.session_state.started = False
            # Prevent stale UI values affecting the next run
            _clear_answer_widgets()
            st.rerun()

# ---------- Timer and status display ----------
if st.session_state.started and st.session_state.start_time:
    elapsed = time.time() - st.session_state.start_time
    remaining = max(0, total_minutes * 60 - int(elapsed))
    mins = remaining // 60
    secs = remaining % 60
    st.info(f"⏱️ Time remaining: {int(mins):02d}:{int(secs):02d}")
    if remaining <= 0:
        st.warning("Time is up! Interview will end and your answers will be reviewed.")
        # Auto-submit current question with any typed answer
        try:
            if st.session_state.get("current_q") is not None:
                current_idx = st.session_state.question_index
                current_answer = st.session_state.get(f"answer_{current_idx}", "") or ""
                now = time.time()
                st.session_state.qa.append({
                    "question": st.session_state.current_q.get("question", ""),
                    "answer": current_answer.strip(),
                    "q_time": st.session_state.q_generated_time,
                    "a_time": now,
                    "difficulty": st.session_state.current_q.get("difficulty", "medium")
                })
                st.session_state.question_index += 1
                st.session_state.current_q = None
        except Exception:
            pass
        st.session_state.interview_ended = True
        st.session_state.started = False
        st.rerun()
else:
    st.write("Interview not running. Click **Start Interview** to begin.")

# ---------- Function to ask next question ----------
def generate_question(
    subject: str,
    previous_qa: List[Dict],
    style: str,
    api_key: str,
    temperature: float = 1.0,
) -> Dict:
    """
    Ask Gemini to generate one interview question adapted to the subject and previous answers.
    Return a dict: {"question": str, "difficulty": "easy|medium|hard"}
    """
    # Build a short list of previous questions to avoid duplicates
    prev_questions = [
        (item.get("question", "") or "").strip()
        for item in previous_qa
        if item.get("question")
    ]
    prev_questions = [q for q in prev_questions if q]
    prev_questions_list = json.dumps(prev_questions[-8:], indent=2)

    prompt = f"""
You are an expert interviewer for the subject/role: "{subject}".
Style: {style}.
Generate exactly ONE interview question (1-2 sentences), and assign a difficulty: easy, medium, or hard.
If there are previous Q&A, adapt difficulty accordingly (increase slightly over time unless answers are weak).

Rules:
- Do NOT repeat or closely paraphrase any of these previous questions:
{prev_questions_list}
- Vary the focus each time (concepts, scenarios, edge cases, trade-offs, debugging) to keep it fresh.
- Keep it concise and specific.

Return ONLY a valid JSON object with fields:
{{
    "question": "<question text only>",
    "difficulty": "easy|medium|hard"
}}
"""
    # Try up to 3 times to avoid duplicates and ensure a valid question
    attempts = 0
    last_raw = ""
    prev_set = {q.lower() for q in prev_questions}
    while attempts < 3:
        temp_use = min(1.0, temperature + attempts * 0.1)
        raw = call_gemini(
            prompt,
            api_key,
            temperature=temp_use,
            max_output_tokens=256,
        )
        last_raw = raw
        try:
            obj = _extract_json(raw)
            q = (obj.get("question") or "").strip()
            diff = (obj.get("difficulty") or "medium").strip().lower()
            if diff not in {"easy", "medium", "hard"}:
                diff = "medium"
            if not q:
                raise ValueError("Empty question")
            # Avoid duplicates
            if q.lower() in prev_set:
                attempts += 1
                continue
            return {"question": q, "difficulty": diff}
        except Exception:
            attempts += 1
            continue

    # Fallback: treat entire text as question, default difficulty
    return {
        "question": (last_raw or "Question unavailable").strip(),
        "difficulty": "medium",
    }

# ---------- Function to review & score ----------
def review_and_score(subject: str, qa: List[Dict], api_key: str) -> str:
    """
    Ask Gemini to review the user's answers and return a detailed review.
    We request per-question quality_score in 0-100; overall weighted marks will be computed locally.
    """
    prompt = f"""
You are a professional interviewer and evaluator for the role: "{subject}".
You will be provided with a list of question-answer pairs from a candidate. For each Q&A produce a constructive critique (2-4 sentences) and a per-question quality_score from 0 to 100.
Also provide a one-sentence summary and three improvement suggestions. Do not compute overall score.

Input Q&A:
{json.dumps(qa, indent=2)}

Output a JSON object ONLY with this exact structure (no commentary, no Markdown, no extra keys):
{{
  "summary": "<one-sentence summary>",
  "improvements": ["...","...","..."],
  "per_question": [
    {{
      "question": "<original question>",
      "answer": "<candidate answer>",
      "feedback": "<concise critique>",
      "quality_score": <integer 0-100>
    }}
  ]
}}
Be concise and keep JSON valid. Return ONLY JSON. Round quality_score to integers. Do not include trailing commas.
"""
    return call_gemini(prompt, api_key, temperature=0.0, max_output_tokens=1200)


# ---------- Local scoring: difficulty-weighted to 100 marks ----------
def compute_weighted_marks(qa: List[Dict], review: Dict) -> Dict:
    """Compute weighted marks out of 100 using question difficulty.
    - difficulty weights: easy=1, medium=2, hard=3
    - per-question max marks = 100 * w_i / sum(w)
    - awarded marks = max_marks * (quality_score / 100)
    Returns an updated review dict with overall_score and per_question entries extended with marks info.
    """
    per_q = review.get("per_question", [])
    # Align by index order (qa and per_q generated in same order)
    weights = []
    for i, item in enumerate(qa):
        diff = (item.get("difficulty") or "medium").lower()
        w = 1 if diff == "easy" else (3 if diff == "hard" else 2)
        weights.append(w)
    total_w = max(1, sum(weights))

    # Compute marks per question
    awarded_total = 0.0
    enriched = []
    for i, pq in enumerate(per_q):
        qraw = pq.get("quality_score", 0)
        if isinstance(qraw, str):
            # remove non-digits like % and spaces
            qraw_clean = re.sub(r"[^0-9]", "", qraw)
            qval = int(qraw_clean) if qraw_clean else 0
        else:
            try:
                qval = int(float(qraw))
            except Exception:
                qval = 0
        quality = int(max(0, min(100, qval)))
        w = weights[i] if i < len(weights) else 2
        max_marks = 100.0 * w / total_w
        awarded = round(max_marks * (quality / 100.0))
        awarded_total += awarded
        enriched.append({
            **pq,
            "max_marks": round(max_marks),
            "awarded_marks": int(awarded)
        })

    overall = int(round(awarded_total))
    out = {
        **review,
        "overall_score": overall,
        "per_question": enriched
    }
    return out

# Auto-refresh every second for live countdown, only while running
if st.session_state.started and not st.session_state.interview_ended:
    refreshed = False
    try:
        from streamlit_autorefresh import st_autorefresh
        st_autorefresh(interval=1000, key="ai_interviewer_live_timer")
        refreshed = True
    except Exception:
        pass
    if not refreshed:
        # Fallback: simple meta refresh every 1s
        st.markdown("<meta http-equiv='refresh' content='1'>", unsafe_allow_html=True)

# ---------- Main interview flow ----------
if st.session_state.started and not st.session_state.interview_ended:
    # Generate a question if none exists
    if st.session_state.current_q is None:
        try:
            q_obj = generate_question(subject, st.session_state.qa, followup_style, API_KEY)
        except Exception as e:
            st.error(f"Error generating question: {e}")
            q_obj = {"question": "Could not generate question due to API error.", "difficulty": "medium"}
        st.session_state.current_q = q_obj
        st.session_state.q_generated_time = time.time()

    st.subheader(f"Question #{st.session_state.question_index + 1} — Difficulty: {st.session_state.current_q.get('difficulty','medium').title()}")
    st.write(st.session_state.current_q.get("question", ""))

    answer_text = st.text_area("Type your answer here", height=200, key=f"answer_{st.session_state.question_index}")

    cols = st.columns([1,1,1])
    with cols[0]:
        if st.button("Skip / Next", key=f"next_{st.session_state.question_index}"):
            now = time.time()
            item = {
                "question": st.session_state.current_q.get("question", ""),
                "answer": answer_text.strip(),
                "q_time": st.session_state.q_generated_time,
                "a_time": now,
                "difficulty": st.session_state.current_q.get("difficulty", "medium")
            }
            if not item["answer"]:
                item["skipped"] = True
            if st.session_state.question_index < len(st.session_state.qa):
                st.session_state.qa[st.session_state.question_index] = item
            else:
                st.session_state.qa.append(item)
            st.session_state.question_index += 1
            st.session_state.current_q = None
            st.session_state[f"answer_{st.session_state.question_index}"] = ""
            if st.session_state.question_index >= max_questions:
                st.success("Reached the maximum number of questions configured. Interview will end and be reviewed.")
                st.session_state.interview_ended = True
                st.session_state.started = False
            st.rerun()

    with cols[1]:
        if st.button("Previous", key=f"prev_{st.session_state.question_index}"):
            if st.session_state.question_index > 0:
                st.session_state.question_index -= 1
                if st.session_state.question_index < len(st.session_state.qa):
                    prev = st.session_state.qa[st.session_state.question_index]
                    st.session_state.current_q = {
                        "question": prev.get("question", ""),
                        "difficulty": prev.get("difficulty", "medium"),
                    }
                    st.session_state.q_generated_time = prev.get("q_time", time.time())
                    st.session_state[f"answer_{st.session_state.question_index}"] = prev.get("answer", "")
                else:
                    st.session_state.current_q = None
                st.rerun()

    with cols[2]:
        if st.button("Submit Exam", key="submit_exam"):
            now = time.time()
            curr_idx = st.session_state.question_index
            item = {
                "question": st.session_state.current_q.get("question", "") if st.session_state.current_q else "",
                "answer": (st.session_state.get(f"answer_{curr_idx}", "") or "").strip(),
                "q_time": st.session_state.get("q_generated_time", time.time()),
                "a_time": now,
                "difficulty": st.session_state.current_q.get("difficulty", "medium") if st.session_state.current_q else "medium",
            }
            if item["question"]:
                if not item["answer"]:
                    item["skipped"] = True
                if curr_idx < len(st.session_state.qa):
                    st.session_state.qa[curr_idx] = item
                else:
                    st.session_state.qa.append(item)
            st.session_state.interview_ended = True
            st.session_state.started = False
            st.rerun()

    st.markdown("---")
    if st.session_state.qa:
        st.write("Previous Q&A:")
        for idx, item in enumerate(reversed(st.session_state.qa[-3:])):
            diff = item.get('difficulty', 'medium').title()
            st.write(f"**Q ({diff}):** {item.get('question')}")
            st.write(f"**A:** {item.get('answer') or '*[skipped]*'}")
            st.write("---")

# ---------- After interview: review and scoring ----------
if st.session_state.interview_ended and st.session_state.qa:
    st.header("🔎 Review & Score")
    st.write(f"Total Q&A collected: {len(st.session_state.qa)}")
    if not st.session_state.review_result:
        with st.spinner("Asking Gemini to review your answers..."):
            try:
                raw = review_and_score(subject, st.session_state.qa, API_KEY)
                parsed = _extract_json(raw)
                # Ensure per_question exists
                if not isinstance(parsed.get("per_question"), list):
                    raise RuntimeError("Model did not return per_question list")
                # Fill missing quality for empty answers
                for i, pq in enumerate(parsed["per_question"]):
                    if not st.session_state.qa[i].get("answer"):
                        pq["quality_score"] = 0
                # Compute weighted marks and cache
                scored = compute_weighted_marks(st.session_state.qa, parsed)
                st.session_state.review_result = scored
            except Exception as e:
                st.error(f"Failed to get review from Gemini: {e}")
                with st.expander("Show raw model output"):
                    try:
                        st.code(raw, language="json")
                    except Exception:
                        st.write(raw)
                st.stop()

    # Display results
    review = st.session_state.review_result
    st.subheader(f"Overall score (out of 100): {review.get('overall_score', 'N/A')}")
    st.write("Summary:", review.get("summary", ""))
    st.write("Improvements:")
    for it in review.get("improvements", [])[:3]:
        st.write("-", it)

    st.markdown("#### Per-question feedback")
    per_q = review.get("per_question", [])
    for pq in per_q:
        st.write(f"**Q:** {pq.get('question')}")
        st.write(f"**Your answer:** {pq.get('answer')}")
        st.write(f"**Feedback:** {pq.get('feedback')}")
        st.write(f"**Quality score (0-100):** {pq.get('quality_score')}")
        if pq.get('max_marks') is not None:
            st.write(f"**Marks:** {pq.get('awarded_marks')} / {pq.get('max_marks')}")
        st.write("---")

    # Save transcript for download
    st.session_state.transcript = {
        "subject": subject,
        "started_at": st.session_state.start_time,
        "qa": st.session_state.qa,
        "review": review
    }

    st.download_button(
        label="Download transcript & review (JSON)",
        data=json.dumps(st.session_state.transcript, indent=2),
        file_name="interview_transcript.json",
        mime="application/json"
    )

# ---------- Helpful tips / notes ----------
st.sidebar.markdown("---")
st.sidebar.markdown("**Notes & tips**\n- This demo asks Gemini to generate interview questions and to review answers.\n- Keep your API key safe; do not share publicly.\n- The app checks time only when you submit/advance — it does not run background timers.\n- If Gemini returns non-JSON review, the app tries to extract JSON from the model output.")

st.markdown("---")
st.markdown("Built with ❤️ for prototyping. If you want features like: real-time countdown, audio answers, or multi-turn context persistence across sessions — I can help extend this.")
