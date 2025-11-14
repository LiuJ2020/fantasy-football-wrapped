# fantasy-football-wrapped
Tooling and a website to visualize interesting statistics about fantasy football.

## Project Structure

```
python/
├── config.py                  # Centralized configuration (data paths, API settings)
├── utils/
│   └── sleeper_fetcher.py     # Sleeper API data fetcher
├── clients/
│   ├── league_client.py       # League data API
│   ├── player_client.py       # Player data API
│   └── schemas.py             # Pydantic data models
├── core/
│   ├── registry.py            # Component registration system
│   ├── base_metric.py         # Metric base class
│   ├── base_transformer.py    # Transformer base class
│   └── pipeline.py            # Analytics pipeline orchestrator
└── example_usage.py           # Framework usage examples
```

## Configuration

The project uses centralized configuration in `python/config.py`:
- **DATA_DIR**: Root data directory (default: `data/`, override via `DATA_DIR` environment variable)
- **SLEEPER_API_BASE_URL**: Sleeper API endpoint
- **Rate limiting settings**: Gaussian distribution parameters for human-like requests

## Sleeper Data Fetcher

A Python utility to fetch and save Sleeper fantasy football league and player data.

### Installation

```bash
pip install -r requirements.txt
```

### Usage

The script can be used with either a league ID or a Sleeper username.

#### Fetch League Data Only

```bash
# Using league ID
python python/utils/sleeper_fetcher.py --league-id YOUR_LEAGUE_ID --fetch-league

# Using username
python python/utils/sleeper_fetcher.py --username YOUR_USERNAME --fetch-league
```

#### Fetch Player Data Only

```bash
python python/utils/sleeper_fetcher.py --league-id YOUR_LEAGUE_ID --fetch-players
```

Note: Player data requires league data to be fetched first (to extract player IDs).

#### Fetch Everything

```bash
# Using league ID
python python/utils/sleeper_fetcher.py --league-id YOUR_LEAGUE_ID --all

# Using username
python python/utils/sleeper_fetcher.py --username YOUR_USERNAME --all
```

#### Additional Options

- `--season YEAR`: Specify the season year when using username (default: 2025)
- `--data-dir PATH`: Specify custom data directory (default: uses `config.DATA_DIR`)
- `--no-rate-limit`: Disable rate limiting (requests sent immediately without delays)

### Data Structure

The script organizes data in the following structure:

```
data/
├── leagues/
│   └── <league_id>/
│       ├── league_info.json          # League settings and metadata
│       ├── users.json                # All league members
│       ├── rosters.json              # Team rosters with players
│       ├── nfl_state.json            # Current NFL season state
│       ├── drafts.json               # Draft metadata
│       ├── draft_picks.json          # Draft picks for all drafts
│       ├── matchups.json             # All matchups keyed by week number
│       └── transactions.json         # All transactions keyed by round number
└── players/
    └── players.json                  # All player stats/projections
```

#### File Format Examples

**matchups.json**: Matchups organized by week
```json
{
  "1": [...],  // Week 1 matchups
  "2": [...],  // Week 2 matchups
  ...
}
```

**transactions.json**: Transactions organized by round
```json
{
  "1": [...],  // Round 1 transactions
  "2": [...],  // Round 2 transactions
  ...
}
```

#### Design Decisions

**League Data**: Organized into separate files by data type to allow easier querying without loading everything. Matchups and transactions are consolidated into single JSON files with week/round mappings for easier querying by time period.

**Player Data**: All player information consolidated into one JSON file since player data is typically queried together, keeping the file structure simple.

**Rate Limiting**: By default, uses Gaussian distribution (mean: 2s, stddev: 0.5s) to create human-like request patterns. Can be disabled with `--no-rate-limit` flag.

### Examples

```bash
# Fetch all data for a specific league
python python/utils/sleeper_fetcher.py --league-id 123456789 --all

# Fetch leagues for a user and get all data
python python/utils/sleeper_fetcher.py --username myusername --all --season 2025

# Fetch only league data for a different season
python python/utils/sleeper_fetcher.py --username myusername --fetch-league --season 2024

# Fetch data without rate limiting (faster but less human-like)
python python/utils/sleeper_fetcher.py --league-id 123456789 --all --no-rate-limit

# Use custom data directory
export DATA_DIR="/path/to/custom/data"
python python/utils/sleeper_fetcher.py --league-id 123456789 --all
```
