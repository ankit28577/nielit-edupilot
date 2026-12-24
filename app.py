import hmac
import time
from datetime import datetime
import streamlit as st
import pandas as pd
from core.gemini_client import generate_response
from core.ppt_maker import plan_slides, build_pptx
from core.pdf_maker import make_pdf

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="NIELIT EduPilot AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #fdf2f8, #eef2ff 45%, #ecfeff); }
[data-testid="stHeader"] { background: transparent; }

[data-testid="stSidebar"] { background: linear-gradient(180deg, #4c1d95, #7e22ce 55%, #be185d); }
[data-testid="stSidebar"] * { color: white !important; }
[data-testid="stSidebar"] [data-testid="stRadio"], [data-testid="stSidebar"] [data-testid="stRadio"] > div, [data-testid="stSidebar"] [role="radiogroup"] { width: 100% !important; }
[data-testid="stSidebar"] [role="radiogroup"] label {
    width: 100%; padding: 9px 12px; margin-bottom: 5px; border-radius: 12px;
    background: rgba(255,255,255,0.10);
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(255,255,255,0.22); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(90deg, #f59e0b, #ec4899);
}

.hero {
    background: linear-gradient(120deg, #4f46e5, #9333ea 55%, #db2777);
    padding: 32px; border-radius: 22px; margin-bottom: 25px;
    box-shadow: 0 12px 30px rgba(124,58,237,0.28);
}
.hero h1 { color: white; font-size: 32px; font-weight: 800; }
.hero p { color: #fdf4ff; font-size: 16px; }

.metric-card, .module-card {
    padding: 22px; border-radius: 20px; color: white; margin-bottom: 15px;
    box-shadow: 0 10px 24px rgba(30,27,75,0.18); transition: transform .2s;
}
.metric-card:hover, .module-card:hover { transform: translateY(-4px); }
.module-card { min-height: 200px; }
.metric-title, .metric-value, .module-card h3, .module-card p { color: white; }
.metric-title { font-size: 14px; }
.metric-value { font-size: 28px; font-weight: 800; }
.module-card h3 { font-size: 18px; }
.module-card p { font-size: 14px; }
.g1 { background: linear-gradient(135deg, #4338ca, #7c3aed); }
.g2 { background: linear-gradient(135deg, #be185d, #e11d48); }
.g3 { background: linear-gradient(135deg, #0369a1, #0f766e); }
.g4 { background: linear-gradient(135deg, #c2410c, #b45309); }
.g5 { background: linear-gradient(135deg, #15803d, #0f766e); }
.g6 { background: linear-gradient(135deg, #7e22ce, #be185d); }

.section-title { color: #4c1d95; font-size: 24px; font-weight: 800; margin: 20px 0 15px; }

.stButton button, .stDownloadButton button, .stFormSubmitButton button {
    background: linear-gradient(90deg, #4f46e5, #db2777);
    color: white; border: none; border-radius: 12px; font-weight: 600;
}
.stButton button:hover, .stDownloadButton button:hover, .stFormSubmitButton button:hover {
    color: white; filter: brightness(1.1);
}

[data-testid="stForm"], [data-testid="stMetric"] {
    background: white; border: 1px solid #e9d5ff; border-radius: 20px; padding: 18px;
    box-shadow: 0 8px 22px rgba(124,58,237,0.10);
}
[data-testid="stChatMessage"] {
    background: white; border-radius: 18px; padding: 14px 18px;
    border-left: 6px solid #9333ea; box-shadow: 0 6px 16px rgba(30,27,75,0.08);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: #fdf2f8; border-left-color: #db2777;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# LOGIN PAGE
# --------------------------------------------------

if not st.session_state.get("logged_in"):
    _, login_box, _ = st.columns([1, 2, 1])

    with login_box:
        st.markdown("""
        <div class="hero" style="text-align:center">
            <h1>🎓 NIELIT EduPilot AI</h1>
            <p>Trainer Login</p>
        </div>
        """, unsafe_allow_html=True)

        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log in")

        if submitted:
            users = st.secrets["users"]
            saved = users.get(username)

            if saved is not None and hmac.compare_digest(
                password.encode(), str(saved).encode()
            ):
                st.session_state.logged_in = True
                st.session_state.username = username
                st.rerun()
            else:
                time.sleep(2)
                st.error("Wrong username or password.")

    st.stop()

if st.sidebar.button("Log out"):
    st.session_state.clear()
    st.rerun()



# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

with st.sidebar:

    st.markdown("# 🎓 EduPilot AI")
    st.caption("NIELIT Intelligent Training Assistant")

    st.divider()

    module = st.radio(
        "MAIN NAVIGATION",
        [
            "🏠 Dashboard",
            "🤖 AI Teaching Assistant",
            "📝 Question Paper Generator",
            "📚 Course Knowledge Base",
            "📊 Student Analytics",
            "📅 Training Planner",
            "📄 Academic Reports",
            "🧠 AI Command Center"
        ]
    )

    st.divider()

    st.markdown("### 🤖 AI Agent Architecture")

    st.markdown("""
    🔹 Supervisor Agent

    🔹 Training Content Agent

    🔹 Assessment Agent

    🔹 Knowledge Retrieval Agent

    🔹 Student Performance Agent

    🔹 Training Planner Agent

    🔹 Academic Reporting Agent
    """)

    st.divider()

    st.caption("NIELIT EduPilot AI | Prototype")


# --------------------------------------------------
# COMMON HERO FUNCTION
# --------------------------------------------------

def show_hero(title, subtitle):

    st.markdown(f"""
    <div class="hero">
        <h1>{title}</h1>
        <p>{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

if module == "🏠 Dashboard":

    show_hero(
        "NIELIT EduPilot AI",
        "Multi-Agent Intelligent Training, Assessment & Academic Productivity Assistant"
    )

    st.markdown(
        '<div class="section-title">Welcome to EduPilot AI</div>',
        unsafe_allow_html=True
    )

    st.write("""
    NIELIT EduPilot AI is an intelligent academic productivity platform
    designed to assist trainers in lecture preparation, assessment generation,
    student performance analysis, course knowledge retrieval and academic reporting.
    """)

    # METRICS

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown("""
        <div class="metric-card g1">
            <div class="metric-title">Planned AI Agents</div>
            <div class="metric-value">07</div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="metric-card g2">
            <div class="metric-title">Main Modules</div>
            <div class="metric-value">07</div>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown("""
        <div class="metric-card g3">
            <div class="metric-title">AI Engine</div>
            <div class="metric-value">Gemini</div>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        st.markdown("""
        <div class="metric-card g4">
            <div class="metric-title">Platform</div>
            <div class="metric-value">AI Based</div>
        </div>
        """, unsafe_allow_html=True)

    # MODULE CARDS

    st.markdown(
        '<div class="section-title">Platform Modules</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        <div class="module-card g1">
            <h3>🤖 AI Teaching Assistant</h3>
            <p>Generate lecture notes, explanations, examples and teaching material.</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="module-card g2">
            <h3>📝 Question Paper Generator</h3>
            <p>Create MCQs, descriptive questions and answer keys.</p>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown("""
        <div class="module-card g3">
            <h3>📚 Course Knowledge Base</h3>
            <p>Search course documents and retrieve relevant academic information.</p>
        </div>
        """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        <div class="module-card g4">
            <h3>📊 Student Analytics</h3>
            <p>Analyse student performance and identify weak areas.</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="module-card g5">
            <h3>📅 Training Planner</h3>
            <p>Prepare training schedules and lesson plans.</p>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown("""
        <div class="module-card g6">
            <h3>📄 Academic Reports</h3>
            <p>Generate academic summaries and training reports.</p>
        </div>
        """, unsafe_allow_html=True)

    st.info(
        "EduPilot AI aims to reduce repetitive academic work "
        "and improve trainer productivity."
    )


# --------------------------------------------------
# AI TEACHING ASSISTANT
# --------------------------------------------------

elif module == "🤖 AI Teaching Assistant":

    show_hero(
        "AI Teaching Assistant",
        "Your intelligent assistant for classroom teaching and lecture preparation."
    )

    st.markdown("### Generate Teaching Material")

    col1, col2 = st.columns(2)

    with col1:

        course = st.selectbox(
            "Select Course",
            ["CCC", "O Level", "A Level", "B.Tech", "Other"]
        )

        topic = st.text_input(
            "Enter Topic",
            placeholder="Example: Cloud Computing"
        )

        level = st.selectbox(
            "Student Level",
            ["Beginner", "Intermediate", "Advanced"]
        )

    with col2:

        content_type = st.selectbox(
            "Content Type",
            [
                "Detailed Lecture Notes",
                "Simple Explanation",
                "Practical Examples",
                "Advantages and Disadvantages",
                "Revision Notes",
                "Classroom Teaching Script"
            ]
        )

        language = st.selectbox(
            "Language",
            ["Simple English", "Hinglish", "Hindi"]
        )

    duration_minutes = st.number_input(
        "Lecture Duration (minutes)",
        min_value=15,
        max_value=240,
        value=60,
        step=15
    )

    additional = st.text_area(
        "Additional Instructions",
        placeholder="Enter any additional requirements..."
    )

    if st.button("✨ Generate Teaching Material", use_container_width=True):

        if topic.strip():

            prompt = f"""
You are an experienced NIELIT computer science trainer.

Prepare detailed teaching material.

Course: {course}
Topic: {topic}
Student Level: {level}
Content Type: {content_type}
Language: {language}
Lecture Duration: {duration_minutes} minutes

Additional Instructions:
{additional}

Requirements:
1. Explain concepts step by step.
2. Use simple student-friendly language.
3. Include practical examples.
4. Include real-life applications.
5. Use headings and subheadings.
6. Include important points for examination.
7. Include a short revision section.
8. Avoid unnecessarily complicated language.
9. Match the amount of material to the lecture duration.
10. Begin with a time plan showing minutes for each section, adding up to
    exactly {duration_minutes} minutes.
"""

            with st.spinner("Generating teaching material..."):

                answer = generate_response(prompt)

            st.session_state["lecture"] = answer
            st.session_state["lecture_info"] = (topic, f"{course} | {level}", language)
            st.session_state.pop("lecture_ppt", None)

        else:
            st.warning("Please enter a topic.")

    if "lecture" in st.session_state:

        st.markdown("### 📖 Generated Teaching Material")

        st.markdown(st.session_state["lecture"])

        st.download_button(
            "⬇️ Download Lecture Notes (PDF)",
            data=make_pdf("Lecture Notes", st.session_state["lecture"]),
            file_name="lecture_notes.pdf",
            mime="application/pdf",
            use_container_width=True
        )

        slide_count = st.number_input(
            "Number of slides in PowerPoint",
            min_value=5,
            max_value=30,
            value=15
        )

        if st.button("📊 Create PowerPoint", use_container_width=True):

            ppt_topic, ppt_subtitle, ppt_language = st.session_state["lecture_info"]

            try:
                with st.spinner("Creating slides and finding pictures..."):
                    slides = plan_slides(
                        ppt_topic, st.session_state["lecture"], ppt_language,
                        slide_count
                    )
                    st.session_state["lecture_ppt"] = build_pptx(
                        ppt_topic, ppt_subtitle, slides
                    )
            except Exception as error:
                st.error(f"PowerPoint Error: {error}. Please try again.")

        if "lecture_ppt" in st.session_state:

            st.download_button(
                "⬇️ Download PowerPoint",
                data=st.session_state["lecture_ppt"],
                file_name="lecture_slides.pptx",
                mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                use_container_width=True
            )


# --------------------------------------------------
# QUESTION PAPER GENERATOR
# --------------------------------------------------

elif module == "📝 Question Paper Generator":

    from core.knowledge_base import search_knowledge

    show_hero(
        "AI Question Paper Generator",
        "Generate examination-ready question papers using AI and NIELIT course documents."
    )

    st.markdown("### ⚙️ Question Paper Configuration")

    # Generation mode
    generation_mode = st.radio(
        "Select Question Generation Mode",
        [
            "AI General Mode",
            "PDF-Based Mode (RAG)"
        ],
        horizontal=True
    )

    if generation_mode == "PDF-Based Mode (RAG)":
        st.info(
            "Questions will be generated using relevant content "
            "retrieved from your uploaded course PDFs."
        )

    col1, col2 = st.columns(2)

    with col1:

        course = st.selectbox(
            "Course",
            ["CCC", "O Level", "A Level", "B.Tech"]
        )

        topic = st.text_input(
            "Enter Topic",
            placeholder="Example: CPU Scheduling, Linux Commands, Computer Networks"
        )

        difficulty = st.selectbox(
            "Difficulty",
            ["Easy", "Medium", "Hard", "Mixed"]
        )

    with col2:

        mcq = st.number_input(
            "Number of MCQs",
            min_value=0,
            max_value=100,
            value=5
        )

        multiple = st.number_input(
            "Multiple Select Questions",
            min_value=0,
            max_value=100,
            value=2
        )

        fill = st.number_input(
            "Fill in the Blanks",
            min_value=0,
            max_value=100,
            value=2
        )

        descriptive = st.number_input(
            "Descriptive Questions",
            min_value=0,
            max_value=100,
            value=3
        )

    answer_key = st.checkbox(
        "Include Answer Key with Explanations",
        value=True
    )

    if st.button(
        "🚀 Generate Question Paper",
        use_container_width=True
    ):

        if not topic.strip():

            st.warning("Please enter a topic.")

        elif mcq + multiple + fill + descriptive == 0:

            st.warning("Please select at least one question.")

        else:

            try:

                # --------------------------------
                # RETRIEVE COURSE PDF INFORMATION
                # --------------------------------

                context = ""
                sources = []

                if generation_mode == "PDF-Based Mode (RAG)":

                    api_key = st.secrets["GEMINI_API_KEY"]

                    with st.spinner("Searching your course PDFs..."):

                        results = search_knowledge(
                            f"{course}: {topic}",
                            api_key,
                            top_k=8
                        )

                    if not results:

                        st.warning(
                            "No matching content found. "
                            "Please upload and index relevant course PDFs first."
                        )

                        st.stop()

                    context = "\n\n".join([
                        f"""
Document: {item['filename']}
Page: {item['page']}

Content:
{item['content']}
"""
                        for item in results
                    ])

                    seen = set()

                    for item in results:

                        source = (
                            item["filename"],
                            item["page"]
                        )

                        if source not in seen:

                            sources.append(
                                f"{item['filename']} - Page {item['page']}"
                            )

                            seen.add(source)

                # --------------------------------
                # GENERATE QUESTION PAPER
                # --------------------------------

                if generation_mode == "PDF-Based Mode (RAG)":

                    source_instruction = f"""
Use ONLY the following retrieved course material
to create the questions.

COURSE MATERIAL:

{context}

IMPORTANT:
- Questions must be based on the supplied material.
- Do not introduce unrelated topics.
- Do not invent facts or answers.
- Use the source material accurately.
"""

                else:

                    source_instruction = """
Use your subject knowledge to create accurate,
relevant examination questions.
"""

                prompt = f"""
You are an experienced NIELIT examination paper setter.

Create a professional examination question paper.

COURSE: {course}
TOPIC: {topic}
DIFFICULTY: {difficulty}

QUESTION DISTRIBUTION:

MCQs: {mcq}
Multiple Select Questions: {multiple}
Fill in the Blanks: {fill}
Descriptive Questions: {descriptive}

{source_instruction}

QUESTION PAPER INSTRUCTIONS:

1. Generate exactly the requested number of questions.
2. Number all questions properly.
3. MCQs must have four options: A, B, C and D.
4. Clearly identify multiple-select questions.
5. Fill-in-the-blank questions must have clear blanks.
6. Descriptive questions must include suitable marks.
7. Maintain the selected difficulty level.
8. Avoid duplicate or repeated questions.
9. Use simple, clear examination language.
10. Format the paper with proper headings.

ANSWER KEY:
{answer_key}

If an answer key is requested:
- Provide correct answers for all questions.
- Explain answers briefly.
- For multiple-select questions, identify all correct options.

For PDF-Based Mode:
- Keep questions strictly relevant to the retrieved course material.
- Include a source reference for each question wherever possible.

OUTPUT FORMAT:

1. Examination Details
2. Section A - MCQs
3. Section B - Multiple Select Questions
4. Section C - Fill in the Blanks
5. Section D - Descriptive Questions
6. Answer Key and Explanations (if requested)
7. Source References (for PDF-Based Mode)
"""

                with st.spinner("EduPilot AI is preparing your question paper..."):

                    paper = generate_response(prompt)

                st.session_state["question_paper"] = paper
                st.session_state["question_paper_sources"] = sources
                st.session_state["question_paper_mode"] = generation_mode

            except Exception as error:

                st.error(
                    f"Question Paper Generation Error: {error}"
                )

    # --------------------------------
    # DISPLAY GENERATED QUESTION PAPER
    # --------------------------------

    if "question_paper" in st.session_state:

        st.divider()

        st.markdown("### 📑 Generated Question Paper")

        st.markdown(
            st.session_state["question_paper"]
        )

        if st.session_state.get("question_paper_sources"):

            st.markdown("### 📚 Retrieved Course Sources")

            for source in st.session_state["question_paper_sources"]:

                st.write(f"📄 {source}")

        st.download_button(
            "⬇️ Download Question Paper (PDF)",
            data=make_pdf("Question Paper", st.session_state["question_paper"]),
            file_name="NIELIT_Question_Paper.pdf",
            mime="application/pdf",
            use_container_width=True
        )

# --------------------------------------------------
# COURSE KNOWLEDGE BASE
# --------------------------------------------------

elif module == "📚 Course Knowledge Base":

    from core.knowledge_base import index_pdf, search_knowledge

    show_hero(
        "Course Knowledge Base",
        "Upload NIELIT course PDFs and ask questions directly from your documents."
    )

    st.markdown("### 📥 Upload Course Documents")

    api_key = st.secrets["GEMINI_API_KEY"]

    uploaded_files = st.file_uploader(
        "Select your course PDF files",
        type=["pdf"],
        accept_multiple_files=True
    )

    if st.button(
        "🚀 Upload and Index Documents",
        use_container_width=True
    ):

        if uploaded_files:

            progress = st.progress(0)

            for i, pdf in enumerate(uploaded_files):

                try:
                    with st.spinner(f"Indexing {pdf.name}..."):

                        chunks = index_pdf(
                            pdf.getvalue(),
                            pdf.name,
                            api_key
                        )

                    st.success(
                        f"Successfully indexed {pdf.name} "
                        f"({chunks} text chunks)"
                    )

                except Exception as error:
                    st.error(
                        f"Error processing {pdf.name}: {error}"
                    )

                progress.progress(
                    (i + 1) / len(uploaded_files)
                )

            st.success("Document indexing process completed.")

        else:
            st.warning("Please upload at least one PDF.")

    st.divider()

    st.markdown("### 🔍 Ask Your Course Documents")

    question = st.text_area(
        "Enter your question",
        placeholder="Example: Explain the instruction cycle in detail."
    )

    if st.button(
        "🤖 Ask EduPilot AI",
        use_container_width=True
    ):

        if question.strip():

            try:
                with st.spinner("Searching your course documents..."):

                    results = search_knowledge(
                        question,
                        api_key,
                        top_k=5
                    )

                if results:

                    context = "\n\n".join([
                        f"""
Document: {item['filename']}
Page: {item['page']}
Content: {item['content']}
"""
                        for item in results
                    ])

                    prompt = f"""
You are NIELIT EduPilot AI, an academic course assistant.

Answer the question using the following retrieved course material.

QUESTION:
{question}

COURSE DOCUMENT CONTENT:
{context}

INSTRUCTIONS:
1. Explain in simple student-friendly language.
2. Use headings and bullet points.
3. Give examples wherever useful.
4. Do not invent information.
5. If the answer is not available in the documents, say so.
6. Mention the source PDF and page numbers.
"""

                    with st.spinner("Generating your answer..."):

                        answer = generate_response(prompt)

                    st.markdown("### 💡 EduPilot AI Answer")

                    st.markdown(answer)

                    st.markdown("### 📚 Sources Used")

                    seen = set()

                    for item in results:

                        source = (
                            item["filename"],
                            item["page"]
                        )

                        if source not in seen:

                            st.write(
                                f"📄 {item['filename']} — "
                                f"Page {item['page']}"
                            )

                            seen.add(source)

                    st.download_button(
                        "⬇️ Download Answer (PDF)",
                        data=make_pdf("Course Answer", answer),
                        file_name="course_answer.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )

                else:
                    st.warning(
                        "No matching content found. "
                        "Please upload and index a course PDF first."
                    )

            except Exception as error:
                st.error(f"Knowledge Base Error: {error}")

        else:
            st.warning("Please enter a question.")


# --------------------------------------------------
# STUDENT ANALYTICS
# --------------------------------------------------

# --------------------------------------------------
# STUDENT PERFORMANCE ANALYTICS
# --------------------------------------------------

elif module == "📊 Student Analytics":

    import pandas as pd

    show_hero(
        "Student Performance Analytics",
        "Analyse student results, identify weak areas and generate AI-powered academic insights."
    )

    st.markdown("### 📤 Upload Student Result Sheet")

    uploaded_result = st.file_uploader(
        "Upload student marksheet",
        type=["csv", "xlsx"]
    )

    if uploaded_result:

        try:

            if uploaded_result.name.endswith(".csv"):
                df = pd.read_csv(uploaded_result)
            else:
                df = pd.read_excel(uploaded_result)

            st.success("Student result sheet uploaded successfully!")

            st.markdown("### 📋 Uploaded Data Preview")
            st.dataframe(df, use_container_width=True)

            st.markdown("### ⚙️ Configure Analysis")

            col1, col2 = st.columns(2)

            with col1:

                name_column = st.selectbox(
                    "Select Student Name Column",
                    df.columns
                )

                marks_column = st.selectbox(
                    "Select Marks Column",
                    df.columns
                )

            with col2:

                roll_options = ["Not Available"] + list(df.columns)

                roll_column = st.selectbox(
                    "Select Roll Number Column",
                    roll_options
                )

                pass_marks = st.number_input(
                    "Passing Marks",
                    min_value=0.0,
                    value=40.0
                )

            if st.button(
                "📊 Analyse Student Performance",
                use_container_width=True
            ):

                try:

                    analysis_df = df.copy()

                    analysis_df[marks_column] = pd.to_numeric(
                        analysis_df[marks_column],
                        errors="coerce"
                    )

                    analysis_df = analysis_df.dropna(
                        subset=[marks_column]
                    )

                    if analysis_df.empty:
                        st.error("No valid numerical marks found.")
                        st.stop()

                    if (
                        analysis_df[marks_column] < 0
                    ).any():
                        st.error("Marks cannot be negative.")
                        st.stop()

                    analysis_df["Result"] = analysis_df[
                        marks_column
                    ].apply(
                        lambda x: "Pass" if x >= pass_marks else "Needs Improvement"
                    )

                    # Student performance metrics

                    total_students = len(analysis_df)

                    average_marks = analysis_df[
                        marks_column
                    ].mean()

                    highest_marks = analysis_df[
                        marks_column
                    ].max()

                    lowest_marks = analysis_df[
                        marks_column
                    ].min()

                    pass_count = (
                        analysis_df["Result"] == "Pass"
                    ).sum()

                    fail_count = total_students - pass_count

                    pass_percentage = (
                        pass_count / total_students
                    ) * 100

                    st.session_state["student_analysis"] = {
                        "data": analysis_df,
                        "name_column": name_column,
                        "marks_column": marks_column,
                        "roll_column": roll_column,
                        "total": total_students,
                        "average": average_marks,
                        "highest": highest_marks,
                        "lowest": lowest_marks,
                        "pass_count": pass_count,
                        "fail_count": fail_count,
                        "pass_percentage": pass_percentage
                    }

                except Exception as error:
                    st.error(f"Analysis Error: {error}")

            # Display saved analysis

            if "student_analysis" in st.session_state:

                result = st.session_state["student_analysis"]

                analysis_df = result["data"]

                st.divider()

                st.markdown("### 📈 Performance Overview")

                m1, m2, m3, m4 = st.columns(4)

                m1.metric(
                    "Total Students",
                    result["total"]
                )

                m2.metric(
                    "Average Marks",
                    f"{result['average']:.2f}"
                )

                m3.metric(
                    "Highest Marks",
                    f"{result['highest']:.2f}"
                )

                m4.metric(
                    "Lowest Marks",
                    f"{result['lowest']:.2f}"
                )

                m5, m6 = st.columns(2)

                m5.metric(
                    "Pass Percentage",
                    f"{result['pass_percentage']:.1f}%"
                )

                m6.metric(
                    "Students Needing Improvement",
                    result["fail_count"]
                )

                # Charts

                st.markdown("### 📊 Visual Performance Analysis")

                chart1, chart2 = st.columns(2)

                with chart1:

                    st.markdown("**Pass vs Needs Improvement**")

                    st.bar_chart(
                        pd.DataFrame({
                            "Students": [
                                result["pass_count"],
                                result["fail_count"]
                            ]
                        }, index=["Pass", "Needs Improvement"])
                    )

                with chart2:

                    st.markdown("**Student Marks Distribution**")

                    marks_distribution = analysis_df[
                        result["marks_column"]
                    ].value_counts().sort_index()

                    st.line_chart(marks_distribution)

                # Student-wise results

                st.markdown("### 👨‍🎓 Student-wise Performance")

                display_columns = [
                    result["name_column"],
                    result["marks_column"],
                    "Result"
                ]

                if result["roll_column"] != "Not Available":
                    display_columns.insert(
                        1,
                        result["roll_column"]
                    )

                st.dataframe(
                    analysis_df[display_columns],
                    use_container_width=True
                )

                # Weak students

                st.markdown("### ⚠️ Students Needing Improvement")

                weak_students = analysis_df[
                    analysis_df["Result"] == "Needs Improvement"
                ]

                if not weak_students.empty:

                    st.dataframe(
                        weak_students[display_columns],
                        use_container_width=True
                    )

                else:

                    st.success(
                        "All students have achieved the passing marks!"
                    )

                # AI insights

                st.divider()

                st.markdown("### 🤖 AI-Powered Performance Insights")

                if st.button(
                    "Generate AI Performance Report",
                    use_container_width=True
                ):

                    summary = f"""
Student Performance Report

Total Students: {result['total']}
Average Marks: {result['average']:.2f}
Highest Marks: {result['highest']:.2f}
Lowest Marks: {result['lowest']:.2f}
Pass Percentage: {result['pass_percentage']:.2f}%
Students Passed: {result['pass_count']}
Students Needing Improvement: {result['fail_count']}

Student Results:

{analysis_df[display_columns].to_string(index=False)}
"""

                    prompt = f"""
You are an experienced academic performance analyst
working with NIELIT trainers.

Analyse the following student performance data.

{summary}

Prepare a professional academic report containing:

1. Overall batch performance.
2. Important observations.
3. Identification of students needing improvement.
4. Possible reasons for poor performance, clearly
   labelled as observations or hypotheses.
5. Suggested remedial teaching activities.
6. Recommended revision topics.
7. Recommendations for the trainer.
8. A short conclusion.

Use simple professional language.
Do not invent student information or marks.
Do not change official student records.
"""

                    try:

                        with st.spinner(
                            "AI is analysing student performance..."
                        ):

                            ai_report = generate_response(prompt)

                        st.session_state[
                            "student_ai_report"
                        ] = ai_report

                    except Exception as error:

                        st.error(
                            f"AI Report Error: {error}"
                        )

                if "student_ai_report" in st.session_state:

                    st.markdown(
                        st.session_state["student_ai_report"]
                    )

                    st.download_button(
                        "⬇️ Download AI Report (PDF)",
                        data=make_pdf("Student Performance Report", st.session_state["student_ai_report"]),
                        file_name="Student_Performance_Report.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )

                # Excel download

                st.markdown("### 📥 Download Analysis")

                excel_data = analysis_df.to_csv(
                    index=False
                ).encode("utf-8")

                st.download_button(
                    "⬇️ Download Student Analysis CSV",
                    data=excel_data,
                    file_name="Student_Performance_Analysis.csv",
                    mime="text/csv",
                    use_container_width=True
                )

        except Exception as error:

            st.error(
                f"Unable to read the uploaded file: {error}"
            )

    else:

        st.info(
            "Upload a student result sheet to begin performance analysis."
        )

# --------------------------------------------------
# TRAINING PLANNER
# --------------------------------------------------


elif module == "📅 Training Planner":

    import pandas as pd
    from datetime import date, timedelta

    show_hero(
        "AI Training Planner",
        "Create intelligent training schedules, lesson plans and syllabus completion plans."
    )

    st.markdown("### ⚙️ Training Configuration")

    col1, col2 = st.columns(2)

    with col1:

        course = st.selectbox(
            "Select Course",
            ["CCC", "O Level", "A Level", "B.Tech", "Other"],
            key="planner_course"
        )

        batch = st.text_input(
            "Batch Name",
            placeholder="Example: DIA-82"
        )

        trainer = st.text_input(
            "Trainer Name",
            placeholder="Enter trainer name"
        )

        start_date = st.date_input(
            "Training Start Date",
            value=date.today()
        )

    with col2:

        duration = st.number_input(
            "Training Duration (Days)",
            min_value=1,
            max_value=365,
            value=7
        )

        hours = st.number_input(
            "Daily Training Hours",
            min_value=1,
            max_value=10,
            value=4
        )

        mode = st.selectbox(
            "Training Mode",
            ["Classroom", "Online", "Hybrid"]
        )

        plan_type = st.selectbox(
            "Plan Type",
            [
                "Daily Lesson Plan",
                "Weekly Training Schedule",
                "Complete Training Plan"
            ]
        )

    st.divider()

    st.markdown("### 📚 Syllabus Details")

    syllabus = st.text_area(
        "Enter syllabus topics",
        placeholder="""Example:
1. Introduction to Python
2. Variables and Data Types
3. Conditional Statements
4. Loops
5. Functions
6. Lists and Tuples
7. File Handling
8. Practical Exercises""",
        height=180
    )

    st.markdown("### 🎯 Additional Instructions")

    additional = st.text_area(
        "Special requirements (optional)",
        placeholder="Example: Include practical sessions, weekly tests and revision activities."
    )

    if st.button(
        "🚀 Generate Training Plan",
        use_container_width=True
    ):

        if not syllabus.strip():

            st.warning("Please enter syllabus topics.")

        else:

            prompt = f"""
You are an expert NIELIT academic training planner.

Prepare a professional training plan.

COURSE: {course}
BATCH: {batch}
TRAINER: {trainer}
START DATE: {start_date}
DURATION: {duration} days
DAILY HOURS: {hours}
TRAINING MODE: {mode}
PLAN TYPE: {plan_type}

SYLLABUS:
{syllabus}

ADDITIONAL REQUIREMENTS:
{additional}

Create the plan with the following sections:

1. Training Overview
2. Training Objectives
3. Day-wise or Week-wise Schedule
4. Topic Distribution
5. Practical and Hands-on Activities
6. Teaching Methods
7. Learning Outcomes
8. Assessment and Evaluation Plan
9. Revision Sessions
10. Trainer Recommendations

IMPORTANT INSTRUCTIONS:

- Distribute topics realistically.
- Respect the total training duration.
- Include practical activities wherever relevant.
- Include revision and assessment sessions.
- Mention estimated time for each activity.
- Use simple professional language.
- Avoid unnecessary repetition.
- Format the result using tables and headings.
- Do not invent official NIELIT rules or course requirements.
"""

            try:

                with st.spinner(
                    "EduPilot AI is preparing your training plan..."
                ):

                    training_plan = generate_response(prompt)

                st.session_state["training_plan"] = training_plan

                st.success("Training plan generated successfully!")

            except Exception as error:

                st.error(
                    f"Training Planner Error: {error}"
                )

    # ----------------------------------
    # DISPLAY GENERATED TRAINING PLAN
    # ----------------------------------

    if "training_plan" in st.session_state:

        st.divider()

        st.markdown("### 📋 Generated Training Plan")

        st.markdown(
            st.session_state["training_plan"]
        )

        st.download_button(
            "⬇️ Download Training Plan (PDF)",
            data=make_pdf("Training Plan", st.session_state["training_plan"]),
            file_name="NIELIT_Training_Plan.pdf",
            mime="application/pdf",
            use_container_width=True
        )

    # ----------------------------------
    # SYLLABUS COMPLETION TRACKER
    # ----------------------------------

    st.divider()

    st.markdown("### 📊 Syllabus Completion Tracker")

    st.caption(
        "Track completed and pending topics for your training batch."
    )

    syllabus_topics = st.text_area(
        "Enter topics (one topic per line)",
        placeholder="Python Basics\nVariables\nLoops\nFunctions\nFile Handling",
        key="tracker_topics"
    )

    if st.button(
        "Create Syllabus Tracker",
        use_container_width=True
    ):

        topics = [
            topic.strip()
            for topic in syllabus_topics.splitlines()
            if topic.strip()
        ]

        if topics:

            st.session_state["syllabus_tracker"] = {
                topic: False for topic in topics
            }

        else:

            st.warning("Please enter at least one topic.")

    if "syllabus_tracker" in st.session_state:

        st.markdown("#### Mark completed topics")

        tracker = st.session_state["syllabus_tracker"]

        for topic in list(tracker.keys()):

            tracker[topic] = st.checkbox(
                topic,
                value=tracker[topic],
                key=f"tracker_{topic}"
            )

        completed = sum(tracker.values())
        total = len(tracker)

        percentage = (
            completed / total * 100
            if total else 0
        )

        st.progress(percentage / 100)

        c1, c2, c3 = st.columns(3)

        c1.metric("Total Topics", total)
        c2.metric("Completed", completed)
        c3.metric("Remaining", total - completed)

        st.metric(
            "Syllabus Completion",
            f"{percentage:.1f}%"
        )

        if st.button("Download Syllabus Tracker"):

            tracker_df = pd.DataFrame([
                {
                    "Topic": topic,
                    "Status": (
                        "Completed" if status
                        else "Pending"
                    )
                }
                for topic, status in tracker.items()
            ])

            st.download_button(
                "⬇️ Download Tracker CSV",
                data=tracker_df.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name="Syllabus_Completion_Tracker.csv",
                mime="text/csv"
            )



# --------------------------------------------------
# ACADEMIC REPORTS
# --------------------------------------------------


elif module == "📄 Academic Reports":

    import io
    import pandas as pd
    from datetime import date
    from docx import Document

    show_hero(
        "Academic Reporting Assistant",
        "Generate professional academic, attendance and training reports using AI."
    )

    st.markdown("### ⚙️ Report Configuration")

    col1, col2 = st.columns(2)

    with col1:

        report_type = st.selectbox(
            "Select Report Type",
            [
                "Daily Training Report",
                "Weekly Academic Report",
                "Student Assessment Report",
                "Attendance Report",
                "General Academic Report"
            ]
        )

        course = st.selectbox(
            "Course",
            ["CCC", "O Level", "A Level", "B.Tech", "Other"],
            key="academic_report_course"
        )

        batch = st.text_input(
            "Batch Name",
            placeholder="Example: DIA-82"
        )

    with col2:

        trainer = st.text_input(
            "Trainer / Faculty Name",
            placeholder="Enter trainer name"
        )

        report_date = st.date_input(
            "Report Date",
            value=date.today()
        )

        institution = st.text_input(
            "Institution",
            value="NIELIT"
        )

    st.divider()

    st.markdown("### 📚 Training and Academic Details")

    topics = st.text_area(
        "Topics Covered",
        placeholder="Enter topics taught during the reporting period.",
        height=100
    )

    activities = st.text_area(
        "Activities and Practical Work",
        placeholder="Describe practical sessions, assignments, lab activities and classroom exercises.",
        height=100
    )

    observations = st.text_area(
        "Trainer Observations",
        placeholder="Enter important observations, achievements or challenges."
    )

    st.divider()

    st.markdown("### 👨‍🎓 Attendance and Assessment Details")

    col3, col4, col5 = st.columns(3)

    with col3:

        total_students = st.number_input(
            "Total Students",
            min_value=0,
            value=30
        )

    with col4:

        present_students = st.number_input(
            "Present Students",
            min_value=0,
            value=28
        )

    with col5:

        absent_students = max(
            0,
            total_students - present_students
        )

        st.metric(
            "Absent Students",
            absent_students
        )

    if present_students > total_students:
        st.warning(
            "Present students cannot exceed total students."
        )

    average_marks = st.number_input(
        "Average Assessment Marks (optional)",
        min_value=0.0,
        max_value=100.0,
        value=0.0
    )

    assessment_details = st.text_area(
        "Assessment Details",
        placeholder="Enter test name, marks, performance observations or assessment results."
    )

    st.divider()

    st.markdown("### 🔗 Include Existing EduPilot Data")

    include_training = st.checkbox(
        "Include previously generated Training Plan",
        value=False,
        disabled=not bool(
            st.session_state.get("training_plan")
        )
    )

    include_student = st.checkbox(
        "Include Student Performance Analysis",
        value=False,
        disabled=not bool(
            st.session_state.get("student_analysis")
        )
    )

    additional_instructions = st.text_area(
        "Additional Instructions (optional)",
        placeholder="Example: Highlight practical learning outcomes and pending syllabus topics."
    )
   # ---------------------------------------


    # GENERATE REPORT
    # ---------------------------------------

    if st.button(
        "🚀 Generate Academic Report",
        use_container_width=True
    ):

        if not batch.strip():

            st.warning("Please enter the batch name.")

        elif not trainer.strip():

            st.warning("Please enter the trainer name.")

        elif present_students > total_students:

            st.warning(
                "Present student count cannot exceed total students."
            )

        else:

            attendance_percentage = (
                present_students / total_students * 100
                if total_students > 0 else 0
            )

            existing_data = ""

            if include_training:

                existing_data += (
                    "\nPREVIOUS TRAINING PLAN:\n"
                    + st.session_state.get("training_plan", "")
                )

            if include_student:

                student_data = st.session_state.get(
                    "student_analysis", {}
                )

                if student_data:

                    existing_data += f"""

STUDENT PERFORMANCE SUMMARY:

Total Students: {student_data.get('total', 0)}
Average Marks: {student_data.get('average', 0):.2f}
Highest Marks: {student_data.get('highest', 0):.2f}
Lowest Marks: {student_data.get('lowest', 0):.2f}
Pass Percentage: {student_data.get('pass_percentage', 0):.2f}%
Students Needing Improvement: {student_data.get('fail_count', 0)}
"""

            prompt = f"""
You are an experienced academic reporting assistant
working with NIELIT trainers.

Prepare a professional academic report.

REPORT TYPE: {report_type}
INSTITUTION: {institution}
COURSE: {course}
BATCH: {batch}
TRAINER: {trainer}
REPORT DATE: {report_date}

TOPICS COVERED:
{topics}

PRACTICAL AND TRAINING ACTIVITIES:
{activities}

TRAINER OBSERVATIONS:
{observations}

ATTENDANCE INFORMATION:
Total Students: {total_students}
Present Students: {present_students}
Absent Students: {absent_students}
Attendance Percentage: {attendance_percentage:.2f}%

ASSESSMENT INFORMATION:
Average Marks: {average_marks}
Assessment Details: {assessment_details}

EXISTING EDUPILOT DATA:
{existing_data}

ADDITIONAL INSTRUCTIONS:
{additional_instructions}

REPORT STRUCTURE:

1. Report Title and Basic Information
2. Executive Summary
3. Training Activities and Topics Covered
4. Practical and Learning Activities
5. Attendance Summary
6. Assessment and Performance Analysis
7. Trainer Observations
8. Challenges and Areas for Improvement
9. Recommendations and Action Plan
10. Conclusion

IMPORTANT:
- Use professional academic language.
- Use clear headings and bullet points.
- Include numerical information accurately.
- Do not invent attendance or assessment information.
- Do not assume that missing information is available.
- Clearly distinguish observations from assumptions.
- Include only information relevant to the selected report.
- Do not claim this report is an officially approved NIELIT document.
"""

            try:

                with st.spinner(
                    "EduPilot AI is preparing your academic report..."
                ):

                    generated_report = generate_response(prompt)

                st.session_state["academic_report"] = generated_report
                st.session_state["academic_report_title"] = report_type

                st.success(
                    "Academic report generated successfully!"
                )

            except Exception as error:

                st.error(
                    f"Report Generation Error: {error}"
                )

    # ---------------------------------------
    # DISPLAY GENERATED REPORT
    # ---------------------------------------

    if "academic_report" in st.session_state:

        report_text = st.session_state["academic_report"]

        st.divider()

        st.markdown("### 📑 Generated Academic Report")

        st.markdown(report_text)

        # -----------------------------------
        # WORD DOCUMENT GENERATION
        # -----------------------------------

        word_buffer = io.BytesIO()

        document = Document()

        document.add_heading(
            "NIELIT Academic Report",
            level=0
        )

        document.add_paragraph(
            f"Report Type: {st.session_state['academic_report_title']}"
        )

        document.add_paragraph(
            f"Generated on: {date.today()}"
        )

        document.add_paragraph(
            "Generated using NIELIT EduPilot AI"
        )

        document.add_paragraph("")

        for line in report_text.splitlines():

            line = line.strip()

            if not line:
                continue

            if line.startswith("#"):
                document.add_heading(
                    line.lstrip("# ").strip(),
                    level=2
                )

            elif line.startswith("- ") or line.startswith("* "):
                document.add_paragraph(
                    line[2:],
                    style="List Bullet"
                )

            else:
                document.add_paragraph(line)

        document.save(word_buffer)

        word_buffer.seek(0)

        st.download_button(
            "📘 Download Word Report",
            data=word_buffer.getvalue(),
            file_name="NIELIT_Academic_Report.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=True
        )

        st.download_button(
            "📕 Download PDF Report",
            data=make_pdf("NIELIT Academic Report", report_text),
            file_name="NIELIT_Academic_Report.pdf",
            mime="application/pdf",
            use_container_width=True
        )

elif module == "🧠 AI Command Center":

    from agents.supervisor import run_supervisor
    from core.conversation_memory import (
        initialize_conversation_db,
        create_conversation,
        list_conversations,
        get_messages,
        add_message,
        rename_conversation,
        delete_conversation,
        search_conversations,
    )

    show_hero(
        "AI Command Center",
        "Your central AI assistant for NIELIT training and academic productivity."
    )

    # Initialize persistent storage and execution logs.
    initialize_conversation_db()
    if "agent_execution_logs" not in st.session_state:
        st.session_state["agent_execution_logs"] = []

    USER_ID = st.session_state["username"]

    # Create the first conversation the first time this module is opened.
    if "current_conversation_id" not in st.session_state:
        st.session_state["current_conversation_id"] = create_conversation(USER_ID)

    st.markdown("### 💬 Conversation Workspace")
    st.caption(
        "Conversations are saved in database/edupilot.db and remain available "
        "after restarting the Streamlit app."
    )

    conversations = list_conversations(USER_ID)
    conversation_ids = [item["id"] for item in conversations]
    current_id = st.session_state.get("current_conversation_id")

    # Recover gracefully if the selected conversation was deleted.
    if current_id not in conversation_ids:
        current_id = create_conversation(USER_ID)
        st.session_state["current_conversation_id"] = current_id
        conversations = list_conversations(USER_ID)
        conversation_ids = [item["id"] for item in conversations]

    top_new, top_search = st.columns([1, 2])
    with top_new:
        if st.button("➕ New Conversation", use_container_width=True):
            new_id = create_conversation(USER_ID)
            st.session_state["current_conversation_id"] = new_id
            st.session_state["conversation_selector"] = new_id
            st.rerun()

    with top_search:
        search_text = st.text_input(
            "Search conversation history",
            placeholder="Search titles or message content...",
            key="conversation_search_text"
        )

    if search_text.strip():
        visible_conversations = search_conversations(search_text, USER_ID)
        visible_ids = [item["id"] for item in visible_conversations]
        st.caption(f"Found {len(visible_conversations)} matching conversations.")
    else:
        visible_conversations = conversations
        visible_ids = conversation_ids

    if visible_ids:
        if current_id not in visible_ids:
            current_id = visible_ids[0]
            st.session_state["current_conversation_id"] = current_id
            st.session_state.pop("conversation_selector", None)

        if st.session_state.get("conversation_selector") not in visible_ids:
            st.session_state["conversation_selector"] = current_id

        selected_id = st.selectbox(
            "Open a saved conversation",
            options=visible_ids,
            index=visible_ids.index(current_id),
            format_func=lambda item_id: next(
                (f"{item['title']} · {item['message_count']} messages"
                 if "message_count" in item else item["title"]
                 for item in visible_conversations if item["id"] == item_id),
                f"Conversation {item_id}"
            ),
            key="conversation_selector"
        )
        if selected_id != st.session_state["current_conversation_id"]:
            st.session_state["current_conversation_id"] = selected_id
            st.rerun()

    current_id = st.session_state["current_conversation_id"]
    current_messages = get_messages(current_id)

    # Conversation management controls.
    with st.expander("⚙️ Manage current conversation"):
        current_title = next(
            (item["title"] for item in conversations if item["id"] == current_id),
            "New Conversation"
        )
        rename_value = st.text_input(
            "Conversation title",
            value=current_title,
            key=f"rename_conversation_{current_id}"
        )
        manage_col1, manage_col2 = st.columns(2)
        with manage_col1:
            if st.button("✏️ Rename", key=f"rename_btn_{current_id}", use_container_width=True):
                try:
                    rename_conversation(current_id, rename_value, USER_ID)
                    st.success("Conversation renamed.")
                    st.rerun()
                except ValueError as error:
                    st.warning(str(error))
        with manage_col2:
            if st.button("🗑️ Delete Conversation", key=f"delete_btn_{current_id}", use_container_width=True):
                delete_conversation(current_id, USER_ID)
                st.session_state.pop(f"rename_conversation_{current_id}", None)
                new_id = create_conversation(USER_ID)
                st.session_state["current_conversation_id"] = new_id
                st.session_state["conversation_selector"] = new_id
                st.rerun()

    st.divider()
    st.markdown("### Conversation")

    if not current_messages:
        st.info("This is a new conversation. Ask EduPilot AI your first question.")

    for message in current_messages[-30:]:
        with st.chat_message(message["role"]):
            if message.get("agent_name") and message["role"] == "assistant":
                st.caption(f"Specialist Agent: {message['agent_name']}")
            st.markdown(message["content"])
            if message["role"] == "assistant":
                st.download_button(
                    "⬇️ Download PDF",
                    data=make_pdf(message.get("agent_name") or "EduPilot AI", message["content"]),
                    file_name=f"edupilot_answer_{message['id']}.pdf",
                    mime="application/pdf",
                    key=f"pdf_{message['id']}"
                )

    with st.form("command_center_chat_form", clear_on_submit=True):
        user_request = st.text_area(
            "Enter your training-related request",
            placeholder=(
                "Example: Generate 20 MCQs on Python loops. "
                "You can follow up with 'Make them harder'."
            ),
            height=120,
            key="command_center_request"
        )
        run_agent_clicked = st.form_submit_button(
            "🚀 Run AI Agent",
            use_container_width=True
        )

    if run_agent_clicked:
        if not user_request.strip():
            st.warning("Please enter a request first.")
        else:
            start_time = time.time()
            timestamp = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

            # Read persisted history before saving the new request.
            previous_messages = get_messages(current_id)[-12:]
            conversation_context = "\n\n".join(
                ("User" if item["role"] == "user" else "EduPilot AI")
                + ": " + item["content"]
                for item in previous_messages
            )

            contextual_request = f"""
You are NIELIT EduPilot AI. Use the previous conversation to understand
follow-up requests, but route primarily according to the CURRENT USER REQUEST.

RECENT CONVERSATION:
{conversation_context if conversation_context else "No previous conversation."}

CURRENT USER REQUEST:
{user_request.strip()}

Instructions:
- Answer the current request.
- Use earlier messages when the current request refers to previous output.
- Do not repeat earlier answers unnecessarily.
- Do not invent information about NIELIT internal systems or records.
"""

            # Persist the user request before invoking the agent.
            add_message(current_id, "user", user_request.strip())

            with st.spinner("Supervisor is analysing your request..."):
                try:
                    result = run_supervisor(contextual_request)
                    execution_time = round(time.time() - start_time, 2)
                    agent_name = result["agent"].replace("_", " ").title()
                    response_text = result["response"]

                    add_message(
                        current_id,
                        "assistant",
                        response_text,
                        agent_name=agent_name
                    )

                    st.session_state["agent_execution_logs"].append({
                        "Timestamp": timestamp,
                        "Request": user_request.strip(),
                        "Agent": agent_name,
                        "Status": "Success",
                        "Execution Time (Seconds)": execution_time
                    })

                    st.success("Request processed and saved successfully!")
                    st.info(f"Selected Specialist Agent: {agent_name}")
                    st.metric("Execution Time", f"{execution_time} seconds")
                    st.rerun()

                except Exception as error:
                    execution_time = round(time.time() - start_time, 2)
                    st.error(f"Something went wrong: {error}")
                    st.session_state["agent_execution_logs"].append({
                        "Timestamp": timestamp,
                        "Request": user_request.strip(),
                        "Agent": "Not determined",
                        "Status": "Failed",
                        "Execution Time (Seconds)": execution_time
                    })

    # ---------------------------------------
    # AGENT EXECUTION HISTORY
    # ---------------------------------------

    st.divider()
    st.markdown("### 📋 Agent Execution History")
    logs = st.session_state["agent_execution_logs"]

    if logs:
        log_df = pd.DataFrame(logs)
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Requests", len(logs))
        with col2:
            st.metric("Successful", sum(1 for item in logs if item["Status"] == "Success"))
        with col3:
            st.metric("Failed", sum(1 for item in logs if item["Status"] == "Failed"))

        st.dataframe(log_df, use_container_width=True, hide_index=True)
        st.download_button(
            label="📥 Download Execution Logs (CSV)",
            data=log_df.to_csv(index=False).encode("utf-8"),
            file_name="EduPilot_Agent_Execution_Logs.csv",
            mime="text/csv",
            use_container_width=True
        )
        if st.button("🗑️ Clear Execution History"):
            st.session_state["agent_execution_logs"] = []
            st.rerun()
    else:
        st.info("No agent execution history available yet. Run your first AI request.")



# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.markdown("""
<div style="text-align:center; color:#64748b; padding:15px;">
    <b>NIELIT EduPilot AI</b><br>
    Multi-Agent Intelligent Training & Academic Productivity Assistant
</div>
""", unsafe_allow_html=True)
