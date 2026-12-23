
import pandas as pd

from typing import TypedDict, Literal

from langgraph.graph import StateGraph, END

from core.gemini_client import generate_response

import streamlit as st

from core.knowledge_base import search_knowledge


# =========================================
# 1. DEFINE SHARED AGENT STATE
# =========================================

class AgentState(TypedDict, total=False):
    user_request: str
    selected_agent: str
    response: str


# =========================================
# 2. SUPERVISOR AGENT
# =========================================

def supervisor_node(state: AgentState):

    request = state["user_request"]

    prompt = f"""
You are the Supervisor Agent of NIELIT EduPilot AI.

Read the trainer's request and select the most suitable
specialist agent.

Available agents:

1. training_content
   For lecture notes, explanations and teaching material.

2. assessment
   For MCQs, question papers, tests and answer keys.

3. knowledge_retrieval
   For questions about uploaded course PDFs.

4. student_analytics
   For student marks, results and performance.

5. training_planner
   For lesson plans and training schedules.

6. academic_reporting
   For academic reports and summaries.

TRAINER REQUEST:
{request}

Return ONLY one exact label:

training_content
assessment
knowledge_retrieval
student_analytics
training_planner
academic_reporting
"""

    classification = generate_response(prompt).strip().lower()

    available_agents = [
        "training_content",
        "assessment",
        "knowledge_retrieval",
        "student_analytics",
        "training_planner",
        "academic_reporting"
    ]

    selected = next(
        (
            agent for agent in available_agents
            if agent in classification
        ),
        "training_content"
    )

    return {
        "selected_agent": selected
    }


# =========================================
# 3. GENERIC SPECIALIST AGENT CREATOR
# =========================================

def create_specialist_agent(agent_name, role):

    def specialist_node(state: AgentState):

        request = state["user_request"]

        prompt = f"""
You are the {agent_name} of NIELIT EduPilot AI.

YOUR ROLE:
{role}

TRAINER REQUEST:
{request}

Provide a useful, structured and professional response.

Do not invent official NIELIT information.
Do not modify official academic records.
Clearly identify missing information.
"""

        answer = generate_response(prompt)

        return {
            "response": answer
        }

    return specialist_node


# =========================================
# 4. TRAINING CONTENT AGENT
# =========================================

def training_content_agent(state: AgentState):

    request = state["user_request"]

    try:

        prompt = f"""
You are the Training Content Agent of NIELIT EduPilot AI.

TRAINER REQUEST:
{request}

YOUR RESPONSIBILITIES:

1. Generate detailed lecture notes.
2. Explain technical concepts in simple language.
3. Provide practical examples.
4. Include Python, Linux and computer-related examples.
5. Suggest classroom demonstrations.
6. Generate assignments and revision questions.
7. Explain difficult topics step by step.
8. Include learning objectives and key takeaways.
9. Never invent official NIELIT syllabus information.

OUTPUT FORMAT:

1. Topic Introduction
2. Learning Objectives
3. Detailed Explanation
4. Practical Examples
5. Classroom Activities
6. Student Practice Questions
7. Summary and Key Takeaways

Use simple professional language suitable for classroom teaching.
"""

        answer = generate_response(prompt)

        return {
            "response": answer
        }

    except Exception as error:

        return {
            "response": f"Training Content Error: {error}"
        }


# =========================================
# 5. ASSESSMENT AGENT
# =========================================

def assessment_agent(state: AgentState):

    request = state["user_request"]

    try:

        results = search_knowledge(
            query=request,
            api_key=st.secrets["GEMINI_API_KEY"],
            top_k=5
        )

        context = ""

        if results:

            for index, item in enumerate(results, start=1):

                context += f"""
SOURCE {index}
PDF: {item['filename']}
PAGE: {item['page']}
CONTENT:
{item['content']}
"""

        else:

            context = """
No relevant indexed PDF material was found.
Use general subject knowledge and clearly identify
that the assessment is not PDF-based.
"""

        prompt = f"""
You are the Assessment Agent of NIELIT EduPilot AI.

TRAINER REQUEST:
{request}

AVAILABLE COURSE MATERIAL:
{context}

YOUR RESPONSIBILITIES:

1. Generate MCQs with four options.
2. Generate multiple-select questions when requested.
3. Generate fill-in-the-blanks.
4. Generate descriptive and practical questions.
5. Provide correct answers and explanations when requested.
6. Follow the requested difficulty level.
7. Use course PDF content when available.
8. Do not invent official NIELIT examination patterns.
9. Avoid duplicate or ambiguous questions.
10. Mention PDF filename and page references when relevant.

OUTPUT FORMAT:

1. Assessment Title
2. Course and Topic
3. Difficulty Level
4. Instructions
5. Questions
6. Answer Key
7. Explanations
8. Source References

Generate an organised classroom-ready assessment.
"""

        answer = generate_response(prompt)

        return {
            "response": answer
        }

    except Exception as error:

        return {
            "response": f"Assessment Agent Error: {error}"
        }


