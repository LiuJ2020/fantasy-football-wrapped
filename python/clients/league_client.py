"""
Client for reading league data from JSON files.
Provides clean API to access Sleeper league data.
"""

from pathlib import Path
from typing import Dict, List, Optional, Union
import json
import logging

# Import config
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DATA_DIR, get_league_dir

from .schemas import (
    LeagueInfo, User, Roster, Matchup, Transaction,
    Draft, DraftPick, NFLState
)


class LeagueClient:
    """
    Provides clean API to access league data from JSON files.
    Handles file I/O, data validation, and type conversion.

    Attributes:
        league_id: Sleeper league ID
        data_dir: Root data directory
        league_dir: Path to league-specific data
        logger: Logger instance
    """

    def __init__(self, league_id: str, data_dir: Optional[str] = None):
        """
        Initialize league client.

        Args:
            league_id: Sleeper league ID
            data_dir: Root data directory path (relative or absolute).
                     If None, uses config.DATA_DIR

        Raises:
            ValueError: If league data directory doesn't exist
        """
        self.league_id = league_id

        # Use config DATA_DIR if not specified
        if data_dir is None:
            self.data_dir = DATA_DIR
            self.league_dir = get_league_dir(league_id)
        else:
            self.data_dir = Path(data_dir).resolve()
            self.league_dir = self.data_dir / "leagues" / league_id

        self.logger = logging.getLogger(f"LeagueClient[{league_id}]")

        if not self.league_dir.exists():
            raise ValueError(
                f"League data not found at: {self.league_dir}\n"
                f"Please fetch league data first using utils/sleeper_fetcher.py"
            )

        self.logger.info(f"Initialized LeagueClient for league {league_id}")

    def _load_json(self, filename: str) -> Union[Dict, List]:
        """
        Load and parse JSON file.

        Args:
            filename: Name of JSON file (relative to league_dir)

        Returns:
            Parsed JSON data

        Raises:
            FileNotFoundError: If file doesn't exist
            json.JSONDecodeError: If JSON is invalid
        """
        filepath = self.league_dir / filename

        if not filepath.exists():
            raise FileNotFoundError(
                f"File not found: {filepath}\n"
                f"Expected file in league directory: {filename}"
            )

        try:
            with open(filepath) as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in {filename}: {e}")
            raise

    def get_league_info(self) -> LeagueInfo:
        """
        Get league settings and metadata.

        Returns:
            LeagueInfo object with validated data

        Example:
            >>> client = LeagueClient("123456")
            >>> info = client.get_league_info()
            >>> print(info.name)
            'My Fantasy League'
            >>> print(info.num_teams)
            12
        """
        data = self._load_json("league_info.json")
        return LeagueInfo(**data)

    def get_users(self) -> List[User]:
        """
        Get all league users/managers.

        Returns:
            List of User objects

        Example:
            >>> users = client.get_users()
            >>> for user in users:
            ...     print(user.display_name)
        """
        data = self._load_json("users.json")
        return [User(**user) for user in data]

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """
        Get specific user by ID.

        Args:
            user_id: Sleeper user ID

        Returns:
            User object or None if not found
        """
        users = self.get_users()
        for user in users:
            if user.user_id == user_id:
                return user
        return None

    def get_rosters(self) -> List[Roster]:
        """
        Get all team rosters.

        Returns:
            List of Roster objects

        Example:
            >>> rosters = client.get_rosters()
            >>> for roster in rosters:
            ...     print(f"Team {roster.roster_id}: {roster.wins}-{roster.losses}")
        """
        data = self._load_json("rosters.json")
        return [Roster(**roster) for roster in data]

    def get_roster_by_id(self, roster_id: int) -> Optional[Roster]:
        """
        Get specific roster by ID.

        Args:
            roster_id: Roster ID

        Returns:
            Roster object or None if not found
        """
        rosters = self.get_rosters()
        for roster in rosters:
            if roster.roster_id == roster_id:
                return roster
        return None

    def get_matchups(
        self,
        week: Optional[int] = None
    ) -> Union[Dict[int, List[Matchup]], List[Matchup]]:
        """
        Get matchup data.

        Args:
            week: Specific week number, or None for all weeks

        Returns:
            If week is None: Dictionary mapping week number to list of Matchups
            If week is specified: List of Matchups for that week

        Example:
            >>> # Get all matchups
            >>> all_matchups = client.get_matchups()
            >>> print(f"Total weeks: {len(all_matchups)}")
            >>>
            >>> # Get specific week
            >>> week1 = client.get_matchups(week=1)
            >>> for matchup in week1:
            ...     print(f"Team {matchup.roster_id}: {matchup.points} pts")
        """
        data = self._load_json("matchups.json")

        if week is not None:
            week_data = data.get(str(week), [])
            return [Matchup(**m) for m in week_data]

        # Return all weeks
        return {
            int(w): [Matchup(**m) for m in matchups]
            for w, matchups in data.items()
        }

    def get_transactions(
        self,
        round_num: Optional[int] = None
    ) -> Union[Dict[int, List[Transaction]], List[Transaction]]:
        """
        Get transaction data.

        Args:
            round_num: Specific round number, or None for all rounds

        Returns:
            If round_num is None: Dictionary mapping round to list of Transactions
            If round_num is specified: List of Transactions for that round

        Example:
            >>> # Get all transactions
            >>> all_trans = client.get_transactions()
            >>>
            >>> # Get specific round
            >>> round1 = client.get_transactions(round_num=1)
            >>> for trans in round1:
            ...     print(f"{trans.type}: {len(trans.adds)} adds")
        """
        data = self._load_json("transactions.json")

        if round_num is not None:
            round_data = data.get(str(round_num), [])
            return [Transaction(**t) for t in round_data]

        # Return all rounds
        return {
            int(r): [Transaction(**t) for t in transactions]
            for r, transactions in data.items()
        }

    def get_drafts(self) -> List[Draft]:
        """
        Get draft metadata.

        Returns:
            List of Draft objects

        Example:
            >>> drafts = client.get_drafts()
            >>> for draft in drafts:
            ...     print(f"Draft {draft.draft_id}: {draft.status}")
        """
        data = self._load_json("drafts.json")
        return [Draft(**draft) for draft in data]

    def get_draft_picks(self, draft_id: Optional[str] = None) -> List[DraftPick]:
        """
        Get draft pick data.

        Args:
            draft_id: Optional specific draft ID. If None, uses filename pattern.

        Returns:
            List of DraftPick objects

        Example:
            >>> picks = client.get_draft_picks()
            >>> for pick in picks[:5]:
            ...     print(f"Pick {pick.pick_no}: {pick.player_id}")
        """
        # Try to find draft_picks file
        # Could be draft_picks.json or draft_picks_{draft_id}.json
        possible_files = [
            "draft_picks.json",
            f"draft_picks_{draft_id}.json" if draft_id else None
        ]

        for filename in possible_files:
            if filename:
                filepath = self.league_dir / filename
                if filepath.exists():
                    data = self._load_json(filename)
                    return [DraftPick(**pick) for pick in data]

        # If no file found, try glob pattern
        draft_pick_files = list(self.league_dir.glob("draft_picks*.json"))
        if draft_pick_files:
            data = self._load_json(draft_pick_files[0].name)
            return [DraftPick(**pick) for pick in data]

        raise FileNotFoundError("No draft picks file found")

    def get_nfl_state(self) -> Optional[NFLState]:
        """
        Get NFL season state information.

        Returns:
            NFLState object or None if file doesn't exist

        Example:
            >>> state = client.get_nfl_state()
            >>> print(f"Week {state.week} of {state.season}")
        """
        try:
            data = self._load_json("nfl_state.json")
            return NFLState(**data)
        except FileNotFoundError:
            self.logger.warning("nfl_state.json not found")
            return None

    def get_regular_season_weeks(self) -> int:
        """
        Get number of regular season weeks.

        Uses league info to determine when playoffs start.

        Returns:
            Number of regular season weeks
        """
        info = self.get_league_info()
        return info.regular_season_weeks

    def get_team_summary(self) -> Dict[int, Dict]:
        """
        Get summary information for all teams.

        Combines roster and user data for easy access.

        Returns:
            Dictionary mapping roster_id to team summary

        Example:
            >>> summary = client.get_team_summary()
            >>> for roster_id, team in summary.items():
            ...     print(f"{team['display_name']}: {team['wins']}-{team['losses']}")
        """
        rosters = self.get_rosters()
        users = self.get_users()

        # Create user lookup
        user_map = {user.user_id: user for user in users}

        summary = {}
        for roster in rosters:
            user = user_map.get(roster.owner_id)
            summary[roster.roster_id] = {
                'roster_id': roster.roster_id,
                'owner_id': roster.owner_id,
                'display_name': user.display_name if user else 'Unknown',
                'wins': roster.wins,
                'losses': roster.losses,
                'ties': roster.ties,
                'total_points': roster.total_points,
                'points_against': roster.points_against,
                'num_players': len(roster.players)
            }

        return summary

    def __repr__(self) -> str:
        """String representation of client."""
        return f"LeagueClient(league_id='{self.league_id}')"
