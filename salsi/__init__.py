"""سالسی — write Persian with Persian words.

A scanner and rewriter that finds loan words in Persian prose and offers
Persian equivalents, without touching code, proper nouns or the standardised
terminology of a field.

The word list is the work of the Pasban project (https://pasbans.ir); see
ATTRIBUTION.md.
"""

__version__ = "1.0.0"

from .guards import Guards
from .lexicon import Entry, Lexicon, Sense
from .scan import Finding, ScanOptions, Scanner, apply_findings

__all__ = [
    "Entry",
    "Finding",
    "Guards",
    "Lexicon",
    "ScanOptions",
    "Scanner",
    "Sense",
    "apply_findings",
    "__version__",
]
