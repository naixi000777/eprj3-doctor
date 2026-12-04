"""eprj3-doctor package."""

from .project_parser import ParsedProject, parse_eprj3_project
from .reporter import render_json_report, render_markdown_report, render_terminal_report
from .rules import run_rules
from .rules_config import load_rules_config
from .validator import validate_project_sources, validate_source_file

__version__ = "0.0.1"

__all__ = [
    "__version__",
    "ParsedProject",
    "parse_eprj3_project",
    "load_rules_config",
    "run_rules",
    "render_terminal_report",
    "render_json_report",
    "render_markdown_report",
    "validate_project_sources",
    "validate_source_file",
]
