"""
Client for reading player data from JSON files.
Provides clean API to access player stats and projections.
"""

from pathlib import Path
from typing import Dict, List, Optional
import json
import logging

# Import config
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DATA_DIR, PLAYERS_DIR, get_players_file

from .schemas import Player


class PlayerClient:
    """
    Provides clean API to access player data from JSON files.
    Handles loading and caching of player information.

    Attributes:
        data_dir: Root data directory
        players_dir: Path to players data
        logger: Logger instance
        _player_cache: Cache of loaded player data
    """

    def __init__(self, data_dir: Optional[str] = None):
        """
        Initialize player client.

        Args:
            data_dir: Root data directory path (relative or absolute).
                     If None, uses config.DATA_DIR

        Raises:
            ValueError: If players data directory doesn't exist
        """
        # Use config DATA_DIR if not specified
        if data_dir is None:
            self.data_dir = DATA_DIR
            self.players_dir = PLAYERS_DIR
        else:
            self.data_dir = Path(data_dir).resolve()
            self.players_dir = self.data_dir / "players"

        self.logger = logging.getLogger("PlayerClient")
        self._player_cache: Optional[Dict[str, Dict]] = None

        if not self.players_dir.exists():
            raise ValueError(
                f"Players data not found at: {self.players_dir}\n"
                f"Please fetch player data first using utils/sleeper_fetcher.py"
            )

        self.logger.info("Initialized PlayerClient")

    def _load_player_data(self) -> Dict[str, Dict]:
        """
        Load all player data from JSON file.

        Returns:
            Dictionary mapping player_id to player data

        Raises:
            FileNotFoundError: If players.json doesn't exist
        """
        if self._player_cache is not None:
            return self._player_cache

        players_file = self.players_dir / "players.json"

        if not players_file.exists():
            raise FileNotFoundError(
                f"Player data file not found: {players_file}\n"
                f"Please fetch player data first"
            )

        self.logger.info(f"Loading player data from {players_file}")

        with open(players_file) as f:
            self._player_cache = json.load(f)

        self.logger.info(f"Loaded data for {len(self._player_cache)} players")

        return self._player_cache

    def get_player(self, player_id: str) -> Optional[Player]:
        """
        Get data for a specific player.

        Args:
            player_id: Player ID

        Returns:
            Player object or None if not found

        Example:
            >>> client = PlayerClient()
            >>> player = client.get_player("4881")
            >>> if player:
            ...     print(f"{player.full_name}: {player.position}")
        """
        data = self._load_player_data()

        if player_id not in data:
            self.logger.warning(f"Player {player_id} not found in data")
            return None

        player_data = data[player_id]
        return Player(
            player_id=player_id,
            **player_data
        )

    def get_players(self, player_ids: List[str]) -> Dict[str, Optional[Player]]:
        """
        Get data for multiple players.

        Args:
            player_ids: List of player IDs

        Returns:
            Dictionary mapping player_id to Player object (or None if not found)

        Example:
            >>> players = client.get_players(["4881", "4892", "4984"])
            >>> for pid, player in players.items():
            ...     if player:
            ...         print(f"{pid}: {player.full_name}")
        """
        return {
            pid: self.get_player(pid)
            for pid in player_ids
        }

    def get_all_players(self) -> Dict[str, Player]:
        """
        Get all player data.

        Returns:
            Dictionary mapping player_id to Player object

        Note:
            This loads all players into memory. Use sparingly for large datasets.

        Example:
            >>> all_players = client.get_all_players()
            >>> print(f"Total players: {len(all_players)}")
        """
        data = self._load_player_data()

        players = {}
        for player_id, player_data in data.items():
            try:
                players[player_id] = Player(
                    player_id=player_id,
                    **player_data
                )
            except Exception as e:
                self.logger.warning(
                    f"Failed to parse player {player_id}: {e}"
                )

        return players

    def get_player_stats(self, player_id: str, week: Optional[int] = None) -> Optional[Dict]:
        """
        Get stats for a player.

        Args:
            player_id: Player ID
            week: Optional week number for week-specific stats

        Returns:
            Stats dictionary or None if not found

        Example:
            >>> stats = client.get_player_stats("4881", week=1)
            >>> if stats:
            ...     print(f"Week 1 points: {stats.get('points', 0)}")
        """
        player = self.get_player(player_id)
        if not player or not player.stats:
            return None

        if week is not None:
            # Try to get week-specific stats
            week_key = str(week)
            if isinstance(player.stats, dict) and week_key in player.stats:
                return player.stats[week_key]

        return player.stats

    def get_player_projections(
        self,
        player_id: str,
        week: Optional[int] = None
    ) -> Optional[Dict]:
        """
        Get projections for a player.

        Args:
            player_id: Player ID
            week: Optional week number for week-specific projections

        Returns:
            Projections dictionary or None if not found

        Example:
            >>> proj = client.get_player_projections("4881", week=1)
            >>> if proj:
            ...     print(f"Projected points: {proj.get('points', 0)}")
        """
        player = self.get_player(player_id)
        if not player or not player.projections:
            return None

        if week is not None:
            # Try to get week-specific projections
            week_key = str(week)
            if isinstance(player.projections, dict) and week_key in player.projections:
                return player.projections[week_key]

        return player.projections

    def search_players_by_name(self, name: str) -> List[Player]:
        """
        Search for players by name (case-insensitive).

        Args:
            name: Full or partial name to search for

        Returns:
            List of matching Player objects

        Example:
            >>> players = client.search_players_by_name("mahomes")
            >>> for player in players:
            ...     print(f"{player.full_name} ({player.team})")
        """
        all_players = self.get_all_players()
        name_lower = name.lower()

        matches = []
        for player in all_players.values():
            full_name = player.full_name.lower()
            if name_lower in full_name:
                matches.append(player)

        return matches

    def get_players_by_position(self, position: str) -> List[Player]:
        """
        Get all players at a specific position.

        Args:
            position: Position code (e.g., 'QB', 'RB', 'WR', 'TE')

        Returns:
            List of Player objects

        Example:
            >>> qbs = client.get_players_by_position("QB")
            >>> print(f"Found {len(qbs)} quarterbacks")
        """
        all_players = self.get_all_players()

        return [
            player for player in all_players.values()
            if player.position == position.upper()
        ]

    def get_players_by_team(self, team: str) -> List[Player]:
        """
        Get all players on a specific NFL team.

        Args:
            team: NFL team code (e.g., 'KC', 'SF', 'BUF')

        Returns:
            List of Player objects

        Example:
            >>> chiefs = client.get_players_by_team("KC")
            >>> for player in chiefs:
            ...     print(f"{player.full_name}: {player.position}")
        """
        all_players = self.get_all_players()

        return [
            player for player in all_players.values()
            if player.team == team.upper()
        ]

    def clear_cache(self):
        """Clear the player data cache."""
        self._player_cache = None
        self.logger.info("Cleared player cache")

    def __repr__(self) -> str:
        """String representation of client."""
        player_count = len(self._player_cache) if self._player_cache else "not loaded"
        return f"PlayerClient(players={player_count})"
