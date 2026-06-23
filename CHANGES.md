# CareerCraft — Recent Changes & Enhancements

This document details the major improvements made to the JD skill parsing, resume-JD matching algorithm, and the mock interview system.

---

## 1. LLM-Powered Job Description Skill Extraction

### Problem
The previous system used a **closed NLP taxonomy** of ~40 hardcoded skills (`skill_taxonomy.json`) to extract skills from both resumes and job descriptions. Any skill not in this list (e.g., Terraform, Kafka, Redis, Spark) was silently dropped, causing artificially inflated match scores and missed skill gaps.

### Solution
Job description parsing now uses the **Groq LLM (Llama 3)** to extract skills in an open-ended fashion, removing the taxonomy ceiling.

### Changes Made

#### `app/services/matcher.py` — Core Matching Engine

**New function: `extract_jd_skills_llm(jd_text: str) -> List[str]`**
- Sends the cleaned JD text to Groq with a structured prompt
- Prompt instructs the LLM to extract concise, resume-matchable skill names (1-3 words max)
- Consolidates granular sub-topics into parent skills (e.g., "image segmentation" + "object detection" → "computer vision")
- Post-processing filters out vague terms ("coding", "research") and overly long phrases (4+ words)
- **Automatic fallback**: If the LLM call fails or returns empty, falls back to the existing `extract_skills_advanced()` NLP pipeline

**Expanded synonym map (8 → 42 entries)**
```python
# Examples of new synonyms:
"k8s" → "kubernetes"
"postgres" → "postgresql"
"react.js" → "react"
"amazon web services" → "aws"
"sklearn" → "scikit-learn"
"golang" → "go"
"ci/cd pipelines" → "ci/cd"
```

**Improved `calculate_match()` with fuzzy comparison**
- Previously used pure set intersection — e.g., "React Native" ≠ "React"
- Now uses **word-boundary containment**: if one skill's words are a subset of the other's, it's a match
  - `react native` ✅ matches `react` (react's words ⊆ react native's words)
  - `sql` ❌ does NOT match `postgresql` (different words, correctly rejected)
- Falls back to **rapidfuzz** similarity scoring (threshold: 80%) for near-matches
- Synonym normalization runs before comparison, so `postgres` on resume matches `postgresql` in JD

#### `app/routes/job.py` — JD Parse Endpoint

Minimal 3-line change:
```diff
- from app.services.nlp import extract_skills_advanced, clean_text
+ from app.services.nlp import clean_text
+ from app.services.matcher import extract_jd_skills_llm

- extracted_skills = extract_skills_advanced(cleaned_desc)
+ extracted_skills = await extract_jd_skills_llm(cleaned_desc)
```

#### Unchanged
- Resume parsing pipeline (`nlp.py`, `resume.py`) — stays as-is
- Gap analysis endpoint — already calls `calculate_match()` which was improved in-place
- Frontend — API contract unchanged
- Pydantic models — no schema changes

---

## 2. Real-Time Adaptive Mock Interview System

### Problem
The old interview system had several limitations:
- Generated **all 10 questions upfront** at session start — no adaptiveness
- **Fixed question limit** of 10
- **Single mode** — no separation between technical and HR questions
- Grading prompt had **no role context or scoring rubric** — ratings were inconsistent
- Questions were **not adaptive** — couldn't go deeper based on answers
- **No end-of-interview summary**
- Chat history had **ordering bug** (question appeared after answer)
- Rating parsing was fragile (failed on "8/10" or "8.5")

### Solution
Complete architectural rewrite to a **real-time, adaptive, unlimited** interview system with two separate modes.

### Changes Made

#### `app/models/interview.py` — Updated Request/Response Schemas

```python
class InterviewStartRequest(BaseModel):
    resume_id: str
    job_id: str
    interview_type: str = "technical"  # NEW: "technical" or "hr"

class InterviewAnswerRequest(BaseModel):
    interview_id: str
    user_answer: str  # SIMPLIFIED: removed question_index (no longer needed)

class InterviewEndRequest(BaseModel):  # NEW
    interview_id: str
```

#### `app/routes/interview.py` — Complete Rewrite

