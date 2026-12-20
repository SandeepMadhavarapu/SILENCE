"""Single source of truth for generated report locations."""
from pathlib import Path

REPORTS = Path('reports/generated')
STUDY = 'threshold-4in'


def report_dir(label, mode='storm'):
    """Directory that lab.run writes and the API/export read."""
    return REPORTS / STUDY / label / mode
