"""
app.py — LogSense AI Web Server
Run with: python app.py
Then open: http://localhost:5000
"""

from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from app.log_parser import parse_log_text
from app.ai_analyzer import analyze_with_fallback

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2MB max upload


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    log_text = ""

    # Accept either pasted text or file upload
    if "file" in request.files and request.files["file"].filename:
        file = request.files["file"]
        log_text = file.read().decode("utf-8", errors="replace")
    elif request.is_json:
        log_text = request.json.get("log_text", "")
    else:
        log_text = request.form.get("log_text", "")

    if not log_text.strip():
        return jsonify({"error": "No log content provided."}), 400

    # Parse
    parsed = parse_log_text(log_text)

    if parsed.error_count == 0 and parsed.fatal_count == 0:
        return jsonify({
            "clean": True,
            "stats": {
                "total_lines": parsed.total_lines,
                "error_count": 0,
                "fatal_count": 0,
                "failed_tests": [],
            },
        })

    # AI Analysis
    analysis = analyze_with_fallback(parsed.summary)

    return jsonify({
        "clean": False,
        "stats": {
            "total_lines":  parsed.total_lines,
            "error_count":  parsed.error_count,
            "fatal_count":  parsed.fatal_count,
            "failed_tests": parsed.failed_tests,
        },
        "analysis": {
            "severity":        analysis.severity,
            "root_cause":      analysis.root_cause,
            "error_types":     analysis.error_types,
            "fix_suggestions": analysis.fix_suggestions,
        },
        "errors": [
            {
                "line":      e.line_number,
                "timestamp": e.timestamp,
                "level":     e.level,
                "message":   e.message,
            }
            for e in parsed.error_entries
        ],
    })


if __name__ == "__main__":
    print("\n🧠 LogSense AI is running!")
    print("👉 Open your browser at: http://localhost:5000\n")
    app.run(debug=True, port=5000)
