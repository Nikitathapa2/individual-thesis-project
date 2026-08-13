"""
Protest / Non-Protest classifier.

Blends the fine-tuned MuRIL model (Stage 6 of the thesis) with a transparent
protest lexicon. If MuRIL can't be loaded (no torch / no model weights),
it degrades gracefully to the lexicon alone.

The matched keywords and component scores are stored as the reasoning so
the dashboard can show exactly why an article was flagged.
"""

import re
from dataclasses import dataclass, field

from .. import config
from ..gazetteer import (NEGATIVE_CONTEXT, PROTEST_KEYWORDS_STRONG,
                         PROTEST_KEYWORDS_WEAK)


@dataclass
class Classification:
    label: str           # 'protest' | 'non-protest'
    protest_prob: float  # blended probability in [0,1]
    confidence: float    # |prob-0.5|*2 — how decisive the call is
    method: str          # 'muril+lexicon' | 'lexicon'
    keywords: list = field(default_factory=list)
    reasoning: str = ""


def _find_terms(text_lower, terms):
    """Return the subset of ``terms`` present in text (word-boundary match)."""
    hits = []
    for t in terms:
        pattern = r"\b" + re.escape(t) + r"\b" if t.isalpha() else re.escape(t)
        if re.search(pattern, text_lower):
            hits.append(t)
    return hits


class LocalClassifier:
    """MuRIL + lexicon blend. MuRIL is loaded lazily on first use."""

    def __init__(self):
        self._tok = None
        self._model = None
        self._muril_ok = None   # None = not tried yet, True/False after first attempt

    # -- MuRIL side ------------------------------------------------------------
    def _ensure_muril(self):
        if self._muril_ok is not None:
            return self._muril_ok
        try:
            import os
            os.environ.setdefault("USE_TF", "0")
            os.environ.setdefault("USE_TORCH", "1")
            import torch  # noqa: F401
            from transformers import (AutoModelForSequenceClassification,
                                      AutoTokenizer)
            self._tok = AutoTokenizer.from_pretrained(config.MURIL_MODEL_DIR)
            self._model = AutoModelForSequenceClassification.from_pretrained(
                config.MURIL_MODEL_DIR).eval()
            self._muril_ok = True
        except Exception:
            # No torch, missing model dir, or corrupted weights → lexicon-only mode.
            self._muril_ok = False
        return self._muril_ok

    def _muril_prob(self, text):
        import torch
        enc = self._tok([text[:1000]], truncation=True, padding=True,
                        max_length=config.MURIL_MAX_LEN, return_tensors="pt")
        with torch.no_grad():
            logits = self._model(**enc).logits
        return torch.softmax(logits, dim=1)[0, 1].item()

    # -- lexicon side ----------------------------------------------------------
    def _lexicon_prob(self, text_lower):
        strong = _find_terms(text_lower, PROTEST_KEYWORDS_STRONG)
        weak = _find_terms(text_lower, PROTEST_KEYWORDS_WEAK)
        neg = _find_terms(text_lower, NEGATIVE_CONTEXT)

        score = 0.0
        score += min(len(strong), 4) * 0.22   # up to ~0.88 from strong hits
        score += min(len(weak), 4) * 0.06     # up to ~0.24 from weak hits
        score -= min(len(neg), 3) * 0.15      # sports/market "rally" penalty
        prob = max(0.0, min(1.0, score))
        if strong and prob < 0.55:
            prob = 0.55                        # single strong term clears the fence
        return prob, strong + weak

    # -- public API ------------------------------------------------------------
    def classify(self, text):
        text = (text or "").strip()
        text_lower = text.lower()
        lex_prob, keywords = self._lexicon_prob(text_lower)

        if self._ensure_muril():
            try:
                m_prob = self._muril_prob(text)
                prob = (config.MURIL_WEIGHT * m_prob
                        + config.LEXICON_WEIGHT * lex_prob)
                method = "muril+lexicon"
                reasoning = (f"MuRIL={m_prob:.2f}, lexicon={lex_prob:.2f}; "
                             f"terms: {', '.join(keywords[:8]) or 'none'}")
            except Exception:
                prob, method = lex_prob, "lexicon"
                reasoning = f"lexicon terms: {', '.join(keywords[:8]) or 'none'}"
        else:
            prob, method = lex_prob, "lexicon"
            reasoning = f"lexicon terms: {', '.join(keywords[:8]) or 'none'}"

        label = "protest" if prob >= config.PROTEST_THRESHOLD else "non-protest"
        confidence = round(abs(prob - 0.5) * 2, 4)
        return Classification(label=label, protest_prob=round(prob, 4),
                              confidence=confidence, method=method,
                              keywords=keywords, reasoning=reasoning)


# --- singleton ---------------------------------------------------------------
_INSTANCE = None


def get_classifier():
    """Return the LocalClassifier singleton (MuRIL loaded once, lazily)."""
    global _INSTANCE
    if _INSTANCE is None:
        _INSTANCE = LocalClassifier()
    return _INSTANCE
