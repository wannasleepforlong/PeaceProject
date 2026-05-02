"""
Evidence normalization and lightweight forecasting helpers.

This module intentionally produces a heuristic baseline, not a calibrated model.
Its goal is to make downstream prompts consume explicit evidence objects with
source weights, time horizons, and uncertainty notes.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


ESCALATION_KEYWORDS = {
    "war", "conflict", "attack", "strike", "missile", "troops", "military",
    "battle", "border", "shelling", "drone", "mobilization", "sanction",
    "escalation", "offensive", "ceasefire violation"
}
DEESCALATION_KEYWORDS = {
    "ceasefire", "talks", "diplomacy", "negotiation", "truce", "mediation",
    "agreement", "peace", "dialogue", "de-escalation"
}


@dataclass
class EvidenceSignal:
    source_type: str
    source_name: str
    title: str
    summary: str
    url: str
    published_at: str
    country1: Optional[str]
    country2: Optional[str]
    signal_type: str
    severity: float
    reliability_weight: float
    recency_weight: float
    evidence_score: float
    tags: List[str]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _parse_datetime(value: str) -> Optional[datetime]:
    if not value:
        return None
    try:
        normalized = value.replace("Z", "+00:00")
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def _text_blob(*parts: str) -> str:
    return " ".join(p.strip().lower() for p in parts if p).strip()


def _extract_tags(text: str) -> List[str]:
    tags: List[str] = []
    for word in sorted(ESCALATION_KEYWORDS):
        if word in text:
            tags.append(word)
    for word in sorted(DEESCALATION_KEYWORDS):
        if word in text:
            tags.append(word)
    return tags[:8]


def _classify_signal_type(text: str) -> str:
    escalation_hits = sum(1 for word in ESCALATION_KEYWORDS if word in text)
    deescalation_hits = sum(1 for word in DEESCALATION_KEYWORDS if word in text)
    if escalation_hits > deescalation_hits:
        return "escalatory"
    if deescalation_hits > escalation_hits:
        return "deescalatory"
    return "mixed"


def _compute_recency_weight(published_at: str) -> float:
    dt = _parse_datetime(published_at)
    if not dt:
        return 0.5
    age_hours = max((datetime.now(timezone.utc) - dt).total_seconds() / 3600.0, 0.0)
    if age_hours <= 48:
        return 1.0
    if age_hours <= 7 * 24:
        return 0.8
    if age_hours <= 30 * 24:
        return 0.55
    return 0.35


def normalize_live_article(
    article: Dict[str, Any],
    country1: Optional[str],
    country2: Optional[str]
) -> Dict[str, Any]:
    title = article.get("title") or "Untitled article"
    summary = article.get("description") or ""
    text = _text_blob(title, summary)
    tags = _extract_tags(text)
    signal_type = _classify_signal_type(text)
    severity = min(1.0, 0.2 + 0.12 * len(tags))
    recency_weight = _compute_recency_weight(article.get("publishedAt", ""))
    reliability_weight = 0.58
    evidence_score = round(severity * reliability_weight * recency_weight, 4)
    return EvidenceSignal(
        source_type="live_news",
        source_name=(article.get("source") or {}).get("name", "NewsAPI"),
        title=title,
        summary=summary,
        url=article.get("url") or "",
        published_at=article.get("publishedAt") or "",
        country1=country1,
        country2=country2,
        signal_type=signal_type,
        severity=round(severity, 4),
        reliability_weight=reliability_weight,
        recency_weight=round(recency_weight, 4),
        evidence_score=evidence_score,
        tags=tags,
        metadata={
            "author": article.get("author"),
            "content": article.get("content"),
        }
    ).to_dict()


def normalize_historical_article(
    row: Any,
    country1: Optional[str],
    country2: Optional[str]
) -> Dict[str, Any]:
    title = getattr(row, "Title", "") or "Untitled historical article"
    url = getattr(row, "URL", "") or ""
    date = str(getattr(row, "Date", "") or "")
    tone_score = _safe_float(getattr(row, "Tone_Score", 0.0))
    mention_count = max(1.0, _safe_float(getattr(row, "Mention_Count", 1.0), 1.0))
    text = _text_blob(title, getattr(row, "Persons", ""))
    tags = _extract_tags(text)
    signal_type = _classify_signal_type(text)
    severity = min(1.0, 0.25 + min(abs(tone_score) / 20.0, 0.45) + min(mention_count / 25.0, 0.3))
    reliability_weight = 0.68
    recency_weight = 0.4
    evidence_score = round(severity * reliability_weight * recency_weight, 4)
    return EvidenceSignal(
        source_type="historical_news",
        source_name="GDELT",
        title=title,
        summary=f"Tone score {tone_score:.2f}; mention count {int(mention_count)}.",
        url=url,
        published_at=date,
        country1=country1,
        country2=country2,
        signal_type=signal_type,
        severity=round(severity, 4),
        reliability_weight=reliability_weight,
        recency_weight=recency_weight,
        evidence_score=evidence_score,
        tags=tags,
        metadata={
            "tone_score": tone_score,
            "mention_count": int(mention_count),
            "persons": getattr(row, "Persons", ""),
        }
    ).to_dict()


def summarize_signals(
    signals: List[Dict[str, Any]],
    country1: Optional[str],
    country2: Optional[str]
) -> Dict[str, Any]:
    if not signals:
        return {
            "country_pair": [country1, country2],
            "signal_count": 0,
            "source_breakdown": {},
            "signal_type_breakdown": {},
            "top_signals": [],
            "notes": ["No external evidence signals were collected."]
        }

    source_breakdown: Dict[str, int] = {}
    signal_type_breakdown: Dict[str, int] = {}
    for signal in signals:
        source_breakdown[signal["source_type"]] = source_breakdown.get(signal["source_type"], 0) + 1
        signal_type_breakdown[signal["signal_type"]] = signal_type_breakdown.get(signal["signal_type"], 0) + 1

    ranked = sorted(signals, key=lambda item: item.get("evidence_score", 0.0), reverse=True)
    return {
        "country_pair": [country1, country2],
        "signal_count": len(signals),
        "source_breakdown": source_breakdown,
        "signal_type_breakdown": signal_type_breakdown,
        "top_signals": [
            {
                "title": item.get("title"),
                "source_type": item.get("source_type"),
                "published_at": item.get("published_at"),
                "signal_type": item.get("signal_type"),
                "evidence_score": item.get("evidence_score"),
                "tags": item.get("tags", []),
            }
            for item in ranked[:5]
        ],
        "notes": [
            "This summary is heuristic and evidence-weighted, not a calibrated forecast model.",
            "Structured event and humanitarian feeds should be added before treating outputs as operational-grade forecasts."
        ]
    }


def build_forecast_baseline(
    signals: List[Dict[str, Any]],
    country1: Optional[str],
    country2: Optional[str]
) -> Dict[str, Any]:
    summary = summarize_signals(signals, country1, country2)
    total_score = sum(max(0.0, _safe_float(signal.get("evidence_score"), 0.0)) for signal in signals)
    escalatory_score = sum(
        _safe_float(signal.get("evidence_score"), 0.0)
        for signal in signals if signal.get("signal_type") == "escalatory"
    )
    deescalatory_score = sum(
        _safe_float(signal.get("evidence_score"), 0.0)
        for signal in signals if signal.get("signal_type") == "deescalatory"
    )

    evidence_strength = min(1.0, total_score / 3.0)
    confidence = round(0.2 + evidence_strength * 0.55, 4)

    def _probabilities(decay: float) -> Dict[str, float]:
        base_escalation = 0.34 + min(escalatory_score * 0.35 * decay, 0.38)
        base_deescalation = 0.22 + min(deescalatory_score * 0.30 * decay, 0.28)
        stalemate = max(0.08, 1.0 - base_escalation - base_deescalation)
        total = base_escalation + base_deescalation + stalemate
        return {
            "escalation": round(base_escalation / total, 4),
            "deescalation": round(base_deescalation / total, 4),
            "stalemate": round(stalemate / total, 4),
        }

    horizon_probs = {
        "7d": _probabilities(1.0),
        "30d": _probabilities(0.82),
        "90d": _probabilities(0.65),
    }

    return {
        "method": "evidence_weighted_heuristic_v1",
        "country_pair": [country1, country2],
        "confidence": confidence,
        "horizons": horizon_probs,
        "top_evidence": summary.get("top_signals", []),
        "limitations": [
            "Probabilities are heuristic and are not calibrated against historical outcomes.",
            "Current baseline relies mostly on news-derived evidence rather than structured ground-truth conflict data."
        ]
    }


def format_evidence_digest(
    signals: List[Dict[str, Any]],
    summary: Dict[str, Any],
    baseline: Dict[str, Any]
) -> str:
    lines = [
        "### EVIDENCE DIGEST ###",
        f"Signal Count: {summary.get('signal_count', 0)}",
        f"Source Breakdown: {summary.get('source_breakdown', {})}",
        f"Signal Types: {summary.get('signal_type_breakdown', {})}",
        f"Baseline Confidence: {baseline.get('confidence', 0.0)}",
        "Forecast Horizons:"
    ]
    for horizon, probs in (baseline.get("horizons") or {}).items():
        lines.append(
            f"- {horizon}: escalation={probs.get('escalation', 0.0)}, "
            f"deescalation={probs.get('deescalation', 0.0)}, stalemate={probs.get('stalemate', 0.0)}"
        )
    lines.append("")
    for idx, signal in enumerate(sorted(signals, key=lambda item: item.get("evidence_score", 0.0), reverse=True)[:5], 1):
        lines.append(f"SIGNAL {idx}:")
        lines.append(f"Title: {signal.get('title', 'N/A')}")
        lines.append(f"Source: {signal.get('source_name', 'N/A')} ({signal.get('source_type', 'N/A')})")
        lines.append(f"Published At: {signal.get('published_at', 'N/A')}")
        lines.append(f"Signal Type: {signal.get('signal_type', 'N/A')}")
        lines.append(f"Evidence Score: {signal.get('evidence_score', 0.0)}")
        lines.append(f"Tags: {', '.join(signal.get('tags', [])) or 'None'}")
        lines.append(f"Summary: {signal.get('summary', 'N/A')}")
        lines.append("")
    lines.append("### END OF EVIDENCE DIGEST ###")
    return "\n".join(lines)
