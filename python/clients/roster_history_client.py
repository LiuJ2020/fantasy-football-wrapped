"""
Client for tracking roster composition over time.

Provides clean API to reconstruct a team's roster at any point in the season
by replaying draft picks and transactions chronologically.
"""

from pathlib import Path
from typing import Dict, List, Set, Optional, Tuple
import logging
from dataclasses import dataclass
from datetime import datetime

# Import config
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from clients.league_client import LeagueClient
from clients.schemas import DraftPick, Transaction


@dataclass
class RosterChange:
    """Represents a single roster change event."""
    timestamp: int
    event_type: str  # 'draft', 'add', 'drop', 'trade_acquire', 'trade_lose'
    player_id: str
    transaction_id: Optional[str] = None
    metadata: Optional[Dict] = None

    def __str__(self):
        dt = datetime.fromtimestamp(self.timestamp / 1000)
        return f"{dt.strftime('%Y-%m-%d %H:%M')} - {self.event_type}: {self.player_id}"


class RosterHistoryClient:
    """
    Provides API to reconstruct roster composition at any point in time.

    This client replays draft picks and transactions chronologically to
    determine what players were on a team's roster at a specific timestamp.

    Attributes:
        league_client: LeagueClient instance for data access
        logger: Logger instance
        _draft_picks_cache: Cached draft picks
        _transactions_cache: Cached transactions
        _roster_timeline_cache: Cache of computed roster timelines
    """

    def __init__(self, league_client: LeagueClient):
        """
        Initialize roster history client.

        Args:
            league_client: LeagueClient instance for accessing league data
        """
        self.league_client = league_client
        self.logger = logging.getLogger("RosterHistoryClient")

        # Caches
        self._draft_picks_cache: Optional[List[DraftPick]] = None
        self._transactions_cache: Optional[List[Transaction]] = None
        self._roster_timeline_cache: Dict[int, List[RosterChange]] = {}

    def _load_draft_picks(self) -> List[DraftPick]:
        """Load and cache draft picks."""
        if self._draft_picks_cache is None:
            self._draft_picks_cache = self.league_client.get_draft_picks()
            self.logger.info(f"Loaded {len(self._draft_picks_cache)} draft picks")
        return self._draft_picks_cache

    def _load_all_transactions(self) -> List[Transaction]:
        """Load and cache all transactions, sorted by timestamp."""
        if self._transactions_cache is None:
            all_transactions_by_round = self.league_client.get_transactions()

            # Flatten all transactions from all rounds
            all_transactions = []
            for round_num, transactions in all_transactions_by_round.items():
                all_transactions.extend(transactions)

            # Filter to only completed transactions and sort by timestamp
            self._transactions_cache = sorted(
                [t for t in all_transactions if t.status == 'complete' and t.created],
                key=lambda t: t.created
            )
            self.logger.info(f"Loaded {len(self._transactions_cache)} completed transactions")

        return self._transactions_cache

    def _build_roster_timeline(self, roster_id: int) -> List[RosterChange]:
        """
        Build complete timeline of roster changes for a team.

        Args:
            roster_id: Team's roster ID

        Returns:
            Chronologically sorted list of all roster changes
        """
        if roster_id in self._roster_timeline_cache:
            return self._roster_timeline_cache[roster_id]

        timeline: List[RosterChange] = []

        # 1. Add draft picks
        draft_picks = self._load_draft_picks()
        for pick in draft_picks:
            if pick.roster_id == roster_id:
                # Use draft creation time or a default early timestamp
                draft_time = self._get_draft_timestamp()
                timeline.append(RosterChange(
                    timestamp=draft_time,
                    event_type='draft',
                    player_id=pick.player_id,
                    metadata={
                        'round': pick.round,
                        'pick_no': pick.pick_no,
                        'is_keeper': pick.is_keeper
                    }
                ))

        # 2. Add transaction events
        transactions = self._load_all_transactions()
        for trans in transactions:
            # Process adds (acquisitions)
            if trans.adds:
                for player_id, acquiring_roster_id in trans.adds.items():
                    if acquiring_roster_id == roster_id:
                        event_type = 'trade_acquire' if trans.type == 'trade' else 'add'
                        timeline.append(RosterChange(
                            timestamp=trans.created,
                            event_type=event_type,
                            player_id=player_id,
                            transaction_id=trans.transaction_id,
                            metadata={
                                'transaction_type': trans.type,
                                'waiver_budget': trans.waiver_budget,
                            }
                        ))

            # Process drops (releases)
            if trans.drops:
                for player_id, dropping_roster_id in trans.drops.items():
                    if dropping_roster_id == roster_id:
                        event_type = 'trade_lose' if trans.type == 'trade' else 'drop'
                        timeline.append(RosterChange(
                            timestamp=trans.created,
                            event_type=event_type,
                            player_id=player_id,
                            transaction_id=trans.transaction_id,
                            metadata={
                                'transaction_type': trans.type,
                            }
                        ))

        # Sort chronologically
        timeline.sort(key=lambda x: x.timestamp)

        # Cache the result
        self._roster_timeline_cache[roster_id] = timeline
        self.logger.debug(f"Built timeline for roster {roster_id}: {len(timeline)} events")

        return timeline

    def _get_draft_timestamp(self) -> int:
        """Get the draft timestamp, or use a default early timestamp."""
        try:
            drafts = self.league_client.get_drafts()
            if drafts and drafts[0].start_time:
                return drafts[0].start_time
        except Exception as e:
            self.logger.warning(f"Could not get draft timestamp: {e}")

        # Default to a very early timestamp (Jan 1, 2000)
        return 946684800000

    def get_roster_at_time(
        self,
        roster_id: int,
        timestamp: int,
        include_changes: bool = False
    ) -> List[str] | Tuple[List[str], List[RosterChange]]:
        """
        Get roster composition at a specific timestamp.

        Reconstructs the roster by replaying all draft picks and transactions
        up to the specified timestamp.

        Args:
            roster_id: Team's roster ID
            timestamp: Unix timestamp in milliseconds
            include_changes: If True, also return the timeline of changes

        Returns:
            List of player IDs on roster at that time.
            If include_changes=True, returns (player_ids, changes) tuple.

        Example:
            >>> client = RosterHistoryClient(league_client)
            >>> # Get roster at specific date
            >>> roster = client.get_roster_at_time(roster_id=1, timestamp=1633046400000)
            >>> print(f"Roster had {len(roster)} players")
        """
        timeline = self._build_roster_timeline(roster_id)

        # Replay timeline up to the timestamp
        current_roster: Set[str] = set()
        changes_applied: List[RosterChange] = []

        for change in timeline:
            if change.timestamp > timestamp:
                break

            changes_applied.append(change)

            if change.event_type in ('draft', 'add', 'trade_acquire'):
                current_roster.add(change.player_id)
            elif change.event_type in ('drop', 'trade_lose'):
                current_roster.discard(change.player_id)

        player_ids = sorted(list(current_roster))

        if include_changes:
            return player_ids, changes_applied
        return player_ids

    def get_roster_changes(
        self,
        roster_id: int,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List[RosterChange]:
        """
        Get all roster changes within a time period.

        Args:
            roster_id: Team's roster ID
            start_time: Start timestamp in milliseconds (inclusive). None = from beginning
            end_time: End timestamp in milliseconds (inclusive). None = to present

        Returns:
            List of RosterChange events in the time period

        Example:
            >>> # Get all changes in October 2024
            >>> changes = client.get_roster_changes(
            ...     roster_id=1,
            ...     start_time=1696118400000,  # Oct 1, 2024
            ...     end_time=1698796799000     # Oct 31, 2024
            ... )
            >>> for change in changes:
            ...     print(change)
        """
        timeline = self._build_roster_timeline(roster_id)

        # Filter by time range
        filtered = []
        for change in timeline:
            if start_time and change.timestamp < start_time:
                continue
            if end_time and change.timestamp > end_time:
                break
            filtered.append(change)

        return filtered

    def get_roster_diff(
        self,
        roster_id: int,
        timestamp1: int,
        timestamp2: int
    ) -> Dict[str, Set[str]]:
        """
        Compare roster composition between two timestamps.

        Args:
            roster_id: Team's roster ID
            timestamp1: Earlier timestamp (milliseconds)
            timestamp2: Later timestamp (milliseconds)

        Returns:
            Dictionary with 'added', 'removed', 'unchanged' player sets

        Example:
            >>> diff = client.get_roster_diff(roster_id=1, timestamp1=t1, timestamp2=t2)
            >>> print(f"Added: {diff['added']}")
            >>> print(f"Removed: {diff['removed']}")
        """
        roster1 = set(self.get_roster_at_time(roster_id, timestamp1))
        roster2 = set(self.get_roster_at_time(roster_id, timestamp2))

        return {
            'added': roster2 - roster1,
            'removed': roster1 - roster2,
            'unchanged': roster1 & roster2
        }

    def get_all_players_rostered(
        self,
        roster_id: int,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> Set[str]:
        """
        Get all unique players who were on the roster during a time period.

        Args:
            roster_id: Team's roster ID
            start_time: Start timestamp (milliseconds). None = from beginning
            end_time: End timestamp (milliseconds). None = to present

        Returns:
            Set of all player IDs who were on the roster at any point

        Example:
            >>> all_players = client.get_all_players_rostered(roster_id=1)
            >>> print(f"Team rostered {len(all_players)} unique players this season")
        """
        changes = self.get_roster_changes(roster_id, start_time, end_time)

        players: Set[str] = set()
        for change in changes:
            if change.event_type in ('draft', 'add', 'trade_acquire'):
                players.add(change.player_id)

        return players

    def get_roster_tenure(
        self,
        roster_id: int,
        player_id: str
    ) -> List[Tuple[int, Optional[int]]]:
        """
        Get time periods when a player was on the roster.

        Args:
            roster_id: Team's roster ID
            player_id: Player ID to track

        Returns:
            List of (start_time, end_time) tuples for each stint on the roster.
            end_time is None if player is currently on roster.

        Example:
            >>> tenures = client.get_roster_tenure(roster_id=1, player_id="7564")
            >>> for start, end in tenures:
            ...     if end:
            ...         print(f"Rostered from {start} to {end}")
            ...     else:
            ...         print(f"Rostered from {start} to present")
        """
        timeline = self._build_roster_timeline(roster_id)

        tenures: List[Tuple[int, Optional[int]]] = []
        current_start: Optional[int] = None

        for change in timeline:
            if change.player_id != player_id:
                continue

            if change.event_type in ('draft', 'add', 'trade_acquire'):
                # Player acquired
                current_start = change.timestamp
            elif change.event_type in ('drop', 'trade_lose'):
                # Player released
                if current_start is not None:
                    tenures.append((current_start, change.timestamp))
                    current_start = None

        # If still on roster at end of timeline
        if current_start is not None:
            tenures.append((current_start, None))

        return tenures

    def clear_cache(self):
        """Clear all cached data."""
        self._draft_picks_cache = None
        self._transactions_cache = None
        self._roster_timeline_cache.clear()
        self.logger.info("Cleared roster history cache")

    def __repr__(self) -> str:
        """String representation of client."""
        cache_size = len(self._roster_timeline_cache)
        return f"RosterHistoryClient(cached_rosters={cache_size})"
