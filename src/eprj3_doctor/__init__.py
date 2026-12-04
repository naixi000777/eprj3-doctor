"""eprj3-doctor package."""

from .project_parser import ParsedProject, parse_eprj3_project
from .validator import validate_project_sources, validate_source_file

__version__ = "0.0.1"

__all__ = [
    "__version__",
    "ParsedProject",
    "parse_eprj3_project",
    "validate_project_sources",
    "validate_source_file",
]
