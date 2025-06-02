import streamlit as st
import google.generativeai as genai
import os
import PyPDF2 as pdf
from dotenv import load_dotenv
import json

load_dotenv() ## load all our environment variables

genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# Gemini Pro Response
def get_gemini_repsonse(input):
    # Assigning the Model
    model=genai.GenerativeModel('gemini-1.5-flash')
    response=model.generate_content(input)
    return response.text

# Extract and concatenate text from all pages of the given PDF file
def input_pdf_text(uploaded_file):
    reader=pdf.PdfReader(uploaded_file)
    text=""
    # Iterate through all the pages
    for page in range(len(reader.pages)):
        page=reader.pages[page]
        # Extracting the text
        text+=str(page.extract_text())
    return text

#Prompt Template --> The Better the prompt better is the result
input_prompt="""
Hey Act Like a skilled or very experienced ATS(Application Tracking System) with a deep understanding of the tech field, software engineering, data science, data analysis and big data engineering. Your task is to evaluate the resume based on the given job description.
You must consider the job market is very competitive and you should provide the best assistance for improving the resumes. Assign the percentage Matching based on the Job description and the missing keywords with high accuracy.  
resume:{text}
description:{jd}

I want the response in one single string having the structure
{{"JD Match":"%","MissingKeywords:[]","Profile Summary":""}}
"""

## Creating the Streamlit App
st.title("Smart ATS")
st.text("Improve Your Resume ATS")
jd=st.text_area("Paste the Job Description")
uploaded_file=st.file_uploader("Upload Your Resume",type="pdf",help="Please uplaod the pdf")

submit = st.button("Submit")

if submit:
    if uploaded_file is not None:
        text = input_pdf_text(uploaded_file)
        prompt = input_prompt.format(text=text, jd=jd)
        response = get_gemini_repsonse(prompt)
        try:
            # Try parsing as JSON directly first
            try:
                # Remove code block markers if present
                cleaned = response.strip()
                if cleaned.startswith('```'):
                    cleaned = cleaned.strip('`')
                    # Remove possible language tag (e.g., ```json\n)
                    cleaned = '\n'.join(cleaned.split('\n')[1:])
                result = json.loads(cleaned)
            except Exception:
                # Fallback: replace single quotes and try again
                cleaned = response.replace("'", '"').strip()
                if cleaned.startswith('```'):
                    cleaned = cleaned.strip('`')
                    cleaned = '\n'.join(cleaned.split('\n')[1:])
                result = json.loads(cleaned)
            jd_match = result.get("JD Match", "N/A")
            missing = result.get("MissingKeywords", [])
            if isinstance(missing, str):
                try:
                    missing = json.loads(missing.replace("'", '"'))
                except:
                    missing = [missing]
            profile_summary = result.get("Profile Summary", "No summary provided.")
            # Format missing keywords as bullet list in HTML
            missing_html = '<ul>' + ''.join(f'<li>{kw}</li>' for kw in missing) + '</ul>' if missing else 'None'
            # Format profile summary with line breaks for readability
            profile_html = f'<div style="white-space:pre-line">{profile_summary}</div>'
            table_html = f'''
            <table style="width:100%; border-collapse: collapse;">
                <tr><th style="text-align:left; border-bottom:1px solid #ddd;">Metric</th><th style="text-align:left; border-bottom:1px solid #ddd;">Value</th></tr>
                <tr><td><b>JD Match</b></td><td>{jd_match}</td></tr>
                <tr><td><b>Missing Keywords</b></td><td>{missing_html}</td></tr>
                <tr><td><b>Profile Summary</b></td><td>{profile_html}</td></tr>
            </table>
            '''
            st.subheader("ATS Evaluation Results")
            st.markdown(table_html, unsafe_allow_html=True)
        except Exception as e:
            st.error("Could not parse ATS response. Raw response:")
            st.code(response)
