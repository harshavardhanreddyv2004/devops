"""
tests/test_parser.py
Run with: pytest tests/ -v
"""

from app.log_parser import parse_log_text, parse_line, extract_failed_tests

SAMPLE_LOG = """2024-05-01 10:00:01 INFO  Starting CI pipeline
2024-05-01 10:00:12 ERROR ModuleNotFoundError: No module named 'requests'
2024-05-01 10:00:14 ERROR FAILED tests/test_parser.py::test_extract_errors - AssertionError
2024-05-01 10:00:14 ERROR FAILED tests/test_parser.py::test_log_structure - KeyError: 'timestamp'
2024-05-01 10:00:20 ERROR ERROR: failed to solve: open Dockerfile: no such file or directory
2024-05-01 10:00:20 FATAL Pipeline failed. Exiting with code 1.
"""


class TestParseLogText:
    def test_counts_total_lines(self):
        parsed = parse_log_text(SAMPLE_LOG)
        assert parsed.total_lines == 6

    def test_detects_errors(self):
        parsed = parse_log_text(SAMPLE_LOG)
        assert parsed.error_count >= 3

    def test_detects_fatal(self):
        parsed = parse_log_text(SAMPLE_LOG)
        assert parsed.fatal_count == 1

    def test_extracts_failed_tests(self):
        parsed = parse_log_text(SAMPLE_LOG)
        assert len(parsed.failed_tests) == 2

    def test_summary_not_empty(self):
        parsed = parse_log_text(SAMPLE_LOG)
        assert len(parsed.summary) > 0


class TestParseLine:
    def test_extracts_timestamp(self):
        entry = parse_line("2024-05-01 10:00:12 ERROR Something broke", 1)
        assert entry.timestamp == "2024-05-01 10:00:12"

    def test_extracts_level(self):
        entry = parse_line("2024-05-01 10:00:12 ERROR Something broke", 1)
        assert entry.level == "ERROR"

    def test_marks_error_line(self):
        entry = parse_line("2024-05-01 10:00:12 ERROR Something broke", 1)
        assert entry.is_error is True

    def test_info_not_marked_as_error(self):
        entry = parse_line("2024-05-01 10:00:01 INFO All good", 1)
        assert entry.is_error is False


class TestExtractFailedTests:
    def test_finds_failed_tests(self):
        lines = [
            "FAILED tests/test_foo.py::test_bar - AssertionError",
            "FAILED tests/test_baz.py::test_qux - KeyError",
        ]
        result = extract_failed_tests(lines)
        assert len(result) == 2

    def test_empty_when_no_failures(self):
        lines = ["INFO All good", "INFO Tests passed"]
        result = extract_failed_tests(lines)
        assert result == []
