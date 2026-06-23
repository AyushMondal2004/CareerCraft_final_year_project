import streamlit as st
import requests
import json
from pdf_utils import generate_cover_letter_pdf, generate_study_plan_pdf, generate_interview_summary_pdf, generate_linkedin_pdf

# --- CONFIG ---
BASE_URL = "http://localhost:8000"

# --- SESSION STATE INITIALIZATION ---
# This acts as our "Memory" so you don't have to copy-paste IDs
if 'token' not in st.session_state: st.session_state.token = None
if 'resume_id' not in st.session_state: st.session_state.resume_id = None
if 'job_id' not in st.session_state: st.session_state.job_id = None
if 'match_id' not in st.session_state: st.session_state.match_id = None
# Interview state (real-time adaptive)
if 'interview_id' not in st.session_state: st.session_state.interview_id = None
if 'interview_type' not in st.session_state: st.session_state.interview_type = None
if 'current_question' not in st.session_state: st.session_state.current_question = None
if 'chat_history' not in st.session_state: st.session_state.chat_history = []
if 'interview_scores' not in st.session_state: st.session_state.interview_scores = []
if 'interview_ended' not in st.session_state: st.session_state.interview_ended = False
# PDF export state
if 'cover_letter_text' not in st.session_state: st.session_state.cover_letter_text = None
if 'cover_letter_tone' not in st.session_state: st.session_state.cover_letter_tone = None
if 'study_plan_data' not in st.session_state: st.session_state.study_plan_data = None
if 'quick_skill_data' not in st.session_state: st.session_state.quick_skill_data = None
if 'linkedin_result' not in st.session_state: st.session_state.linkedin_result = None

# --- SIDEBAR STATUS ---
st.sidebar.title("CareerCraft 🚀")

# Auth Status
if st.session_state.token:
    st.sidebar.success(f"Logged In")
    if st.sidebar.button("Logout"):
        st.session_state.clear()
        st.rerun()
else:
    st.sidebar.warning("Not Logged In")

# ID Tracker (Debug View)
with st.sidebar.expander("Session Data (Hidden Magic)"):
    st.write(f"**Resume ID:** `{st.session_state.resume_id}`")
    st.write(f"**Job ID:** `{st.session_state.job_id}`")
    st.write(f"**Match ID:** `{st.session_state.match_id}`")

# --- MAIN NAVIGATION ---
menu = ["Login/Signup", "1. Resume", "2. Job Description", "3. Gap Analysis", "4. Study Plan", "5. Cover Letter", "6. Interview", "7. LinkedIn Optimizer"]
choice = st.sidebar.selectbox("Navigate", menu)

def get_auth_headers():
    return {"Authorization": f"Bearer {st.session_state.token}"}

# ==========================================
# 0. AUTHENTICATION
# ==========================================
if choice == "Login/Signup":
    st.header("🔐 Authentication")
    
    # ADDED "Reset Password" tab here
    tab1, tab2, tab3 = st.tabs(["Login", "Signup", "Reset Password"])

    # --- TAB 1: LOGIN ---
    with tab1:
        email = st.text_input("Email", "sayan@example.com")
        password = st.text_input("Password", "sayan123", type="password")
        if st.button("Login"):
            try:
                # Backend expects Form Data for OAuth2
                res = requests.post(f"{BASE_URL}/auth/login", data={"username": email, "password": password})
                if res.status_code == 200:
                    st.session_state.token = res.json()["access_token"]
                    st.success("Login Successful!")
                    st.rerun()
                else:
                    st.error(f"Error: {res.text}")
            except Exception as e:
                st.error(f"Connection Error: {e}")

    # --- TAB 2: SIGNUP ---
    with tab2:
        s_name = st.text_input("Name")
        s_email = st.text_input("Signup Email")
        s_pass = st.text_input("Signup Password", type="password")
        if st.button("Create Account"):
            payload = {"name": s_name, "email": s_email, "password": s_pass}
            res = requests.post(f"{BASE_URL}/auth/signup", json=payload)
            if res.status_code == 201:
                st.success("Account Created! Please Login.")
            else:
                st.error(res.text)

    # --- TAB 3: RESET PASSWORD (NEW) ---
    with tab3:
        st.subheader("Step 1: Request Reset Token")
        st.caption("Since we don't have a real email server, the token will appear in your **Backend Terminal**.")
        
        reset_email = st.text_input("Enter your registered email")
        if st.button("Request Token"):
            try:
                res = requests.post(f"{BASE_URL}/auth/forgot-password", json={"email": reset_email})
                if res.status_code == 200:
                    st.info("✅ Token generated! Check your VS Code/Terminal output.")
                else:
                    st.error(res.text)
            except Exception as e:
                st.error(f"Error: {e}")

        st.divider()

        st.subheader("Step 2: Update Password")
        reset_token = st.text_input("Paste the Token here")
        new_password = st.text_input("Enter New Password", type="password")
        
        if st.button("Change Password"):
            try:
                payload = {"token": reset_token, "new_password": new_password}
                res = requests.post(f"{BASE_URL}/auth/reset-password", json=payload)
                if res.status_code == 200:
                    st.success("🎉 Password updated successfully! Go to the Login tab.")
                else:
                    st.error(f"Failed: {res.text}")
            except Exception as e:
                st.error(f"Error: {e}")