**New Architecture: 3 Endpoints**

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/interview/start` | POST | Creates session, generates **first question only** based on type |
| `/interview/submit_answer` | POST | Grades answer → generates **next adaptive question** → returns both |
| `/interview/end` | POST | Marks session complete, returns **summary with per-topic scores** |

**Key Internal Functions:**

- **`_generate_question()`** — Builds a prompt containing ALL previous Q&A history, so the LLM:
  - Adapts difficulty based on performance
  - Never repeats a question
  - Covers different topics across the interview
  - Follows up on interesting points from previous answers

- **`_parse_rating()`** — Robust rating parser that handles:
  - Integer: `8`
  - Float: `8.5`
  - String fraction: `"8/10"`
  - String text: `"8 out of 10"`
  - Clamps to 1-10 range, defaults to 5

**Technical Interview Questions** cover:
- Coding concepts, debugging, architecture
- System design, scalability
- Specific tools/frameworks from the JD
- Scenario-based problems referencing the candidate's experience

**HR Interview Questions** cover:
- "Why do you want to join {company}?" — evaluated for company-specific enthusiasm
- "Where are you currently located? The role is in {location}..." — evaluated based on whether job is Remote vs specific city
- Career goals, notice period, salary expectations
- Culture fit, conflict resolution, leadership scenarios

**Context-Aware Grading** with 3 separate rubrics:

| Question Type | Rubric Focus |
|---------------|-------------|
| Technical | Depth, edge cases, practical examples, seniority-relative grading |
| Behavioral | STAR method, specific real examples, demonstrated growth |
| HR | Enthusiasm, alignment with role/company, practical readiness, location fit |

**Session Data Model** stored in MongoDB:
```json
{
  "interview_type": "technical",
  "job_context": { "title": "...", "company": "...", "location": "...", "required_skills": "..." },
  "candidate_context": { "skills": "...", "experience_summary": "..." },
  "current_question": { "id": 0, "topic": "...", "text": "..." },
  "answers": [ /* graded Q&A pairs */ ],
  "status": "active"  // → "completed" after /end
}
```

#### `frontend.py` — Interview UI Rewrite

**New User Flow:**

1. **Mode Selection** — Two-column layout with:
   - 🔧 **Start Technical Interview** button
   - 🤝 **Start HR Interview** button

2. **Chat Interface** (during interview):
   - Status caption: "🔧 Technical Interview in progress • 3 questions answered"
   - **🛑 End Interview & See Results** button always visible at top
   - Real-time chat with topic badges on each question (e.g., `[Python]`, `[HR - Location]`)
   - No question counter or limit — keeps going until user ends it

3. **End-of-Interview Summary**:
   - Average score metric (X/10)
   - Questions answered count
   - Performance badge: ⭐ Excellent / 👍 Good / 📝 Needs Work / ⚠️ Keep Practicing
   - Color-coded per-question breakdown (🟢 ≥7, 🟡 ≥5, 🔴 <5)
   - Topic-level averages (if multiple topics)
   - Collapsible full interview transcript
   - "🔄 Start New Interview" button

---

## Summary of All Files Changed

| File | Change Type | Description |
|------|------------|-------------|
| `app/services/matcher.py` | **Major rewrite** | LLM skill extraction, expanded synonyms, fuzzy matching |
| `app/routes/job.py` | Minor edit | Swapped NLP → LLM extraction call |
| `app/models/interview.py` | Updated | Added `interview_type`, `InterviewEndRequest`, simplified answer request |
| `app/routes/interview.py` | **Full rewrite** | Real-time adaptive questions, two modes, context-aware grading, `/end` endpoint |
| `frontend.py` | **Partial rewrite** | Two-mode selection, real-time chat, end-of-interview summary |

## Files NOT Changed

| File | Reason |
|------|--------|
| `app/services/nlp.py` | Resume-side NLP pipeline unchanged |
| `app/routes/resume.py` | Resume upload unchanged |
| `app/routes/gap_analysis.py` | Uses `calculate_match()` which was improved in-place |
| `app/services/llm_client.py` | Already had `generate_json()` — no changes needed |
| `app/services/skill_taxonomy.json` | Still used as NLP fallback, not the primary source |
