# Fantasy Football Wrapped - TODO

## Phase 1: Core Superlatives (MVP)

### <� Luckiest/Unluckiest Manager
**Priority**: High
**Complexity**: Low
**Data Needed**: Matchups (weekly scores)

**Metrics**:
- [ ] Expected Wins vs Actual Wins
  - For each week, compare team's score to every other team's score
  - Expected Win % = (# of teams you outscored) / (league size  1)
  - Luck Factor = Actual Wins  Expected Wins
- [ ] Opponent Undershoot
  - Opponent's projected score  opponent's actual score
- [ ] Manager Overshoot
  - Manager's projected score  actual score differential

**Implementation**:
- [ ] Create `LuckAnalysisTransformer`
- [ ] Create `ExpectedWinsMetric`
- [ ] Create `LuckFactorMetric`

**Visualization**:
- [ ] Bar chart showing actual record vs expected record with delta
- [ ] "Should be X-Y based on points scored"

---

### <� Best Manager (Optimal Lineup Efficiency)
**Priority**: High
**Complexity**: Medium
**Data Needed**: Matchups (starters vs players_points)

**Metrics**:
- [ ] Weekly optimal score vs actual score
- [ ] Season-long efficiency %
- [ ] Points left on bench
- [ ] Avoided Points Left on Bench (lower = better manager)

**Implementation**:
- [ ] Create `OptimalLineupTransformer`
- [ ] Create `LineupEfficiencyMetric`
- [ ] Create `BenchPointsMetric`

**Visualization**:
- [ ] Weekly line chart showing optimal vs actual
- [ ] Efficiency heatmap by week
- [ ] Total points left on bench comparison

---

### =� Schedule Luck (Easiest/Hardest Path)
**Priority**: High
**Complexity**: Low
**Data Needed**: Matchups (opponent scores)

**Metrics**:
- [ ] Average opponent score
- [ ] Schedule Difficulty Index (Z-score normalization)
- [ ] "Would be X-Y vs league average schedule"
- [ ] Expected Wins vs Schedule Neutral Wins

**Implementation**:
- [ ] Create `ScheduleStrengthTransformer`
- [ ] Create `OpponentDifficultyMetric`
- [ ] Create `ScheduleAdjustedRecordMetric`

**Visualization**:
- [ ] Schedule strength chart compared to league average
- [ ] Week-by-week opponent difficulty timeline

---

### =� Best Drafter
**Priority**: High
**Complexity**: Medium
**Data Needed**: Draft picks + player season performance

**Metrics**:
- [ ] Value Over Draft Position (VODP)
  - Compare player's season projection at draft vs actual
  - Weight by pick capital (early rounds matter more)
- [ ] Points-per-Draft-Capital
  - (Total Actual Points) / (ADP Value Curve)
- [ ] Bust rate by round
- [ ] "Hidden gems" (late round stars)

**Implementation**:
- [ ] Create `DraftValueTransformer`
- [ ] Create `ValueOverDraftPositionMetric`
- [ ] Create `DraftEfficiencyMetric`

**Visualization**:
- [ ] Draft board heat map with player performance overlays
- [ ] Round-by-round value extraction
- [ ] Best/worst picks by team

---

## Phase 2: Enhanced Analytics

### =Q Waiver Wire King
**Priority**: Medium
**Complexity**: Medium
**Data Needed**: Transactions (type='waiver' or 'free_agent')

**Metrics**:
- [ ] Points scored by waiver pickups
- [ ] Best pickup of season
- [ ] FAAB efficiency (points gained / FAAB spent)
- [ ] Waiver Efficiency (points gained / # of pickups)
- [ ] Activity Counter (volume measure)

**Implementation**:
- [ ] Create `WaiverAnalysisTransformer`
- [ ] Create `WaiverPointsMetric`
- [ ] Create `WaiverEfficiencyMetric`

**Visualization**:
- [ ] Timeline of pickups with impact scoring
- [ ] Top 10 pickups of the season
- [ ] FAAB spending efficiency scatter plot

---

### =� Most Consistent/Volatile Team
**Priority**: Medium
**Complexity**: Low
**Data Needed**: Weekly scores

**Metrics**:
- [ ] Score Variance / Standard Deviation
- [ ] Coefficient of Variation
- [ ] Consistency Index (mean absolute error from projection)
- [ ] Boom/Bust weeks count

**Implementation**:
- [ ] Create `VolatilityTransformer`
- [ ] Create `ConsistencyMetric`
- [ ] Create `VolatilityMetric`

**Visualization**:
- [ ] Weekly score variance chart
- [ ] "Predictability index"
- [ ] Distribution of weekly scores

---

### <� Most Injured / "Snakebit" Team
**Priority**: Medium
**Complexity**: Medium
**Data Needed**: Player status from player data

**Metrics**:
- [ ] Lost Player Value
  - Expected ROS projection (before injury)  actual ROS points
- [ ] Weeks Lost to Expected Starters
  - Count weeks where normal starter produced <10% of projection
- [ ] Days spent on IR comparison

**Implementation**:
- [ ] Create `InjuryImpactTransformer`
- [ ] Create `InjuryLuckMetric`

**Visualization**:
- [ ] Injury timeline by team
- [ ] Total projected value lost to injury

---

### =� Best/Worst Trader
**Priority**: Medium
**Complexity**: High
**Data Needed**: Transactions (type='trade')

**Metrics**:
- [ ] Post-Trade Value Delta
  - � = Actual ROS Points  ROS Projected Points (at time of trade)
  - Total team � = sum of all received  sum of all sent
- [ ] Wins Added or Lost by Trade
  - Attribute weekly points gained/lost from trade

**Implementation**:
- [ ] Create `TradeAnalysisTransformer`
- [ ] Create `TradeValueMetric`

**Visualization**:
- [ ] Trade tree with outcomes
- [ ] Before/after trade performance

---

### =� Heartbreaker/Blowout Stats
**Priority**: Medium
**Complexity**: Low
**Data Needed**: Matchups (margin of victory)

**Metrics**:
- [ ] Most close losses (<5 points)
- [ ] Most close wins
- [ ] Biggest blowout win
- [ ] Biggest blowout loss
- [ ] Average margin of victory

**Implementation**:
- [ ] Create `MarginAnalysisTransformer`
- [ ] Create `CloseGameMetric`

**Visualization**:
- [ ] Distribution of margin of victory
- [ ] Close game record

---

## Phase 3: Advanced & Fun Stats

### =� Best/Worst In-Season Improver
**Priority**: Low
**Complexity**: Medium
**Data Needed**: Weekly scores

**Metrics**:
- [ ] Split Season Comparison (first half vs second half)
- [ ] Trendline Slope
  - Regression of weekly points � slope > 0 = upward improvement

**Implementation**:
- [ ] Create `TrendAnalysisTransformer`
- [ ] Create `SeasonTrendMetric`

**Visualization**:
- [ ] Trend line of weekly scores
- [ ] Split season performance comparison

---

### <� Projection Over/Underachiever
**Priority**: Low
**Complexity**: High
**Data Needed**: Player projections vs actuals

**Metrics**:
- [ ] Total Score Delta (Sum of Actual  Projected)
- [ ] Wins Above Projection
  - Simulate matchups using projected totals
- [ ] Projection accuracy by position

**Implementation**:
- [ ] Create `ProjectionAnalysisTransformer`
- [ ] Create `ProjectionAccuracyMetric`

**Visualization**:
- [ ] Projected vs actual points scatter plot
- [ ] Week-by-week projection accuracy

---

### =� Highest "True Strength" Team
**Priority**: Low
**Complexity**: Medium
**Data Needed**: Matchups (all-play scenarios)

**Metrics**:
- [ ] All-Play Win %
  - Record vs all league teams each week
- [ ] Points Above Expectation
  - Actual weekly scores  projected scores
- [ ] True Power Rating
  - Composite: 40% all-play win %, 40% average score, 20% projection accuracy

**Implementation**:
- [ ] Create `TrueStrengthTransformer`
- [ ] Create `AllPlayRecordMetric`
- [ ] Create `PowerRatingMetric`

**Visualization**:
- [ ] All-play record matrix
- [ ] True strength rankings vs actual standings

---

## Creative/Fun Superlatives

### >� "The Bench Warmer"
**Priority**: Low
**Complexity**: Low
**Data**: Matchups (bench points)

- [ ] Total points left on bench (anti-achievement)
- [ ] Most points left on bench in single week
- [ ] Bench outscored starters (weeks count)

---

### < "Sunday Night Miracle"
**Priority**: Low
**Complexity**: Medium
**Data**: Matchups (play-by-play if available)

- [ ] Biggest comeback within a single week
- [ ] "Was down X points going into SNF/MNF"
- [ ] Most dramatic finish

---

### � "The Eliminator"
**Priority**: Low
**Complexity**: Low
**Data**: Matchups + final standings

- [ ] Defeated the most playoff-bound teams
- [ ] Beat eventual champion (weeks)
- [ ] Spoiler alert (eliminated teams from playoff contention)

---

### =" "Wrong Gut Feeling"
**Priority**: Low
**Complexity**: Medium
**Data**: Matchups (starters vs projections)

- [ ] Started player with worst projection vs actual diff
- [ ] Benched player with best actual performance
- [ ] Most "overthinking" decisions

---

### <� "Rivalry King"
**Priority**: Low
**Complexity**: Low
**Data**: Matchups (head-to-head records)

- [ ] Best record vs a specific opponent
- [ ] Division dominance
- [ ] Rivalry records (if divisions exist)

---

### >� "Almost There" / "The Bubble Team"
**Priority**: Low
**Complexity**: Low
**Data**: Standings by week

- [ ] Most weeks just outside playoff seeding
- [ ] Closest to playoffs without making it
- [ ] Most time spent in playoff position without finishing there

---

### <  "Chaos Agent"
**Priority**: Low
**Complexity**: Low
**Data**: Matchups (lineup changes)

- [ ] Most starting lineup changes week-to-week
- [ ] Never started same lineup twice
- [ ] Tinkerer award

---

## Visualization Goals

### Dashboards
- [ ] **Luck Dashboard**: Side-by-side expected vs actual records
- [ ] **Manager Skill Score**: Radar chart (efficiency, draft, waiver, trade)
- [ ] **Season Timeline**: Interactive week-by-week with superlatives
- [ ] **Playoff Bracket with Stats**: Annotated with superlatives

### Charts
- [ ] **Head-to-Head Matrix**: Record vs each opponent with rivalry stats
- [ ] **Draft Value Chart**: Player performance by draft round/pick
- [ ] **Weekly Leaderboard**: Top 3 scores each week
- [ ] **Power Rankings Over Time**: True strength timeline

### Interactive Elements
- [ ] Filter by manager
- [ ] Filter by week range
- [ ] Compare two managers
- [ ] Drill down into specific stats

---

## Technical Implementation Tasks

### Transformers to Build
- [ ] `LuckAnalysisTransformer`
- [ ] `OptimalLineupTransformer`
- [ ] `ScheduleStrengthTransformer`
- [ ] `DraftValueTransformer`
- [ ] `WaiverAnalysisTransformer`
- [ ] `VolatilityTransformer`
- [ ] `InjuryImpactTransformer`
- [ ] `TradeAnalysisTransformer`
- [ ] `MarginAnalysisTransformer`
- [ ] `TrendAnalysisTransformer`
- [ ] `ProjectionAnalysisTransformer`
- [ ] `TrueStrengthTransformer`

### Metrics to Build
- [ ] Expected Wins Metric
- [ ] Luck Factor Metric
- [ ] Lineup Efficiency Metric
- [ ] Bench Points Metric
- [ ] Schedule Difficulty Metric
- [ ] Value Over Draft Position Metric
- [ ] Draft Efficiency Metric
- [ ] Waiver Points Metric
- [ ] Waiver Efficiency Metric
- [ ] Consistency Metric
- [ ] Volatility Metric
- [ ] Injury Impact Metric
- [ ] Trade Value Metric
- [ ] Close Game Metric
- [ ] Season Trend Metric
- [ ] Projection Accuracy Metric
- [ ] All-Play Record Metric
- [ ] Power Rating Metric

### Infrastructure
- [ ] Create `python/transformers/` directory for transformer implementations
- [ ] Create `python/metrics/` directory for metric implementations
- [ ] Add transformer/metric discovery to registry
- [ ] Create visualization layer foundation
- [ ] Export results to JSON for frontend consumption

---

## Data Requirements Checklist

Current data availability:
- [x] League info (settings, scoring)
- [x] Users (managers)
- [x] Rosters (players, wins/losses)
- [x] Matchups (weekly scores, starters, bench points)
- [x] Transactions (trades, waivers, free agents)
- [x] Draft (picks, order)
- [x] Player data (projections, stats)

Missing/needed enhancements:
- [ ] Historical injury data (status changes over time)
- [ ] Week-by-week roster snapshots (for injury analysis)
- [ ] Play-by-play scoring data (for comeback analysis)
- [ ] ADP (Average Draft Position) reference data
- [ ] ROS (Rest of Season) projections at trade time

---

## Next Steps

1. **Immediate (Week 1)**:
   - [ ] Create transformers and metrics directories
   - [ ] Implement Expected Wins transformer and metric
   - [ ] Implement Optimal Lineup transformer and metric
   - [ ] Test with actual league data
   - [ ] Create basic output formatter

2. **Short-term (Week 2-3)**:
   - [ ] Implement Schedule Strength analysis
   - [ ] Implement Draft Value analysis
   - [ ] Create comprehensive test suite
   - [ ] Document transformer and metric APIs

3. **Medium-term (Week 4-6)**:
   - [ ] Implement remaining Phase 1 & 2 metrics
   - [ ] Build visualization layer
   - [ ] Create JSON export for frontend
   - [ ] Design web interface mockups

4. **Long-term (Week 7+)**:
   - [ ] Implement Phase 3 advanced stats
   - [ ] Build interactive web dashboard
   - [ ] Add historical season comparison
   - [ ] Create shareable "wrapped" summary cards

Who was the smartest about the waiver wire?
- Which waiver wire pickups had the highest point contributions?
- Which teams had the worst drops?

Kickers and DST are hard to predict:
 - which teams did the best job at picking kickers and DSTs throughout the season?
    - which teams had the highest variance in kicker and DST performance?
    - which teams had the worst kicker and DST pickups?

Highest and lowest scoring weeks:
 - which teams had the highest and lowest scoring weeks throughout the season?
    - which teams had the most consistent scoring weeks?
    - which teams had the most volatile scoring weeks?
- which teams beat their opponents by the largest margins? and lowest?
