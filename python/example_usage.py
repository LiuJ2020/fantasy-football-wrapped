"""
Example usage of the Fantasy Football Analytics framework.

This script demonstrates:
1. Creating data clients
2. Building a simple transformer
3. Creating a basic metric
4. Running everything through the pipeline

Run this after fetching league data with utils/sleeper_fetcher.py
"""

import logging
import pandas as pd
from typing import Dict, Any, List

# Import core framework
from core.registry import registry, MetricCategory
from core.base_metric import BaseMetric, MetricResult
from core.base_transformer import BaseTransformer
from core.pipeline import AnalyticsPipeline

# Import clients
from clients.league_client import LeagueClient
from clients.player_client import PlayerClient


# Example 1: Create a Simple Transformer
# --------------------------------------

@registry.register_transformer(name="weekly_scores")
class WeeklyScoresTransformer(BaseTransformer):
    """
    Transforms matchup data into a clean DataFrame of weekly scores.

    This is a simple example that shows how to:
    - Use data clients to read JSON data
    - Transform raw data into a structured format
    - Return data ready for metric calculations
    """

    def transform(self) -> pd.DataFrame:
        """
        Create DataFrame with weekly scores for each team.

        Returns:
            DataFrame with columns: week, roster_id, points, matchup_id
        """
        # Get league client from clients dict
        league_client = self.clients['league']

        # Get all matchups
        all_matchups = league_client.get_matchups()

        # Build list of records
        records = []
        for week, matchups in all_matchups.items():
            for matchup in matchups:
                records.append({
                    'week': week,
                    'roster_id': matchup.roster_id,
                    'points': matchup.points,
                    'matchup_id': matchup.matchup_id
                })

        # Convert to DataFrame
        df = pd.DataFrame(records)

        print(f"✓ Transformed {len(df)} matchup records")
        return df


# Example 2: Create a Simple Metric
# ----------------------------------

@registry.register_metric(
    name="average_weekly_score",
    category=MetricCategory.TEAM,
    dependencies=["weekly_scores"]
)
class AverageWeeklyScoreMetric(BaseMetric):
    """
    Calculate average weekly score for each team.

    This demonstrates:
    - Using transformed data from a transformer
    - Performing calculations with pandas
    - Returning results in standardized format
    """

    @classmethod
    def get_required_data(cls) -> List[str]:
        """This metric needs the weekly_scores transformer."""
        return ["weekly_scores"]

    def calculate(self, data: Dict[str, Any]) -> MetricResult:
        """
        Calculate average weekly points for each team.

        Args:
            data: Dict containing 'weekly_scores' DataFrame

        Returns:
            MetricResult with team averages
        """
        self.validate_inputs(data)

        # Get the transformed data
        weekly_scores = data['weekly_scores']

        # Calculate average by team
        team_averages = weekly_scores.groupby('roster_id')['points'].agg([
            ('avg_points', 'mean'),
            ('total_points', 'sum'),
            ('games_played', 'count'),
            ('max_score', 'max'),
            ('min_score', 'min')
        ]).reset_index()

        # Sort by average (best to worst)
        team_averages = team_averages.sort_values('avg_points', ascending=False)

        print(f"✓ Calculated averages for {len(team_averages)} teams")

        return MetricResult(
            metric_name=self._metric_name,
            value=team_averages,
            metadata={
                'league_avg': weekly_scores['points'].mean(),
                'league_high': weekly_scores['points'].max(),
                'league_low': weekly_scores['points'].min(),
                'total_weeks': weekly_scores['week'].nunique()
            },
            visualization_hint='bar_chart'
        )


# Example 3: Create a More Complex Metric (with Team Names)
# ----------------------------------------------------------

@registry.register_transformer(name="team_info")
class TeamInfoTransformer(BaseTransformer):
    """Add team names and manager info to make results more readable."""

    def transform(self) -> pd.DataFrame:
        """
        Create DataFrame mapping roster_id to team information.

        Returns:
            DataFrame with roster_id, owner_id, display_name, wins, losses
        """
        league_client = self.clients['league']

        # Get rosters and users
        rosters = league_client.get_rosters()
        users = league_client.get_users()

        # Create user lookup
        user_map = {user.user_id: user.display_name for user in users}

        # Build team info
        team_data = []
        for roster in rosters:
            team_data.append({
                'roster_id': roster.roster_id,
                'owner_id': roster.owner_id,
                'display_name': user_map.get(roster.owner_id, 'Unknown'),
                'wins': roster.wins,
                'losses': roster.losses,
                'total_points': roster.total_points
            })

        df = pd.DataFrame(team_data)
        print(f"✓ Loaded info for {len(df)} teams")
        return df