# =========================================
# 6. KNOWLEDGE RETRIEVAL AGENT
# =========================================

def knowledge_retrieval_agent(state: AgentState):

    request = state["user_request"]

    try:

        api_key = st.secrets["GEMINI_API_KEY"]

        results = search_knowledge(
            query=request,
            api_key=api_key,
            top_k=5
        )

        if not results:

            return {
                "response": (
                    "No relevant information was found in your "
                    "indexed course PDFs. Please upload and index "
                    "the required PDF first."
                )
            }

        context = ""

        for index, item in enumerate(results, start=1):

            context += f"""
SOURCE {index}
PDF: {item['filename']}
PAGE: {item['page']}
CONTENT:
{item['content']}
"""

        prompt = f"""
You are the Knowledge Retrieval Agent of NIELIT EduPilot AI.

Answer the trainer's question using ONLY the retrieved PDF content.

TRAINER QUESTION:
{request}

RETRIEVED COURSE MATERIAL:
{context}

INSTRUCTIONS:

1. Explain the answer in simple, clear language.
2. Organise the answer using headings and bullet points.
3. Do not invent information absent from the sources.
4. Mention PDF filenames and page numbers.
5. Clearly identify insufficient information.
"""

        answer = generate_response(prompt)

        return {
            "response": answer
        }

    except Exception as error:

        return {
            "response": f"Knowledge Retrieval Error: {error}"
        }


# =========================================
# 7. STUDENT ANALYTICS AGENT
# =========================================

def student_analytics_agent(state: AgentState):

    request = state["user_request"]

    try:

        analysis = st.session_state.get("student_analysis")

        if not analysis:

            return {
                "response": (
                    "No student analysis data found. "
                    "Please upload a CSV or Excel file and "
                    "complete Student Analytics first."
                )
            }

        df = analysis["data"]

        name_col = analysis["name_column"]
        marks_col = analysis["marks_column"]
        roll_col = analysis["roll_column"]

        columns = [name_col, marks_col]

        if roll_col and roll_col in df.columns:
            columns.append(roll_col)

        student_data = df[columns].copy()

        student_data[marks_col] = pd.to_numeric(
            student_data[marks_col],
            errors="coerce"
        )

        student_data = student_data.dropna(
            subset=[marks_col]
        )

        student_data = student_data.head(100)

        records = student_data.to_string(index=False)

        summary = f"""
TOTAL STUDENTS: {analysis['total']}
AVERAGE MARKS: {analysis['average']}
HIGHEST MARKS: {analysis['highest']}
LOWEST MARKS: {analysis['lowest']}
PASS COUNT: {analysis['pass_count']}
FAIL COUNT: {analysis['fail_count']}
PASS PERCENTAGE: {analysis['pass_percentage']}

STUDENT RECORDS:
{records}
"""

        prompt = f"""
You are the Student Performance Agent of NIELIT EduPilot AI.

TRAINER REQUEST:
{request}

ACTUAL STUDENT ANALYTICS DATA:
{summary}

YOUR TASK:

1. Analyse the supplied student performance data.
2. Identify students who need academic improvement.
3. Identify overall performance patterns.
4. Suggest remedial teaching activities.
5. Give practical recommendations to the trainer.
6. Never invent student marks or records.
7. Clearly mention that analysis is based on the supplied dataset.
8. Do not modify official student records.

Provide a structured and detailed response.
"""

        answer = generate_response(prompt)

        return {
            "response": answer
        }

    except Exception as error:

        return {
            "response": f"Student Analytics Error: {error}"
        }


