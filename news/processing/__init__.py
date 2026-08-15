"""Article processing: text cleaning, classification, and event extraction."""

from .clean import clean_article, normalize_text
from .classify import Classification, get_classifier
from .extract import ProtestEvent, extract_event

__all__ = [
    "clean_article", "normalize_text",
    "Classification", "get_classifier",
    "ProtestEvent", "extract_event",
]
