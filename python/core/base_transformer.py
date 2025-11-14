"""
Abstract base class for data transformers.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class BaseTransformer(ABC):
    """
    Base class for data transformations.

    Transformers clean, normalize, join, and prepare raw data from clients
    for metric calculations. They should be deterministic and cacheable.

    Attributes:
        _transformer_name: Unique identifier (set by registry)
        clients: Dictionary of data clients
        _cache: Internal cache for results
    """

    _transformer_name: str = None

    def __init__(self, clients: Dict[str, Any]):
        """
        Initialize transformer with data clients.

        Args:
            clients: Dictionary of data clients (league, player, etc.)
                    Keys are client names, values are client instances
        """
        self.clients = clients
        self._cache: Dict[str, Any] = {}

    @abstractmethod
    def transform(self) -> Any:
        """
        Execute the transformation.

        This is the main method that must be implemented by all transformers.
        It reads data from clients, processes it, and returns transformed data.

        Returns:
            Transformed data (typically DataFrame, dict, or list)
            The return type should be documented in the transformer's docstring

        Example:
            def transform(self) -> pd.DataFrame:
                # Read from clients
                matchups = self.clients['league'].get_matchups()

                # Transform data
                df = pd.DataFrame(matchups)

                # Return result
                return df
        """
        pass

    @classmethod
    def get_dependencies(cls) -> List[str]:
        """
        Declare dependencies on other transformers.

        If this transformer needs data from other transformers,
        list their names here. The pipeline will ensure they run first.

        Returns:
            List of transformer names that must run before this one

        Example:
            @classmethod
            def get_dependencies(cls):
                return ["enriched_rosters", "player_stats"]
        """
        return []

    def cache_result(self, data: Any):
        """
        Cache transformation result.

        Args:
            data: Data to cache
        """
        self._cache['result'] = data

    def get_cached_result(self) -> Optional[Any]:
        """
        Retrieve cached result.

        Returns:
            Cached data if available, None otherwise
        """
        return self._cache.get('result')

    def has_cached_result(self) -> bool:
        """
        Check if a cached result exists.

        Returns:
            True if cached result exists
        """
        return 'result' in self._cache

    def clear_cache(self):
        """Clear all cached data."""
        self._cache.clear()

    def __repr__(self) -> str:
        """String representation of the transformer."""
        return f"{self.__class__.__name__}(name='{self._transformer_name}')"
