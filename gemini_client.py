
import streamlit as st
from google import genai


def generate_response(prompt):
    client = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"]
    )

    response = client.models.generate_content(
        model=st.secrets.get(
            "GEMINI_MODEL", "gemini-2.5-flash"
        ),
        contents=prompt
    )

    return response.text
