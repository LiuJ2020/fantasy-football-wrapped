"""
Abstract base class for all metrics.
Defines the contract that all metrics must follow.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field


@dataclass
class MetricResult:
    """
    Standardized metric output format.

    Attributes:
        metric_name: Name of the metric
        value: The computed metric value (can be scalar, dict, DataFrame, etc.)
        metadata: Additional information about the calculation
        visualization_hint: Suggested visualization type for this metric
    """
    metric_name: str
    value: Any
    metadata: Dict[str, Any] = field(default_factory=dict)
    visualization_hint: Optional[str] = None

    def to_dict(self) -> Dict:
        """Convert to dictionary representation."""
        return {
            'metric_name': self.metric_name,
            'value': self.value,
            'metadata': self.metadata,
            'visualization_hint': self.visualization_hint
        }


class BaseMetric(ABC):
    """
    Base class for all metrics.

    Metrics receive transformed data and produce analytics results.
    They should be stateless and idempotent - running the same metric
    twice with the same input should produce the same output.

    Attributes:
        _metric_name: Unique identifier for the metric (set by registry)
        _category: Category of the metric (set by registry)
        config: Optional configuration parameters
    """

    _metric_name: str = None
    _category: 'MetricCategory' = None

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize metric with optional configuration.

        Args:
            config: Metric-specific configuration parameters
        """
        self.config = config or {}

    @abstractmethod
    def calculate(self, data: Dict[str, Any]) -> MetricResult:
        """
        Calculate the metric.

        This is the main method that must be implemented by all metrics.
        It receives transformed data and produces a MetricResult.

        Args:
            data: Dictionary containing transformed data needed for calculation.
                  Keys correspond to transformer names from get_required_data().

        Returns:
            MetricResult containing the calculated value and metadata

        Raises:
            ValueError: If required data is missing or invalid
        """
        pass

    @classmethod
    def get_required_data(cls) -> List[str]:
        """
        Declare what transformed data this metric needs.

        This tells the pipeline which transformers must run before this metric
        can be calculated.

        Returns:
            List of transformer names that must run before this metric

        Example:
            @classmethod
            def get_required_data(cls):
                return ["enriched_matchups", "optimal_lineups"]
        """
        return []

    def validate_inputs(self, data: Dict[str, Any]) -> bool:
        """
        Validate that required data is present and valid.

        Args:
            data: Input data dictionary

        Returns:
            True if valid

        Raises:
            ValueError: If required data is missing
        """
        required = self.get_required_data()
        missing = [key for key in required if key not in data]
        if missing:
            raise ValueError(
                f"Missing required data for {self._metric_name}: {missing}"
            )
        return True

    def __repr__(self) -> str:
        """String representation of the metric."""
        return f"{self.__class__.__name__}(name='{self._metric_name}')"