@registry.register_metric(
    name="team_rankings",
    category=MetricCategory.TEAM,
    dependencies=["weekly_scores", "team_info"]
)
class TeamRankingsMetric(BaseMetric):
    """
    Create comprehensive team rankings with names.

    Shows how to use multiple transformers in a single metric.
    """

    @classmethod
    def get_required_data(cls) -> List[str]:
        return ["weekly_scores", "team_info"]

    def calculate(self, data: Dict[str, Any]) -> MetricResult:
        """Calculate team rankings with names."""
        self.validate_inputs(data)

        weekly_scores = data['weekly_scores']
        team_info = data['team_info']

        # Calculate stats
        team_stats = weekly_scores.groupby('roster_id')['points'].agg([
            ('avg_points', 'mean'),
            ('total_points', 'sum'),
            ('games', 'count')
        ]).reset_index()

        # Merge with team info
        rankings = team_stats.merge(team_info, on='roster_id')

        # Add rankings
        rankings['rank_by_avg'] = rankings['avg_points'].rank(ascending=False)
        rankings['rank_by_total'] = rankings['total_points_x'].rank(ascending=False)

        # Sort by average points
        rankings = rankings.sort_values('avg_points', ascending=False)

        # Select and order columns
        rankings = rankings[[
            'rank_by_avg', 'display_name', 'avg_points', 'total_points_x',
            'games', 'wins', 'losses'
        ]]

        print(f"✓ Created rankings for {len(rankings)} teams")

        return MetricResult(
            metric_name=self._metric_name,
            value=rankings,
            metadata={
                'top_team': rankings.iloc[0]['display_name'],
                'top_avg': float(rankings.iloc[0]['avg_points']),
            },
            visualization_hint='leaderboard'
        )


# Main Example Runner
# -------------------

def main():
    """
    Main example demonstrating the framework.
    """
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s - %(message)s'
    )

    print("\n" + "="*60)
    print("Fantasy Football Analytics Framework - Example")
    print("="*60 + "\n")

    # Note: Replace this with an actual league ID from your data
    # You need to run utils/sleeper_fetcher.py first to have data available
    league_id = "1257426167535779840"

    print("Step 1: Initialize Data Clients")
    print("-" * 40)

    try:
        # Create clients (uses config.DATA_DIR by default)
        league_client = LeagueClient(league_id=league_id)
        player_client = PlayerClient()

        # Test client functionality
        league_info = league_client.get_league_info()
        print(f"✓ Loaded league: {league_info.name}")
        print(f"  - Season: {league_info.season}")
        print(f"  - Teams: {league_info.num_teams}")
        print(f"  - Regular season weeks: {league_info.regular_season_weeks}")

        users = league_client.get_users()
        print(f"✓ Loaded {len(users)} managers")

    except ValueError as e:
        print(f"\n❌ Error: {e}")
        print("\nTo run this example:")
        print("1. Update the league_id variable above")
        print("2. Run: python utils/sleeper_fetcher.py --league-id YOUR_LEAGUE_ID --all")
        print("3. Then run this example script again")
        return

    print("\n" + "Step 2: Create Analytics Pipeline")
    print("-" * 40)

    # Create pipeline with clients
    clients = {
        'league': league_client,
        'player': player_client
    }

    pipeline = AnalyticsPipeline(clients=clients, log_level=logging.WARNING)
    print("✓ Pipeline initialized")

    print("\n" + "Step 3: Run Transformers")
    print("-" * 40)

    # Run transformers manually (optional - pipeline auto-runs them)
    weekly_scores = pipeline.run_transformer("weekly_scores")
    print(f"  Weekly scores shape: {weekly_scores.shape}")

    team_info = pipeline.run_transformer("team_info")
    print(f"  Team info shape: {team_info.shape}")

    print("\n" + "Step 4: Calculate Metrics")
    print("-" * 40)

    # Calculate individual metrics
    avg_score = pipeline.run_metric("average_weekly_score")
    print("\nAverage Weekly Score Results:")
    print(avg_score.value.head())
    print(f"\nLeague average: {avg_score.metadata['league_avg']:.2f} points/week")

    # Calculate rankings
    rankings = pipeline.run_metric("team_rankings")
    print("\n" + "Team Rankings:")
    print(rankings.value.to_string(index=False))

    print("\n" + "Step 5: Pipeline Summary")
    print("-" * 40)

    summary = pipeline.get_execution_summary()
    print(f"Transformers run: {summary['transformers_run']}")
    print(f"Metrics calculated: {summary['metrics_calculated']}")
    print(f"Transformer names: {summary['transformer_names']}")
    print(f"Metric names: {summary['metric_names']}")

    print("\n" + "="*60)
    print("Example completed successfully!")
    print("="*60 + "\n")

    print("Next steps:")
    print("- Create more transformers in python/transformers/")
    print("- Create more metrics in python/metrics/")
    print("- All registered components are automatically available")
    print("- No need to modify core code!")


if __name__ == "__main__":
    main()
