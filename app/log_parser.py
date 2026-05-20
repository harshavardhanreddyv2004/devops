"""
log_parser.py
Cleans raw CI/CD logs and extracts structured error information.
"""

import re
from dataclasses import dataclass, field
from typing import Optional


# Patterns that indicate a problem line
ERROR_KEYWORDS = [
    "ERROR", "FAILED", "FATAL", "Exception", "Traceback",
    "Error:", "error:", "failed", "exit code", "no such file",
    "ModuleNotFoundError", "ImportError", "AssertionError",
    "KeyError", "TypeError", "ValueError", "SyntaxError",
    "ConnectionError", "TimeoutError", "PermissionError"
]

# Pattern to detect timestamps like "2024-05-01 10:00:12"
TIMESTAMP_PATTERN = re.compile(
    r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})"
)

# Pattern to detect log level
LOG_LEVEL_PATTERN = re.compile(
    r"\b(INFO|DEBUG|WARNING|WARN|ERROR|FATAL|CRITICAL)\b"
)


@dataclass
class LogEntry:
    line_number: int
    raw: str
    timestamp: Optional[str] = None
    level: Optional[str] = None
    message: str = ""
    is_error: bool = False


@dataclass
class ParsedLog:
    total_lines: int = 0
    error_count: int = 0
    fatal_count: int = 0
    failed_tests: list = field(default_factory=list)
    error_entries: list = field(default_factory=list)
    summary: str = ""


def parse_line(line: str, line_number: int) -> LogEntry:
    """Parse a single log line into a structured LogEntry."""
    entry = LogEntry(line_number=line_number, raw=line.strip())

    # Extract timestamp
    ts_match = TIMESTAMP_PATTERN.search(line)
    if ts_match:
        entry.timestamp = ts_match.group(1)

    # Extract log level
    level_match = LOG_LEVEL_PATTERN.search(line)
    if level_match:
        entry.level = level_match.group(1)

    # Extract message (everything after the log level or timestamp)
    message = line.strip()
    if entry.timestamp:
        message = message.replace(entry.timestamp, "").strip()
    if entry.level:
        message = re.sub(rf"\b{entry.level}\b\s*", "", message, count=1).strip()
    entry.message = message

    # Determine if this is an error line
    entry.is_error = any(kw in line for kw in ERROR_KEYWORDS)
    if entry.level in ("ERROR", "FATAL", "CRITICAL"):
        entry.is_error = True

    return entry


def extract_failed_tests(lines: list[str]) -> list[str]:
    """Pull out FAILED test names specifically."""
    failed = []
    pattern = re.compile(r"FAILED\s+([\w/.:_\-]+)")
    for line in lines:
        match = pattern.search(line)
        if match:
            failed.append(match.group(1))
    return failed


def parse_log_file(filepath: str) -> ParsedLog:
    """Read a log file and return a structured ParsedLog object."""
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    return parse_log_text("".join(lines))


def parse_log_text(raw_text: str) -> ParsedLog:
    """Parse raw log text (string) and return a structured ParsedLog."""
    lines = raw_text.splitlines()
    result = ParsedLog(total_lines=len(lines))

    entries = [parse_line(line, i + 1) for i, line in enumerate(lines)]
    error_entries = [e for e in entries if e.is_error]

    result.error_count = sum(1 for e in error_entries if e.level == "ERROR")
    result.fatal_count = sum(1 for e in error_entries if e.level == "FATAL")
    result.error_entries = error_entries
    result.failed_tests = extract_failed_tests(lines)

    # Build a clean summary string for the AI
    result.summary = build_summary(error_entries, result)
    return result


def build_summary(error_entries: list[LogEntry], result: ParsedLog) -> str:
    """Create a compact, clean error summary to send to the AI."""
    lines = [
        f"Total log lines: {result.total_lines}",
        f"Errors found: {result.error_count}",
        f"Fatal events: {result.fatal_count}",
        f"Failed tests: {len(result.failed_tests)}",
        "",
        "=== ERROR LINES ===",
    ]
    for entry in error_entries:
        ts = f"[{entry.timestamp}] " if entry.timestamp else ""
        lines.append(f"{ts}{entry.message}")

    if result.failed_tests:
        lines.append("")
        lines.append("=== FAILED TESTS ===")
        for t in result.failed_tests:
            lines.append(f"  - {t}")

    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "logs/sample.log"
    parsed = parse_log_file(path)
    print(parsed.summary)
