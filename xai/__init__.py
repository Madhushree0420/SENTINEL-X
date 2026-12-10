"""
Explainable AI (XAI) Attribution & Visual Justification Module.
"""
from xai.explainer import (
    FeatureContribution,
    XAIExplanationReport,
    RiskExplainer
)
from xai.heatmap_generator import SpatialHeatmapGenerator

__all__ = [
    "FeatureContribution",
    "XAIExplanationReport",
    "RiskExplainer",
    "SpatialHeatmapGenerator"
]
