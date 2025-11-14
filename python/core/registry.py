"""
Central registry for metrics, transformers, and visualizations.
Enables plugin-like architecture for extensibility.
"""

from typing import Dict, Type, Callable, Any, List, Optional
from enum import Enum


class MetricCategory(Enum):
    """Categories for organizing metrics."""
    LUCK = "luck"
    SKILL = "skill"
    DRAFT = "draft"
    ACTIVITY = "activity"
    TEAM = "team"


class ComponentRegistry:
    """
    Registry for all analytics components.
    Supports registration via decorators or direct calls.
    """

    _metrics: Dict[str, Type] = {}
    _transformers: Dict[str, Type] = {}
    _visualizations: Dict[str, Type] = {}
    _dependencies: Dict[str, List[str]] = {}  # Track metric dependencies

    @classmethod
    def register_metric(
        cls,
        name: str,
        category: MetricCategory,
        dependencies: Optional[List[str]] = None
    ) -> Callable:
        """
        Decorator to register a metric.

        Args:
            name: Unique identifier for the metric
            category: Metric category (luck, skill, etc.)
            dependencies: List of transformer names required by this metric

        Returns:
            Decorator function

        Example:
            @registry.register_metric(
                name="expected_wins",
                category=MetricCategory.LUCK,
                dependencies=["enriched_matchups"]
            )
            class ExpectedWinsMetric(BaseMetric):
                ...
        """
        def decorator(metric_class: Type) -> Type:
            cls._metrics[name] = metric_class
            cls._dependencies[name] = dependencies or []
            metric_class._metric_name = name
            metric_class._category = category
            return metric_class
        return decorator

    @classmethod
    def register_transformer(cls, name: str) -> Callable:
        """
        Decorator to register a transformer.

        Args:
            name: Unique identifier for the transformer

        Returns:
            Decorator function

        Example:
            @registry.register_transformer(name="enriched_matchups")
            class EnrichedMatchupsTransformer(BaseTransformer):
                ...
        """
        def decorator(transformer_class: Type) -> Type:
            cls._transformers[name] = transformer_class
            transformer_class._transformer_name = name
            return transformer_class
        return decorator

    @classmethod
    def register_visualization(cls, name: str) -> Callable:
        """
        Decorator to register a visualization.

        Args:
            name: Unique identifier for the visualization

        Returns:
            Decorator function
        """
        def decorator(viz_class: Type) -> Type:
            cls._visualizations[name] = viz_class
            viz_class._viz_name = name
            return viz_class
        return decorator

    @classmethod
    def get_metric(cls, name: str) -> Type:
        """
        Retrieve a registered metric by name.

        Args:
            name: Metric name

        Returns:
            Metric class

        Raises:
            KeyError: If metric not found
        """
        if name not in cls._metrics:
            raise KeyError(f"Metric '{name}' not registered")
        return cls._metrics[name]

    @classmethod
    def get_transformer(cls, name: str) -> Type:
        """
        Retrieve a registered transformer by name.

        Args:
            name: Transformer name

        Returns:
            Transformer class

        Raises:
            KeyError: If transformer not found
        """
        if name not in cls._transformers:
            raise KeyError(f"Transformer '{name}' not registered")
        return cls._transformers[name]

    @classmethod
    def get_visualization(cls, name: str) -> Type:
        """
        Retrieve a registered visualization by name.

        Args:
            name: Visualization name

        Returns:
            Visualization class

        Raises:
            KeyError: If visualization not found
        """
        if name not in cls._visualizations:
            raise KeyError(f"Visualization '{name}' not registered")
        return cls._visualizations[name]

    @classmethod
    def get_metrics_by_category(cls, category: MetricCategory) -> List[Type]:
        """
        Get all metrics in a specific category.

        Args:
            category: Category to filter by

        Returns:
            List of metric classes in that category
        """
        return [
            metric for metric in cls._metrics.values()
            if hasattr(metric, '_category') and metric._category == category
        ]

    @classmethod
    def get_all_metrics(cls) -> List[str]:
        """
        List all registered metric names.

        Returns:
            List of metric names
        """
        return list(cls._metrics.keys())

    @classmethod
    def get_all_transformers(cls) -> List[str]:
        """
        List all registered transformer names.

        Returns:
            List of transformer names
        """
        return list(cls._transformers.keys())

    @classmethod
    def get_all_visualizations(cls) -> List[str]:
        """
        List all registered visualization names.

        Returns:
            List of visualization names
        """
        return list(cls._visualizations.keys())

    @classmethod
    def get_dependencies(cls, metric_name: str) -> List[str]:
        """
        Get transformer dependencies for a metric.

        Args:
            metric_name: Name of the metric

        Returns:
            List of required transformer names
        """
        return cls._dependencies.get(metric_name, [])

    @classmethod
    def clear_all(cls):
        """Clear all registered components (useful for testing)."""
        cls._metrics.clear()
        cls._transformers.clear()
        cls._visualizations.clear()
        cls._dependencies.clear()


# Global registry instance
registry = ComponentRegistry()
