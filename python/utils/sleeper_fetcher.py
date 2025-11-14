#!/usr/bin/env python3
"""
Sleeper Fantasy Football Data Fetcher

This script fetches league and player data from the Sleeper API and saves it
in a structured JSON format for later analysis.
"""

import argparse
import json
import logging
import os
import random
import sys
import time
from pathlib import Path
from typing import Dict, List, Set, Optional, Any

import requests
from retry import retry

# Import configuration
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (
    DATA_DIR,
    LEAGUES_DIR,
    PLAYERS_DIR,
    SLEEPER_API_BASE_URL,
    SLEEPER_API_RATE_LIMIT_MEAN,
    SLEEPER_API_RATE_LIMIT_STDDEV,
    ensure_data_directories,
)


class SleeperAPIClient:
    """Client for interacting with the Sleeper API."""

    def __init__(self, rate_limit_enabled: bool = True):
        self.session = requests.Session()
        self.last_request_time = 0
        self.rate_limit_enabled = rate_limit_enabled
        self.logger = logging.getLogger("SleeperAPIClient")

    def _rate_limit(self):
        """Apply human-like rate limiting with Gaussian distribution."""
        if not self.rate_limit_enabled:
            return

        elapsed = time.time() - self.last_request_time
        # Generate a delay from Gaussian distribution, ensuring it's positive
        delay = max(0.1, random.gauss(SLEEPER_API_RATE_LIMIT_MEAN, SLEEPER_API_RATE_LIMIT_STDDEV))

        if elapsed < delay:
            sleep_time = delay - elapsed
            self.logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
            time.sleep(sleep_time)

        self.last_request_time = time.time()

    @retry(
        exceptions=requests.exceptions.RequestException,
        tries=5,
        delay=2,
        backoff=2,
        max_delay=30,
    )
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Any:
        """Make a GET request to the Sleeper API with exponential retry."""
        self._rate_limit()
        url = f"{SLEEPER_API_BASE_URL}{endpoint}"

        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Error fetching {endpoint}: {e}")
            raise  # Re-raise to trigger retry

    def get_user(self, username: str) -> Optional[Dict]:
        """Get user information by username."""
        return self._make_request(f"/v1/user/{username}")

    def get_user_leagues(
        self, user_id: str, sport: str = "nfl", season: str = "2024"
    ) -> Optional[List[Dict]]:
        """Get all leagues for a user in a given season."""
        return self._make_request(f"/v1/user/{user_id}/leagues/{sport}/{season}")

    def get_league(self, league_id: str) -> Optional[Dict]:
        """Get league information."""
        return self._make_request(f"/v1/league/{league_id}")

    def get_league_users(self, league_id: str) -> Optional[List[Dict]]:
        """Get all users in a league."""
        return self._make_request(f"/v1/league/{league_id}/users")

    def get_league_rosters(self, league_id: str) -> Optional[List[Dict]]:
        """Get all rosters in a league."""
        return self._make_request(f"/v1/league/{league_id}/rosters")

    def get_league_matchups(self, league_id: str, week: int) -> Optional[List[Dict]]:
        """Get matchups for a specific week."""
        return self._make_request(f"/v1/league/{league_id}/matchups/{week}")

    def get_league_transactions(
        self, league_id: str, round_num: int
    ) -> Optional[List[Dict]]:
        """Get transactions for a specific round."""
        return self._make_request(f"/v1/league/{league_id}/transactions/{round_num}")

    def get_nfl_state(self) -> Optional[Dict]:
        """Get current NFL season state."""
        return self._make_request("/v1/state/nfl")

    def get_league_drafts(self, league_id: str) -> Optional[List[Dict]]:
        """Get all drafts for a league."""
        return self._make_request(f"/v1/league/{league_id}/drafts")

    def get_draft_picks(self, draft_id: str) -> Optional[List[Dict]]:
        """Get all picks for a draft."""
        return self._make_request(f"/v1/draft/{draft_id}/picks")

    def get_player_projections(self, player_id: str, params: Dict) -> Optional[Dict]:
        """Get player projections."""
        return self._make_request(f"/projections/nfl/player/{player_id}", params=params)

    def get_player_stats(self, player_id: str, params: Dict) -> Optional[Dict]:
        """Get player stats."""
        return self._make_request(f"/stats/nfl/player/{player_id}", params=params)


