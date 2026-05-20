# 🧠 LogSense AI — Web App

AI-powered CI/CD log analyzer. Paste your logs, get instant root cause analysis and fix suggestions.

## 🚀 Quick Start (3 steps)

### 1. Install
```bash
pip install -r requirements.txt
```

### 2. Set up your free Groq API key
```bash
copy .env.example .env
```
Then open `.env` and paste your key from https://console.groq.com (free, no credit card).

### 3. Run
```bash
python app.py
```

Then open your browser at **http://localhost:5000** 🎉

## 📁 Structure
```
logsense-web/
├── app.py              ← Flask web server
├── app/
│   ├── log_parser.py   ← parses CI/CD logs
│   └── ai_analyzer.py  ← Groq AI integration
├── templates/
│   └── index.html      ← website frontend
├── requirements.txt
└── .env.example
```