# =========================================
# 8. TRAINING PLANNER AGENT
# =========================================

def training_planner_agent(state: AgentState):

    request = state["user_request"]

    try:

        existing_plan = st.session_state.get("training_plan")

        if existing_plan:

            context = f"""
EXISTING TRAINING PLAN:
{existing_plan}
"""

        else:

            context = """
No previously generated training plan is available.
Create a suitable plan using the trainer's requirements.
"""

        prompt = f"""
You are the Training Planner Agent of NIELIT EduPilot AI.

TRAINER REQUEST:
{request}

TRAINING CONTEXT:
{context}

YOUR RESPONSIBILITIES:

1. Create or improve training schedules.
2. Distribute syllabus topics across training days.
3. Suggest daily learning objectives.
4. Recommend practical exercises and assignments.
5. Include revision and assessment sessions.
6. Avoid unrealistic daily workloads.
7. Clearly identify assumptions where details are missing.

Provide a professional structured training plan.
"""

        answer = generate_response(prompt)

        return {
            "response": answer
        }

    except Exception as error:

        return {
            "response": f"Training Planner Error: {error}"
        }


# =========================================
# 9. ACADEMIC REPORTING AGENT
# =========================================

def academic_reporting_agent(state: AgentState):

    request = state["user_request"]

    try:

        existing_report = st.session_state.get("academic_report")

        report_title = st.session_state.get(
            "academic_report_title",
            "Academic Report"
        )

        if existing_report:

            context = f"""
EXISTING REPORT TITLE:
{report_title}

EXISTING REPORT CONTENT:
{existing_report}
"""

        else:

            context = """
No previously generated academic report is available.
Generate a new report using the trainer's request.
"""

        prompt = f"""
You are the Academic Reporting Agent of NIELIT EduPilot AI.

TRAINER REQUEST:
{request}

AVAILABLE REPORT CONTEXT:
{context}

YOUR RESPONSIBILITIES:

1. Generate structured academic and training reports.
2. Summarise training activities and achievements.
3. Organise attendance and assessment information.
4. Identify important observations.
5. Suggest practical improvements.
6. Never invent attendance figures or marks.
7. Clearly identify missing information.
8. Do not modify official student records.

Provide a professional report with headings and bullet points.
"""

        answer = generate_response(prompt)

        return {
            "response": answer
        }

    except Exception as error:

        return {
            "response": f"Academic Reporting Error: {error}"
        }


# =========================================
# 10. ROUTE REQUEST TO SPECIALIST
# =========================================

def route_to_agent(
    state: AgentState
) -> Literal[
    "training_content",
    "assessment",
    "knowledge_retrieval",
    "student_analytics",
    "training_planner",
    "academic_reporting"
]:

    return state["selected_agent"]


# =========================================
# 11. BUILD LANGGRAPH WORKFLOW
# =========================================

def build_agent_graph():

    workflow = StateGraph(AgentState)

    workflow.add_node("supervisor", supervisor_node)

    workflow.add_node("training_content", training_content_agent)

    workflow.add_node("assessment", assessment_agent)

    workflow.add_node("knowledge_retrieval", knowledge_retrieval_agent)

    workflow.add_node("student_analytics", student_analytics_agent)

    workflow.add_node("training_planner", training_planner_agent)

    workflow.add_node("academic_reporting", academic_reporting_agent)

    workflow.set_entry_point("supervisor")

    workflow.add_conditional_edges(
        "supervisor",
        route_to_agent,
        {
            "training_content": "training_content",
            "assessment": "assessment",
            "knowledge_retrieval": "knowledge_retrieval",
            "student_analytics": "student_analytics",
            "training_planner": "training_planner",
            "academic_reporting": "academic_reporting"
        }
    )

    workflow.add_edge("training_content", END)
    workflow.add_edge("assessment", END)
    workflow.add_edge("knowledge_retrieval", END)
    workflow.add_edge("student_analytics", END)
    workflow.add_edge("training_planner", END)
    workflow.add_edge("academic_reporting", END)

    return workflow.compile()


# =========================================
# 12. PUBLIC FUNCTION
# =========================================

def run_supervisor(user_request):

    graph = build_agent_graph()

    result = graph.invoke({
        "user_request": user_request
    })

    return {
        "agent": result["selected_agent"],
        "response": result["response"]
    }
