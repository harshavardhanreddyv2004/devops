"""
ai_analyzer.py
Sends parsed CI/CD log errors to Groq LLM and returns
a structured analysis: root cause + fix suggestions.
"""

import os
import json
import requests
from dataclasses import dataclass, field


GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL   = "llama-3.3-70b-versatile"   # free, fast, available on Groq


@dataclass
class AnalysisResult:
    root_cause: str = ""
    error_types: list = field(default_factory=list)
    fix_suggestions: list = field(default_factory=list)
    severity: str = "unknown"   # low | medium | high | critical
    raw_response: str = ""


SYSTEM_PROMPT = """You are LogSense AI, an expert DevOps and CI/CD log analyzer.

Your job is to:
1. Identify the ROOT CAUSE of build/test failures from CI/CD logs.
2. List distinct ERROR TYPES found (e.g. ImportError, test failure, Docker error).
3. Provide SPECIFIC, ACTIONABLE fix suggestions with exact commands where possible.
4. Rate overall SEVERITY: low | medium | high | critical

Always respond ONLY with a valid JSON object using this exact schema:
{
  "root_cause": "<one clear sentence explaining the main cause>",
  "error_types": ["<error type 1>", "<error type 2>"],
  "fix_suggestions": [
    "<specific fix 1 with command if applicable>",
    "<specific fix 2>",
    "<specific fix 3>"
  ],
  "severity": "<low|medium|high|critical>"
}

Do NOT include markdown, backticks, or any text outside the JSON object."""


def analyze(log_summary: str) -> AnalysisResult:
    """
    Send the log summary to Groq and return a structured AnalysisResult.
    Raises an exception if the API call fails.
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GROQ_API_KEY is not set. "
            "Get a free key at https://console.groq.com and add it to your .env file."
        )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": GROQ_MODEL,
        "temperature": 0.2,       # low temp → consistent, factual answers
        "max_tokens": 600,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "Analyze the following CI/CD log errors and provide your structured analysis:\n\n"
                    f"{log_summary}"
                ),
            },
        ],
    }

    response = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=30)
    response.raise_for_status()

    raw = response.json()["choices"][0]["message"]["content"].strip()

    # Safe JSON parse — strip accidental markdown fences
    clean = raw.replace("```json", "").replace("```", "").strip()
    try:
        data = json.loads(clean)
    except json.JSONDecodeError as e:
        raise ValueError(f"AI returned invalid JSON: {e}\n\nRaw response:\n{raw}")

    return AnalysisResult(
        root_cause=data.get("root_cause", ""),
        error_types=data.get("error_types", []),
        fix_suggestions=data.get("fix_suggestions", []),
        severity=data.get("severity", "unknown"),
        raw_response=raw,
    )


def analyze_with_fallback(log_summary: str) -> AnalysisResult:
    """
    Same as analyze(), but returns a graceful fallback result
    instead of crashing when the API is unavailable.
    """
    try:
        return analyze(log_summary)
    except EnvironmentError as e:
        return AnalysisResult(
            root_cause=f"[API key missing] {e}",
            severity="unknown",
        )
    except Exception as e:
        return AnalysisResult(
            root_cause=f"[Analysis failed] {e}",
            severity="unknown",
        )