class SleeperDataFetcher:
    """Fetches and saves Sleeper fantasy football data."""

    def __init__(self, data_dir: Optional[str] = None, rate_limit_enabled: bool = True):
        self.client = SleeperAPIClient(rate_limit_enabled=rate_limit_enabled)

        # Use config DATA_DIR if not specified
        if data_dir is None:
            self.data_dir = DATA_DIR
            self.leagues_dir = LEAGUES_DIR
            self.players_dir = PLAYERS_DIR
        else:
            # Allow override for custom data directory
            self.data_dir = Path(data_dir)
            self.leagues_dir = self.data_dir / "leagues"
            self.players_dir = self.data_dir / "players"

        self.logger = logging.getLogger("SleeperDataFetcher")

        # Ensure directories exist
        ensure_data_directories()

        # Player API parameters
        self.player_params = {
            "season_type": "regular",
            "season": "2025",
            "grouping": "week",
            "Authorization": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhdmF0YXIiOiI1NzhjNmIyNTNkZDdiNGJhYjQ1MzgyZTFhZjEwMjIwNCIsImRpc3BsYXlfbmFtZSI6InNuYWt1YiIsImV4cCI6MTc4ODU3MzI2NywiaWF0IjoxNzU3MDM3MjY3LCJpc19ib3QiOmZhbHNlLCJpc19tYXN0ZXIiOmZhbHNlLCJyZWFsX25hbWUiOm51bGwsInVzZXJfaWQiOjEyNjA0ODY1NTMwMzQwNTE1ODQsInZhbGlkXzJmYSI6InBob25lIn0.7JOqcf2sz18AC0VU0vSkDG0ru6zm-mSJB9boKygumfk",
        }

    def _ensure_dir(self, path: Path):
        """Ensure a directory exists."""
        path.mkdir(parents=True, exist_ok=True)

    def _save_json(self, data: Any, filepath: Path):
        """Save data as JSON to a file."""
        self._ensure_dir(filepath.parent)
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)
        self.logger.info(f"Saved: {filepath}")

    def get_league_id_from_username(
        self, username: str, season: str = "2024"
    ) -> Optional[str]:
        """Get league IDs for a username."""
        self.logger.info(f"Fetching user information for: {username}")
        user = self.client.get_user(username)

        if not user:
            self.logger.error(f"User '{username}' not found")
            return None

        user_id = user.get("user_id")
        self.logger.info(f"Found user: {user.get('display_name')} (ID: {user_id})")

        self.logger.info(f"Fetching leagues for season {season}...")
        leagues = self.client.get_user_leagues(user_id, season=season)

        if not leagues:
            self.logger.warning(f"No leagues found for user in season {season}")
            return None

        self.logger.info(f"\nFound {len(leagues)} league(s):")
        for i, league in enumerate(leagues, 1):
            self.logger.info(
                f"{i}. {league.get('name')} (ID: {league.get('league_id')})"
            )

        # Return the first league ID (could be extended to let user choose)
        return leagues[0].get("league_id")

    def fetch_league_data(self, league_id: str) -> Dict[str, Any]:
        """Fetch all league-related data."""
        self.logger.info(f"\n{'='*60}")
        self.logger.info(f"Fetching league data for: {league_id}")
        self.logger.info(f"{'='*60}\n")

        league_dir = self.leagues_dir / league_id
        self._ensure_dir(league_dir)

        # Get NFL state to determine number of weeks
        self.logger.info("Fetching NFL state...")
        nfl_state = self.client.get_nfl_state()
        if nfl_state:
            self._save_json(nfl_state, league_dir / "nfl_state.json")
            current_week = nfl_state.get("week", 18)
            season = nfl_state.get("season", "2024")
        else:
            current_week = 18  # Default to full season
            season = "2024"

        # Get league info
        self.logger.info("Fetching league information...")
        league_info = self.client.get_league(league_id)
        if league_info:
            self._save_json(league_info, league_dir / "league_info.json")
            # Get settings from league info if available
            settings = league_info.get("settings", {})
            playoff_week_start = settings.get("playoff_week_start", 15)
        else:
            self.logger.error("Failed to fetch league info")
            return {}

        # Get users
        self.logger.info("Fetching league users...")
        users = self.client.get_league_users(league_id)
        if users:
            self._save_json(users, league_dir / "users.json")

        # Get rosters
        self.logger.info("Fetching rosters...")
        rosters = self.client.get_league_rosters(league_id)
        if rosters:
            self._save_json(rosters, league_dir / "rosters.json")

        # Get matchups for all weeks in regular season
        # Determine number of regular season weeks
        regular_season_weeks = min(playoff_week_start - 1, current_week)

        self.logger.info(f"Fetching matchups for weeks 1-{regular_season_weeks}...")
        all_matchups = {}
        for week in range(1, regular_season_weeks + 1):
            self.logger.info(f"  Week {week}...")
            matchups = self.client.get_league_matchups(league_id, week)
            if matchups:
                all_matchups[str(week)] = matchups

        # Save all matchups in a single file
        if all_matchups:
            self._save_json(all_matchups, league_dir / "matchups.json")

        # Get transactions for all rounds in regular season
        self.logger.info(
            f"Fetching transactions for rounds 1-{regular_season_weeks}..."
        )
        all_transactions = {}
        for round_num in range(1, regular_season_weeks + 1):
            self.logger.info(f"  Round {round_num}...")
            transactions = self.client.get_league_transactions(league_id, round_num)
            if transactions:
                all_transactions[str(round_num)] = transactions

        # Save all transactions in a single file
        if all_transactions:
            self._save_json(all_transactions, league_dir / "transactions.json")

        # Get drafts
        self.logger.info("Fetching draft information...")
        drafts = self.client.get_league_drafts(league_id)
        if drafts:
            self._save_json(drafts, league_dir / "drafts.json")

            # Get picks for each draft
            for draft in drafts:
                draft_id = draft.get("draft_id")
                if draft_id:
                    self.logger.info(f"Fetching picks for draft {draft_id}...")
                    picks = self.client.get_draft_picks(draft_id)
                    if picks:
                        self._save_json(picks, league_dir / f"draft_picks.json")

        self.logger.info(f"\n{'='*60}")
        self.logger.info(f"League data fetch complete!")
        self.logger.info(f"{'='*60}\n")

        return {
            "league_info": league_info,
            "users": users,
            "rosters": rosters,
            "nfl_state": nfl_state,
        }

    def extract_unique_players(self, league_id: str) -> Set[str]:
        """Extract all unique player IDs from league data."""
        self.logger.info("Extracting unique player IDs from league data...")

        league_dir = self.leagues_dir / league_id
        player_ids = set()

        # From rosters
        rosters_file = league_dir / "rosters.json"
        if rosters_file.exists():
            with open(rosters_file) as f:
                rosters = json.load(f)
                for roster in rosters:
                    if roster.get("players"):
                        player_ids.update(roster["players"])
                    if roster.get("starters"):
                        player_ids.update(roster["starters"])

        # From matchups
        matchups_file = league_dir / "matchups.json"
        if matchups_file.exists():
            with open(matchups_file) as f:
                all_matchups = json.load(f)
                for week_num, matchups in all_matchups.items():
                    for matchup in matchups:
                        if matchup.get("players"):
                            player_ids.update(matchup["players"])
                        if matchup.get("starters"):
                            player_ids.update(matchup["starters"])

        # From transactions
        transactions_file = league_dir / "transactions.json"
        if transactions_file.exists():
            with open(transactions_file) as f:
                all_transactions = json.load(f)
                for round_num, transactions in all_transactions.items():
                    for trans in transactions:
                        if trans.get("adds"):
                            player_ids.update(trans["adds"].keys())
                        if trans.get("drops"):
                            player_ids.update(trans["drops"].keys())

        # From draft picks
        for draft_picks_file in league_dir.glob("draft_picks_*.json"):
            with open(draft_picks_file) as f:
                picks = json.load(f)
                for pick in picks:
                    if pick.get("player_id"):
                        player_ids.add(pick["player_id"])

        # Remove None values
        player_ids.discard(None)
        player_ids.discard("")

        self.logger.info(f"Found {len(player_ids)} unique players")
        return player_ids

    def fetch_player_data(self, player_ids: Set[str]):
        """Fetch stats and projections for all players."""
        self.logger.info(f"\n{'='*60}")
        self.logger.info(f"Fetching player data for {len(player_ids)} players")
        self.logger.info(f"{'='*60}\n")

        # Load existing player data if it exists
        players_file = self.players_dir / "players.json"
        players_data = {}
        if players_file.exists():
            self.logger.info(f"Loading existing player data from {players_file}")
            with open(players_file) as f:
                players_data = json.load(f)
            self.logger.info(f"Loaded data for {len(players_data)} existing players")

        total = len(player_ids)

        for idx, player_id in enumerate(player_ids, 1):
            self.logger.info(f"[{idx}/{total}] Fetching data for player {player_id}...")

            player_info = {"player_id": player_id, "projections": None, "stats": None}

            # Get projections
            projections = self.client.get_player_projections(
                player_id, self.player_params
            )
            if projections:
                player_info["projections"] = projections

            # Get stats
            stats = self.client.get_player_stats(player_id, self.player_params)
            if stats:
                player_info["stats"] = stats

            players_data[player_id] = player_info

        # Save consolidated player data (merged with existing data)
        self.logger.info(
            f"Saving data for {len(players_data)} total players (including existing)"
        )
        self._save_json(players_data, players_file)

        self.logger.info(f"\n{'='*60}")
        self.logger.info(f"Player data fetch complete!")
        self.logger.info(f"{'='*60}\n")


