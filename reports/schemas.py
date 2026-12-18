"""Structured metadata dataclasses for TexVision inspection report payloads."""

from dataclasses import dataclass, field


@dataclass
class InspectionReportRow:
    classification_id: int
    filename: str
    predicted_label: str
    confidence_percent: float
    model_version: str
    classified_at_utc: str
    uncertain: bool = False
    top_predictions: list[str] = field(default_factory=list)
