from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import traceback
import sys
import os
import re
from io import StringIO

import google.generativeai as genai

app = FastAPI()

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# Models
# =========================

class CodeRequest(BaseModel):
    code: str


class CodeResponse(BaseModel):
    error: List[int]
    result: str

# =========================
# Tool Function
# =========================

def execute_python_code(code: str):

    old_stdout = sys.stdout
    old_stderr = sys.stderr

    sys.stdout = StringIO()
    sys.stderr = StringIO()

    try:
        exec(code)

        output = sys.stdout.getvalue()

        return {
            "success": True,
            "output": output
        }

    except Exception:
        output = traceback.format_exc()

        return {
            "success": False,
            "output": output
        }

    finally:
        sys.stdout = old_stdout
        sys.stderr = old_stderr

# =========================
# AI Analysis
# =========================

def analyze_error_with_ai(code: str, tb: str):

    try:

        api_key = os.environ.get("GEMINI_API_KEY")

        if not api_key:
            return []

        genai.configure(api_key=api_key)

        model = genai.GenerativeModel("gemini-1.5-flash")

        prompt = f"""
Analyze this Python code and traceback.

Identify the exact line number(s)
where the error occurred.

CODE:
{code}

TRACEBACK:
{tb}

Return only line numbers.
"""

        response = model.generate_content(prompt)

        lines = re.findall(r'\d+', response.text)

        return [int(x) for x in lines]

    except:
        return []

# =========================
# Endpoint
# =========================

@app.post("/code-interpreter", response_model=CodeResponse)
def code_interpreter(req: CodeRequest):

    execution = execute_python_code(req.code)

    if execution["success"]:
        return {
            "error": [],
            "result": execution["output"]
        }

    error_lines = analyze_error_with_ai(
        req.code,
        execution["output"]
    )

    return {
        "error": error_lines,
        "result": execution["output"]
    }

# =========================
# Root
# =========================

@app.get("/")
def root():
    return {"message": "running"}