def main():
    logger = logging.getLogger("SleeperFetcher")
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Fetch Sleeper fantasy football league and player data"
    )

    # Input: league ID or username
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--league-id", type=str, help="Sleeper league ID")
    input_group.add_argument(
        "--username", type=str, help="Sleeper username (will fetch their leagues)"
    )

    # Season for username lookup
    parser.add_argument(
        "--season", type=str, default="2025", help="NFL season year (default: 2025)"
    )

    # Fetch flags
    parser.add_argument("--fetch-league", action="store_true", help="Fetch league data")
    parser.add_argument(
        "--fetch-players", action="store_true", help="Fetch player data"
    )
    parser.add_argument(
        "--all", action="store_true", help="Fetch both league and player data"
    )

    # Data directory
    parser.add_argument(
        "--data-dir",
        type=str,
        default=None,
        help="Directory to save data (default: uses config.DATA_DIR)",
    )

    # Rate limiting
    parser.add_argument(
        "--no-rate-limit",
        action="store_true",
        help="Disable rate limiting (requests will be sent immediately)",
    )

    args = parser.parse_args()

    # Validate fetch flags
    if not (args.fetch_league or args.fetch_players or args.all):
        parser.error("Must specify --fetch-league, --fetch-players, or --all")

    # Determine what to fetch
    fetch_league = args.all or args.fetch_league
    fetch_players = args.all or args.fetch_players

    # Initialize fetcher
    rate_limit_enabled = not args.no_rate_limit
    if not rate_limit_enabled:
        logger.warning("Rate limiting is disabled - requests will be sent immediately")
    fetcher = SleeperDataFetcher(
        data_dir=args.data_dir, rate_limit_enabled=rate_limit_enabled
    )

    # Get league ID
    league_id = args.league_id
    if args.username:
        league_id = fetcher.get_league_id_from_username(args.username, args.season)
        if not league_id:
            logger.error("Failed to get league ID from username")
            sys.exit(1)

    logger.info(f"\nUsing league ID: {league_id}\n")

    # Fetch league data
    if fetch_league:
        fetcher.fetch_league_data(league_id)

    # Fetch player data
    if fetch_players:
        # Extract player IDs (requires league data to be fetched)
        player_ids = fetcher.extract_unique_players(league_id)
        if player_ids:
            fetcher.fetch_player_data(player_ids)
        else:
            logger.error(
                "No player IDs found. Make sure league data has been fetched first."
            )
            sys.exit(1)

    logger.info("\n✓ All operations completed successfully!")


if __name__ == "__main__":
    main()