# ==========================================
# 1. RESUME UPLOAD
# ==========================================
elif choice == "1. Resume":
    st.header("📄 Upload Resume")
    if not st.session_state.token:
        st.error("Please Login first.")
    else:
        uploaded_file = st.file_uploader("Choose PDF", type=["pdf"])
        if uploaded_file and st.button("Upload & Parse"):
            with st.spinner("Parsing Resume..."):
                files = {"file": uploaded_file}
                res = requests.post(f"{BASE_URL}/resume/upload", headers=get_auth_headers(), files=files)
                
                if res.status_code == 200:
                    data = res.json()
                    st.session_state.resume_id = data["id"]
                    st.success("Resume Parsed Successfully!")
                    
                    # Display Results
                    st.subheader(f"Detected: {data.get('parsed_profile', {}).get('name')}")
                    st.write("**Skills Found:**")
                    st.write(", ".join(data.get("parsed_profile", {}).get("skills", [])))
                else:
                    st.error("Upload failed.")

# ==========================================
# 2. JOB DESCRIPTION
# ==========================================
elif choice == "2. Job Description":
    st.header("💼 Job Description")
    if not st.session_state.token:
        st.error("Please Login first.")
    else:
        col1, col2 = st.columns(2)
        with col1:
            title = st.text_input("Job Title", "Backend Developer")
        with col2:
            company = st.text_input("Company", "Tech Corp")
        
        # New Location Input
        location = st.text_input("Location", "Remote") 
        
        desc = st.text_area("Paste Job Description Here", height=200)
        
        if st.button("Parse Job"):
            if not desc:
                st.error("Please paste the job description text.")
            else:
                with st.spinner("Analyzing Job Requirements..."):
                    # Include location in the payload
                    payload = {
                        "title": title, 
                        "company": company, 
                        "location": location, 
                        "description": desc
                    }
                    
                    try:
                        res = requests.post(f"{BASE_URL}/job/parse", headers=get_auth_headers(), json=payload)
                        
                        if res.status_code == 201:
                            data = res.json()
                            st.session_state.job_id = data["id"]
                            st.success("Job Parsed Successfully!")
                            st.info(f"**ID:** `{data['id']}`")
                            st.write("**Required Skills Extracted:**")
                            st.write(", ".join(data["required_skills"]))
                        else:
                            st.error(f"Failed to parse job. Error: {res.text}")
                    except Exception as e:
                        st.error(f"Connection Error: {e}")

# ==========================================
# 3. GAP ANALYSIS
# ==========================================
elif choice == "3. Gap Analysis":
    st.header("📊 Skill Gap Analysis")
    
    # Auto-Check IDs
    if not st.session_state.resume_id or not st.session_state.job_id:
        st.warning("⚠️ Missing Data! Please upload a Resume (Step 1) and Job (Step 2) first.")
    else:
        if st.button("Analyze Match"):
            payload = {"resume_id": st.session_state.resume_id, "job_id": st.session_state.job_id}
            res = requests.post(f"{BASE_URL}/gap-analysis/analyze", headers=get_auth_headers(), json=payload)
            
            if res.status_code == 200:
                data = res.json()
                
                # Auto-save match ID for Study Plan
                match_id = data.get("id")
                if match_id:
                    st.session_state.match_id = match_id
                
                st.balloons()
                col1, col2 = st.columns(2)
                col1.metric("Match Score", f"{data['match_score']}%")
                col2.metric("Weighted Score", f"{data.get('weighted_score', 'N/A')}%")
                
                st.error(f"❌ Missing Skills: {', '.join(data['missing_skills'])}")
                st.success(f"✅ Matched Skills: {', '.join(data['matched_skills'])}")
                
                if match_id:
                    st.info("✅ Match ID saved! Head to **Study Plan** — it's auto-populated.")
                else:
                    st.warning("⚠️ Match ID not returned. You can still search skills manually in Study Plan.")

            else:
                st.error("Analysis Failed")

