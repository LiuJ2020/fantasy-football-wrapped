"""
Configuration constants for the Fantasy Football Analytics project.

This module centralizes all configuration values used throughout the codebase,
making it easy to modify paths and settings in one place.
"""

from pathlib import Path
import os

# Project root directory (parent of python/)
PROJECT_ROOT = Path(__file__).parent.parent.resolve()

# Data directory - can be overridden by DATA_DIR environment variable
DATA_DIR = Path(os.getenv("DATA_DIR", PROJECT_ROOT / "data")).resolve()

# Sub-directories
LEAGUES_DIR = DATA_DIR / "leagues"
PLAYERS_DIR = DATA_DIR / "players"

# Sleeper API Configuration
SLEEPER_API_BASE_URL = "https://api.sleeper.app/v1"
SLEEPER_API_RATE_LIMIT_MEAN = 2.0  # seconds
SLEEPER_API_RATE_LIMIT_STDDEV = 0.5  # seconds

# Default values
DEFAULT_SEASON = "2024"
DEFAULT_MAX_WEEK = 18
DEFAULT_NUM_TEAMS = 12


def ensure_data_directories():
    """
    Ensure all required data directories exist.
    Creates them if they don't exist.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LEAGUES_DIR.mkdir(parents=True, exist_ok=True)
    PLAYERS_DIR.mkdir(parents=True, exist_ok=True)


def get_league_dir(league_id: str) -> Path:
    """
    Get the directory path for a specific league.

    Args:
        league_id: Sleeper league ID

    Returns:
        Path to league directory
    """
    return LEAGUES_DIR / league_id


def get_league_file(league_id: str, filename: str) -> Path:
    """
    Get the full path to a league data file.

    Args:
        league_id: Sleeper league ID
        filename: Name of the file (e.g., 'rosters.json')

    Returns:
        Path to the file
    """
    return get_league_dir(league_id) / filename


def get_players_file() -> Path:
    """
    Get the path to the players data file.

    Returns:
        Path to players.json
    """
    return PLAYERS_DIR / "players.json"
