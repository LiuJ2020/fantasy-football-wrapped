"""
Pipeline orchestrates the entire data flow from clients to visualizations.
Manages execution of transformers and metrics in dependency order.
"""

from typing import Dict, List, Any, Optional, Set
import logging
from .registry import registry, MetricCategory
from .base_metric import MetricResult
from .base_transformer import BaseTransformer
from .base_metric import BaseMetric


class AnalyticsPipeline:
    """
    Manages execution of transformers and metrics in dependency order.

    The pipeline:
    1. Resolves dependencies between transformers and metrics
    2. Executes components in the correct order
    3. Caches transformer results to avoid redundant computation
    4. Provides access to all results

    Attributes:
        clients: Dictionary of data clients
        transformed_data: Cache of transformer results
        metric_results: Calculated metric results
        logger: Logger instance
    """

    def __init__(self, clients: Dict[str, Any], log_level: int = logging.INFO):
        """
        Initialize pipeline with data clients.

        Args:
            clients: Dictionary of initialized data clients
                    Example: {'league': LeagueClient(...), 'player': PlayerClient(...)}
            log_level: Logging level (default: logging.INFO)
        """
        self.clients = clients
        self.transformed_data: Dict[str, Any] = {}
        self.metric_results: Dict[str, MetricResult] = {}

        # Setup logging
        self.logger = logging.getLogger("AnalyticsPipeline")
        self.logger.setLevel(log_level)
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def run_transformer(self, transformer_name: str, force_refresh: bool = False) -> Any:
        """
        Execute a transformer and its dependencies.

        Args:
            transformer_name: Name of registered transformer
            force_refresh: If True, bypass cache and re-run transformer

        Returns:
            Transformed data

        Raises:
            ValueError: If transformer not found
            RuntimeError: If circular dependency detected
        """
        # Check cache first (unless force refresh)
        if not force_refresh and transformer_name in self.transformed_data:
            self.logger.debug(f"Using cached result for {transformer_name}")
            return self.transformed_data[transformer_name]

        # Get transformer class from registry
        try:
            transformer_class = registry.get_transformer(transformer_name)
        except KeyError as e:
            raise ValueError(f"Transformer not found: {transformer_name}") from e

        # Detect circular dependencies
        if self._has_circular_dependency(transformer_name, set()):
            raise RuntimeError(f"Circular dependency detected for {transformer_name}")

        # Run dependencies first
        dependencies = transformer_class.get_dependencies()
        self.logger.debug(
            f"Transformer {transformer_name} depends on: {dependencies}"
        )

        for dep in dependencies:
            if dep not in self.transformed_data:
                self.logger.debug(f"Running dependency: {dep}")
                self.run_transformer(dep)

        # Execute transformer
        self.logger.info(f"Running transformer: {transformer_name}")
        transformer = transformer_class(self.clients)

        # Provide access to other transformer results
        transformer._other_results = self.transformed_data

        result = transformer.transform()

        # Cache result
        self.transformed_data[transformer_name] = result
        self.logger.debug(f"Cached result for {transformer_name}")

        return result

    def run_metric(
        self,
        metric_name: str,
        config: Optional[Dict] = None,
        force_refresh: bool = False
    ) -> MetricResult:
        """
        Calculate a metric and its dependencies.

        Args:
            metric_name: Name of registered metric
            config: Optional metric configuration
            force_refresh: If True, re-run even if cached

        Returns:
            MetricResult

        Raises:
            ValueError: If metric not found
        """
        # Check if already calculated (unless force refresh)
        if not force_refresh and metric_name in self.metric_results:
            self.logger.debug(f"Using cached result for metric {metric_name}")
            return self.metric_results[metric_name]

        # Get metric class from registry
        try:
            metric_class = registry.get_metric(metric_name)
        except KeyError as e:
            raise ValueError(f"Metric not found: {metric_name}") from e

        # Run required transformers
        required_data = metric_class.get_required_data()
        self.logger.debug(
            f"Metric {metric_name} requires data: {required_data}"
        )

        for transformer_name in required_data:
            if transformer_name not in self.transformed_data:
                self.logger.debug(f"Running required transformer: {transformer_name}")
                self.run_transformer(transformer_name)

        # Prepare data for metric
        metric_data = {
            key: self.transformed_data[key]
            for key in required_data
            if key in self.transformed_data
        }

        # Calculate metric
        self.logger.info(f"Calculating metric: {metric_name}")
        metric = metric_class(config)
        result = metric.calculate(metric_data)

        # Store result
        self.metric_results[metric_name] = result
        self.logger.debug(f"Cached result for metric {metric_name}")

        return result

    def run_all_metrics(
        self,
        category: Optional[MetricCategory] = None,
        metric_names: Optional[List[str]] = None
    ) -> Dict[str, MetricResult]:
        """
        Run multiple metrics.

        Args:
            category: Optional category filter (run only metrics in this category)
            metric_names: Optional list of specific metric names to run
                        If provided, category is ignored

        Returns:
            Dictionary mapping metric names to MetricResults

        Example:
            # Run all skill metrics
            results = pipeline.run_all_metrics(category=MetricCategory.SKILL)

            # Run specific metrics
            results = pipeline.run_all_metrics(
                metric_names=["expected_wins", "optimal_efficiency"]
            )
        """
        # Determine which metrics to run
        if metric_names:
            metrics_to_run = metric_names
        elif category:
            metric_classes = registry.get_metrics_by_category(category)
            metrics_to_run = [m._metric_name for m in metric_classes]
        else:
            metrics_to_run = registry.get_all_metrics()

        self.logger.info(f"Running {len(metrics_to_run)} metrics")

        results = {}
        for name in metrics_to_run:
            try:
                results[name] = self.run_metric(name)
            except Exception as e:
                self.logger.error(f"Failed to calculate {name}: {e}", exc_info=True)
                # Continue with other metrics

        self.logger.info(
            f"Successfully calculated {len(results)}/{len(metrics_to_run)} metrics"
        )

        return results

    def get_transformer_result(self, transformer_name: str) -> Optional[Any]:
        """
        Get cached transformer result without running it.

        Args:
            transformer_name: Name of transformer

        Returns:
            Cached result or None if not yet run
        """
        return self.transformed_data.get(transformer_name)

    def get_metric_result(self, metric_name: str) -> Optional[MetricResult]:
        """
        Get cached metric result without running it.

        Args:
            metric_name: Name of metric

        Returns:
            Cached result or None if not yet calculated
        """
        return self.metric_results.get(metric_name)

    def clear_cache(self):
        """Clear all cached results."""
        self.transformed_data.clear()
        self.metric_results.clear()
        self.logger.info("Cleared all cached results")

    def get_execution_summary(self) -> Dict[str, Any]:
        """
        Get summary of what has been executed.

        Returns:
            Dictionary with counts and lists of executed components
        """
        return {
            'transformers_run': len(self.transformed_data),
            'metrics_calculated': len(self.metric_results),
            'transformer_names': list(self.transformed_data.keys()),
            'metric_names': list(self.metric_results.keys())
        }

    def _has_circular_dependency(
        self,
        transformer_name: str,
        visited: Set[str],
        path: Optional[Set[str]] = None
    ) -> bool:
        """
        Check for circular dependencies in transformers.

        Args:
            transformer_name: Name of transformer to check
            visited: Set of visited transformer names
            path: Current dependency path

        Returns:
            True if circular dependency detected
        """
        if path is None:
            path = set()

        if transformer_name in path:
            return True

        if transformer_name in visited:
            return False

        visited.add(transformer_name)
        path.add(transformer_name)

        try:
            transformer_class = registry.get_transformer(transformer_name)
            dependencies = transformer_class.get_dependencies()

            for dep in dependencies:
                if self._has_circular_dependency(dep, visited, path):
                    return True

        except KeyError:
            # Transformer not found, will be caught elsewhere
            pass

        path.remove(transformer_name)
        return False

    def __repr__(self) -> str:
        """String representation of pipeline."""
        return (
            f"AnalyticsPipeline("
            f"transformers={len(self.transformed_data)}, "
            f"metrics={len(self.metric_results)})"
        )