# ==========================================
# 4. STUDY PLAN
# ==========================================
elif choice == "4. Study Plan":
    st.header("📚 AI Study Recommender")
    
    if not st.session_state.token:
        st.error("Please Login first.")
    else:
        # --- Mode selection ---
        tab_plan, tab_skill = st.tabs(["📋 Full Study Plan (from Gap Analysis)", "🔍 Quick Skill Search"])
        
        # Type/difficulty icon helpers
        _TYPE_ICONS = {
            "Documentation": "📄", "Video": "🎥", "Course": "🎓",
            "Article": "📝", "Practice": "💻",
        }
        _DIFF_BADGES = {
            "beginner": "🟢 Beginner", "intermediate": "🟡 Intermediate",
            "advanced": "🔴 Advanced",
        }
        
        def _render_resources(materials):
            """Render a list of resources with icons and badges."""
            if not materials:
                st.info("No resources found for this skill.")
                return
            
            # Group by type
            grouped = {}
            for mat in materials:
                rtype = mat.get("type", "Article")
                grouped.setdefault(rtype, []).append(mat)
            
            for rtype, items in grouped.items():
                icon = _TYPE_ICONS.get(rtype, "📎")
                st.markdown(f"**{icon} {rtype}**")
                for mat in items:
                    diff = _DIFF_BADGES.get(mat.get("difficulty", "beginner"), "🟢 Beginner")
                    source = mat.get("source", "")
                    source_tag = f" · *{source}*" if source else ""
                    st.markdown(
                        f"&nbsp;&nbsp;&nbsp;&nbsp;• [{mat['title']}]({mat['url']}) "
                        f"— `{diff}`{source_tag}"
                    )
        
        # --- TAB 1: Full Plan from Gap Analysis match ---
        with tab_plan:
            match_id_input = st.text_input(
                "Match ID",
                value=st.session_state.match_id or "",
                help="Auto-populated after Gap Analysis. You can also paste one manually."
            )
            
            if st.button("🚀 Generate Full Study Plan", use_container_width=True):
                if not match_id_input:
                    st.error("Match ID required. Run Gap Analysis first (Step 3).")
                else:
                    with st.spinner("🤖 AI is curating learning resources for your skill gaps..."):
                        res = requests.post(
                            f"{BASE_URL}/materials/plan",
                            headers=get_auth_headers(),
                            json={"match_id": match_id_input}
                        )
                        
                        if res.status_code == 200:
                            st.session_state.study_plan_data = res.json()
                        else:
                            st.error(f"Failed to generate plan. Check if the Match ID is valid. ({res.status_code})")
            
            # Display & Download (persistent across Streamlit reruns)
            if st.session_state.study_plan_data is not None:
                plan = st.session_state.study_plan_data
                if not plan:
                    st.success("🎉 No skill gaps found — you're all set!")
                else:
                    st.success(f"Found resources for {len(plan)} skills")
                    for item in plan:
                        skill_name = item.get("skill", "Unknown")
                        count = len(item.get("materials", []))
                        with st.expander(f"📖 {skill_name.title()}  ({count} resources)", expanded=True):
                            _render_resources(item.get("materials", []))
                    
                    pdf_bytes = generate_study_plan_pdf(plan)
                    st.download_button(
                        "📥 Download Study Plan as PDF",
                        data=pdf_bytes,
                        file_name="CareerCraft_Study_Plan.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )
        
        # --- TAB 2: Quick single-skill search ---
        with tab_skill:
            skill_input = st.text_input("Enter a skill to learn", placeholder="e.g., Docker, React, Machine Learning")
            
            if st.button("🔍 Find Resources", use_container_width=True):
                if not skill_input or not skill_input.strip():
                    st.error("Please enter a skill name.")
                else:
                    with st.spinner(f"🤖 Finding the best resources for **{skill_input}**..."):
                        res = requests.get(
                            f"{BASE_URL}/materials/recommend",
                            headers=get_auth_headers(),
                            params={"skill": skill_input.strip()}
                        )
                        
                        if res.status_code == 200:
                            st.session_state.quick_skill_data = res.json()
                        else:
                            st.error(f"Search failed. ({res.status_code})")
            
            # Display & Download (persistent across Streamlit reruns)
            if st.session_state.quick_skill_data:
                data = st.session_state.quick_skill_data
                st.success(f"Resources for **{data.get('skill', '')}**")
                _render_resources(data.get("materials", []))
                
                # Wrap single skill into plan format for PDF
                skill_plan = [{"skill": data.get("skill", "Skill"), "materials": data.get("materials", [])}]
                pdf_bytes = generate_study_plan_pdf(skill_plan)
                st.download_button(
                    "📥 Download as PDF",
                    data=pdf_bytes,
                    file_name=f"CareerCraft_{data.get('skill', 'Skill')}_Resources.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )

# ==========================================
# 5. COVER LETTER
# ==========================================
elif choice == "5. Cover Letter":
    st.header("✍️ AI Cover Letter")
    
    if not st.session_state.resume_id or not st.session_state.job_id:
        st.warning("Please complete Step 1 and 2 first.")
    else:
        tone = st.selectbox("Select Tone", ["professional", "enthusiastic", "confident"])
        if st.button("Generate Letter"):
            with st.spinner("Groq is writing..."):
                payload = {
                    "resume_id": st.session_state.resume_id, 
                    "job_id": st.session_state.job_id,
                    "tone": tone
                }
                res = requests.post(f"{BASE_URL}/cover-letter/generate", headers=get_auth_headers(), json=payload)
                
                if res.status_code == 200:
                    st.session_state.cover_letter_text = res.json()["cover_letter"]
                    st.session_state.cover_letter_tone = tone
                    st.success("Cover letter generated!")
                else:
                    st.error("Generation failed.")
        
        # Display & Download (persistent across Streamlit reruns)
        if st.session_state.cover_letter_text:
            st.text_area("Your Cover Letter", st.session_state.cover_letter_text, height=400)
            pdf_bytes = generate_cover_letter_pdf(
                st.session_state.cover_letter_text,
                st.session_state.cover_letter_tone or ""
            )
            st.download_button(
                "📥 Download as PDF",
                data=pdf_bytes,
                file_name="CareerCraft_Cover_Letter.pdf",
                mime="application/pdf",
                use_container_width=True
            )

# ==========================================
# 6. MOCK INTERVIEW
# ==========================================
elif choice == "6. Interview":
    st.header("🎤 Mock Interview Bot")
    
    if not st.session_state.token:
        st.error("Please Login first.")
    elif not st.session_state.resume_id or not st.session_state.job_id:
        st.warning("⚠️ Please upload a Resume (Step 1) and parse a Job Description (Step 2) first.")
    else:
        # --- Helper to reset interview state ---
        def _reset_interview():
            st.session_state.interview_id = None
            st.session_state.interview_type = None
            st.session_state.current_question = None
            st.session_state.chat_history = []
            st.session_state.interview_scores = []
            st.session_state.interview_ended = False

        # --- INTERVIEW NOT STARTED: Show section selection ---
        if st.session_state.interview_id is None and not st.session_state.interview_ended:
            st.write("Choose your interview type to begin:")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("🔧 Technical Interview")
                st.write("Adaptive technical questions based on your resume and the job requirements. Covers coding, system design, tools, and frameworks.")
                start_tech = st.button("Start Technical Interview", use_container_width=True)
            
            with col2:
                st.subheader("🤝 HR Interview")
                st.write("Personal fit questions covering motivation, location, career goals, culture fit, and behavioral scenarios.")
                start_hr = st.button("Start HR Interview", use_container_width=True)
            
            selected_type = None
            if start_tech:
                selected_type = "technical"
            elif start_hr:
                selected_type = "hr"
            
            if selected_type:
                with st.spinner("AI is preparing your first question..."):
                    payload = {
                        "resume_id": st.session_state.resume_id,
                        "job_id": st.session_state.job_id,
                        "interview_type": selected_type
                    }
                    res = requests.post(f"{BASE_URL}/interview/start", headers=get_auth_headers(), json=payload)
                    
                    if res.status_code == 200:
                        data = res.json()
                        st.session_state.interview_id = data["interview_id"]
                        st.session_state.interview_type = data["interview_type"]
                        st.session_state.current_question = data["question"]
                        st.session_state.chat_history = []
                        st.session_state.interview_scores = []
                        st.session_state.interview_ended = False
                        st.rerun()
                    else:
                        st.error(f"Failed to start interview: {res.text}")
        
        # --- INTERVIEW ENDED: Show Summary ---
        elif st.session_state.interview_ended:
            st.success("🎉 Interview Complete!")
            
            scores = st.session_state.interview_scores
            if scores:
                avg_score = sum(s["rating"] for s in scores) / len(scores)
                
                # Overall metrics
                col1, col2, col3 = st.columns(3)
                col1.metric("Average Score", f"{avg_score:.1f}/10")
                col2.metric("Questions Answered", str(len(scores)))
                
                if avg_score >= 8:
                    col3.metric("Performance", "⭐ Excellent")
                elif avg_score >= 6:
                    col3.metric("Performance", "👍 Good")
                elif avg_score >= 4:
                    col3.metric("Performance", "📝 Needs Work")
                else:
                    col3.metric("Performance", "⚠️ Keep Practicing")
                
                # Per-question breakdown
                st.subheader("📊 Question-by-Question Breakdown")
                for s in scores:
                    rating = s["rating"]
                    icon = "🟢" if rating >= 7 else "🟡" if rating >= 5 else "🔴"
                    st.write(f"{icon} **Q{s['q_num']}** [{s['topic']}]: **{rating}/10**")
                
                # Topic averages
                topic_groups = {}
                for s in scores:
                    topic_groups.setdefault(s["topic"], []).append(s["rating"])
                if len(topic_groups) > 1:
                    st.subheader("📈 Scores by Topic")
                    for topic, ratings in topic_groups.items():
                        avg = sum(ratings) / len(ratings)
                        st.write(f"**{topic}**: {avg:.1f}/10 ({len(ratings)} questions)")
            else:
                st.info("No questions were answered.")
            
            # Full transcript
            with st.expander("📜 Full Interview Transcript", expanded=False):
                for msg in st.session_state.chat_history:
                    if msg["role"] in ("user", "assistant"):
                        with st.chat_message(msg["role"]):
                            st.write(msg["content"])
            
            # Download Summary as PDF
            if st.session_state.interview_scores:
                pdf_bytes = generate_interview_summary_pdf(
                    st.session_state.interview_scores,
                    st.session_state.chat_history,
                    st.session_state.interview_type or ""
                )
                st.download_button(
                    "📥 Download Summary as PDF",
                    data=pdf_bytes,
                    file_name="CareerCraft_Interview_Summary.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            
            if st.button("🔄 Start New Interview"):
                _reset_interview()
                st.rerun()
        
        # --- INTERVIEW IN PROGRESS: Chat Interface ---
        else:
            interview_type_label = "🔧 Technical" if st.session_state.interview_type == "technical" else "🤝 HR"
            q_count = len(st.session_state.interview_scores)
            
            st.caption(f"{interview_type_label} Interview in progress • {q_count} question{'s' if q_count != 1 else ''} answered")
            
            # End Interview button (always visible at top)
            if st.button("🛑 End Interview & See Results", type="secondary"):
                with st.spinner("Wrapping up..."):
                    payload = {"interview_id": st.session_state.interview_id}
                    requests.post(f"{BASE_URL}/interview/end", headers=get_auth_headers(), json=payload)
                st.session_state.interview_ended = True
                st.rerun()
            
            st.divider()
            
            # Display chat history
            for msg in st.session_state.chat_history:
                if msg["role"] in ("user", "assistant"):
                    with st.chat_message(msg["role"]):
                        st.write(msg["content"])
            
            # Show current question
            curr_q = st.session_state.current_question
            if curr_q:
                topic_badge = f"[{curr_q.get('topic', 'General')}]"
                q_num = q_count + 1
                with st.chat_message("assistant"):
                    st.write(f"**Question {q_num}** {topic_badge}: {curr_q['text']}")
            
            # User answer input
            user_ans = st.chat_input("Type your answer here...")
            
            if user_ans and curr_q:
                # 1. Add question + answer to history
                topic_badge = f"[{curr_q.get('topic', 'General')}]"
                q_num = q_count + 1
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": f"**Question {q_num}** {topic_badge}: {curr_q['text']}"
                })
                st.session_state.chat_history.append({"role": "user", "content": user_ans})
                
                # 2. Submit answer — get feedback + next question
                with st.spinner("AI is grading and preparing the next question..."):
                    payload = {
                        "interview_id": st.session_state.interview_id,
                        "user_answer": user_ans
                    }
                    res = requests.post(f"{BASE_URL}/interview/submit_answer", headers=get_auth_headers(), json=payload)
                    
                    if res.status_code == 200:
                        data = res.json()
                        fb = data["feedback"]
                        rating = fb["rating"]
                        
                        # 3. Add feedback to chat
                        fb_text = f"**Rating:** {rating}/10\n\n**Feedback:** {fb['feedback']}\n\n**Ideal Answer:** {fb['sample_answer']}"
                        st.session_state.chat_history.append({"role": "assistant", "content": fb_text})
                        
                        # 4. Track score
                        st.session_state.interview_scores.append({
                            "q_num": q_num,
                            "topic": curr_q.get("topic", "General"),
                            "rating": rating
                        })
                        
                        # 5. Set next question
                        st.session_state.current_question = data.get("next_question")
                        st.rerun()
                    else:
                        st.error(f"Error: {res.text}")

# ==========================================
# 7. LINKEDIN OPTIMIZER
# ==========================================
elif choice == "7. LinkedIn Optimizer":
    st.header("🔗 LinkedIn Profile Optimizer")
    st.caption("Paste your LinkedIn sections below and get AI-powered suggestions tailored to your target job description.")
    
    if not st.session_state.token:
        st.error("Please Login first.")
    elif not st.session_state.job_id:
        st.warning("⚠️ Please parse a Job Description (Step 2) first so the AI can tailor suggestions to the target role.")
    else:
        # Input fields
        st.subheader("Your Current LinkedIn Profile")
        
        li_headline = st.text_input(
            "Headline",
            placeholder="e.g., Software Engineer | Python | Cloud Enthusiast",
            help="The tagline that appears right below your name on LinkedIn."
        )
        
        li_about = st.text_area(
            "About Section",
            placeholder="Paste your LinkedIn 'About' / summary here...",
            height=180,
            help="Your LinkedIn summary/bio. If left empty, the AI will generate one for you."
        )
        
        li_experience = st.text_area(
            "Experience Section",
            placeholder="Paste your LinkedIn experience bullet points here...",
            height=200,
            help="Copy-paste your experience entries. The AI will rewrite them with stronger action verbs and JD keywords."
        )
        
        if st.button("🚀 Optimize My Profile", use_container_width=True):
            if not li_headline and not li_about and not li_experience:
                st.error("Please fill in at least one section to optimize.")
            else:
                with st.spinner("🤖 AI is optimizing your LinkedIn profile..."):
                    payload = {
                        "job_id": st.session_state.job_id,
                        "headline": li_headline,
                        "about": li_about,
                        "experience": li_experience,
                    }
                    try:
                        res = requests.post(
                            f"{BASE_URL}/linkedin/optimize",
                            headers=get_auth_headers(),
                            json=payload
                        )
                        if res.status_code == 200:
                            st.session_state.linkedin_result = res.json()
                        else:
                            st.error(f"Optimization failed: {res.text}")
                    except Exception as e:
                        st.error(f"Connection Error: {e}")
        
        # Display results (persistent across Streamlit reruns)
        if st.session_state.linkedin_result:
            data = st.session_state.linkedin_result
            
            st.divider()
            st.subheader("✨ Optimized Profile")
            
            # ── Headline Suggestions ──
            headlines = data.get("headline_suggestions", [])
            if headlines:
                st.markdown("**💡 Headline Suggestions**")
                for i, h in enumerate(headlines, 1):
                    st.info(f"**Option {i}:** {h}")
            
            # ── Optimized About ──
            about_opt = data.get("about_optimized", "")
            if about_opt:
                st.markdown("**📝 Optimized About Section**")
                st.text_area("Optimized About", about_opt, height=200, key="li_about_result")
                
                about_kw = data.get("about_keywords_added", [])
                if about_kw:
                    st.success(f"🔑 **Keywords injected:** {', '.join(about_kw)}")
            
            # ── Optimized Experience ──
            exp_opt = data.get("experience_optimized", "")
            if exp_opt:
                st.markdown("**💼 Optimized Experience Section**")
                st.text_area("Optimized Experience", exp_opt, height=220, key="li_exp_result")
                
                exp_kw = data.get("experience_keywords_added", [])
                if exp_kw:
                    st.success(f"🔑 **Keywords injected:** {', '.join(exp_kw)}")
            
            # ── General Tips ──
            tips = data.get("general_tips", [])
            if tips:
                with st.expander("💡 General Profile Tips", expanded=True):
                    for tip in tips:
                        st.markdown(f"• {tip}")
            
            # ── PDF Download ──
            pdf_bytes = generate_linkedin_pdf(data)
            st.download_button(
                "📥 Download Optimization Report as PDF",
                data=pdf_bytes,
                file_name="CareerCraft_LinkedIn_Optimization.pdf",
                mime="application/pdf",
                use_container_width=True
            )