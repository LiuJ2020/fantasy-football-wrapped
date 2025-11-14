"""
Pydantic models for data validation and type safety.
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import List, Dict, Optional, Any


class LeagueSettings(BaseModel):
    """League settings sub-model."""
    num_teams: int = 12
    playoff_week_start: int = 15
    playoff_teams: int = 6
    waiver_type: Optional[int] = None
    trade_deadline: Optional[int] = None
    reserve_slots: int = 0


class LeagueInfo(BaseModel):
    """League metadata and settings."""
    model_config = ConfigDict(extra='allow')

    name: str
    league_id: str
    status: str
    sport: str = "nfl"
    season: str
    settings: Dict[str, Any] = Field(default_factory=dict)
    scoring_settings: Dict[str, float] = Field(default_factory=dict)
    roster_positions: List[str] = Field(default_factory=list)
    total_rosters: int = 12
    draft_id: Optional[str] = None

    @property
    def num_teams(self) -> int:
        """Get number of teams in league."""
        return self.settings.get('num_teams', self.total_rosters)

    @property
    def playoff_week_start(self) -> int:
        """Get week when playoffs start."""
        return self.settings.get('playoff_week_start', 15)

    @property
    def regular_season_weeks(self) -> int:
        """Calculate number of regular season weeks."""
        return self.playoff_week_start - 1


class User(BaseModel):
    """League user/manager."""
    model_config = ConfigDict(extra='allow')

    user_id: str
    display_name: str
    avatar: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def __hash__(self):
        """Allow User to be hashable for set operations."""
        return hash(self.user_id)

    def __eq__(self, other):
        """Compare users by user_id."""
        if isinstance(other, User):
            return self.user_id == other.user_id
        return False


class RosterSettings(BaseModel):
    """Roster settings and record."""
    wins: int = 0
    losses: int = 0
    ties: int = 0
    fpts: float = 0.0  # Total fantasy points
    fpts_against: float = 0.0
    ppts: float = 0.0  # Projected points


class Roster(BaseModel):
    """Team roster data."""
    model_config = ConfigDict(extra='allow')

    roster_id: int
    owner_id: str
    players: List[str] = Field(default_factory=list)
    starters: List[str] = Field(default_factory=list)
    reserve: List[str] = Field(default_factory=list)
    taxi: List[str] = Field(default_factory=list)
    settings: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @property
    def wins(self) -> int:
        """Get number of wins."""
        return self.settings.get('wins', 0)

    @property
    def losses(self) -> int:
        """Get number of losses."""
        return self.settings.get('losses', 0)

    @property
    def ties(self) -> int:
        """Get number of ties."""
        return self.settings.get('ties', 0)

    @property
    def total_points(self) -> float:
        """Get total fantasy points scored."""
        return float(self.settings.get('fpts', 0.0))

    @property
    def points_against(self) -> float:
        """Get total points against."""
        return float(self.settings.get('fpts_against', 0.0))


class Matchup(BaseModel):
    """Weekly matchup data."""
    model_config = ConfigDict(extra='allow')

    roster_id: int
    matchup_id: Optional[int] = None
    points: float = 0.0
    starters: List[str] = Field(default_factory=list)
    players: List[str] = Field(default_factory=list)
    starters_points: List[float] = Field(default_factory=list)
    players_points: Dict[str, float] = Field(default_factory=dict)
    custom_points: Optional[float] = None


class Transaction(BaseModel):
    """Transaction (trade, waiver, free agent)."""
    model_config = ConfigDict(extra='allow')

    transaction_id: str = Field(alias='transaction_id', default='')
    type: str  # 'trade', 'waiver', 'free_agent'
    status: str  # 'complete', 'failed', etc.
    roster_ids: List[int] = Field(default_factory=list)
    adds: Dict[str, int] = Field(default_factory=dict)  # player_id -> roster_id
    drops: Dict[str, int] = Field(default_factory=dict)  # player_id -> roster_id
    draft_picks: List[Dict[str, Any]] = Field(default_factory=list)
    waiver_budget: List[Dict[str, Any]] = Field(default_factory=list)
    settings: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created: Optional[int] = None  # Unix timestamp


class DraftPick(BaseModel):
    """Draft pick information."""
    model_config = ConfigDict(extra='allow')

    player_id: str
    picked_by: str  # user_id
    roster_id: int
    round: int
    draft_slot: int
    pick_no: int
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Draft(BaseModel):
    """Draft metadata."""
    model_config = ConfigDict(extra='allow')

    draft_id: str
    season: str
    type: str  # 'snake', 'linear', 'auction'
    status: str  # 'complete', 'in_progress', etc.
    settings: Dict[str, Any] = Field(default_factory=dict)
    slot_to_roster_id: Dict[str, int] = Field(default_factory=dict)
    draft_order: Dict[str, int] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class PlayerProjection(BaseModel):
    """Player weekly projection."""
    model_config = ConfigDict(extra='allow')

    player_id: str
    week: int
    season: str
    season_type: str = "regular"
    stats: Dict[str, float] = Field(default_factory=dict)
    points: float = 0.0


class PlayerStats(BaseModel):
    """Player actual weekly stats."""
    model_config = ConfigDict(extra='allow')

    player_id: str
    week: int
    season: str
    season_type: str = "regular"
    stats: Dict[str, float] = Field(default_factory=dict)
    points: float = 0.0


class Player(BaseModel):
    """Player information."""
    model_config = ConfigDict(extra='allow')

    player_id: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    position: Optional[str] = None
    team: Optional[str] = None
    status: Optional[str] = None
    injury_status: Optional[str] = None
    projections: Optional[Dict[str, Any]] = None
    stats: Optional[Dict[str, Any]] = None

    @property
    def full_name(self) -> str:
        """Get player's full name."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.player_id


class NFLState(BaseModel):
    """NFL season state information."""
    model_config = ConfigDict(extra='allow')

    week: int
    season: str
    season_type: str
    display_week: int
    leg: int = 0
    league_season: Optional[str] = None
    season_start_date: Optional[str] = None
    previous_season: Optional[str] = None


# Validation helper functions

def validate_week(week: int, max_week: int = 18) -> bool:
    """
    Validate week number.

    Args:
        week: Week number to validate
        max_week: Maximum valid week number

    Returns:
        True if valid

    Raises:
        ValueError: If week is invalid
    """
    if not 1 <= week <= max_week:
        raise ValueError(f"Week must be between 1 and {max_week}, got {week}")
    return True


def validate_roster_id(roster_id: int, num_teams: int = 12) -> bool:
    """
    Validate roster ID.

    Args:
        roster_id: Roster ID to validate
        num_teams: Number of teams in league

    Returns:
        True if valid

    Raises:
        ValueError: If roster_id is invalid
    """
    if not 1 <= roster_id <= num_teams:
        raise ValueError(
            f"Roster ID must be between 1 and {num_teams}, got {roster_id}"
        )
    return True
