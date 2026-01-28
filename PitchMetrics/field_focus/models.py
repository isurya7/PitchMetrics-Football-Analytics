from django.db import models
from django.urls import reverse
from django.core.validators import MinValueValidator, MaxValueValidator

class Team(models.Model):
    name = models.CharField(max_length=100)
    logo = models.ImageField(upload_to='teams/', blank=True)
    founded = models.PositiveIntegerField()
    
    def __str__(self):
        return self.name

class Player(models.Model):
    POSITION_CHOICES = [
        ('GK', 'Goalkeeper'),
        ('CB', 'Center Back'),
        ('FB', 'Full Back'),
        ('DM', 'Defensive Mid'),
        ('CM', 'Central Mid'),
        ('AM', 'Attacking Mid'),
        ('WG', 'Winger'),
        ('ST', 'Striker'),
    ]
    
    team = models.ForeignKey(Team, on_delete=models.CASCADE, null=True,blank=True,related_name='players')  
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    position = models.CharField(max_length=2, choices=POSITION_CHOICES)
    jersey_number = models.PositiveIntegerField()
    birth_date = models.CharField(max_length=50)
    nationality = models.CharField(max_length=50)
    height = models.CharField(max_length=50,help_text="Height in feet/inches")
    weight = models.PositiveIntegerField(help_text="Weight in kg")
    profile_pic = models.ImageField(upload_to='players/', blank=True)
    preferred_foot = models.CharField(max_length=5, choices=[('R', 'Right'), ('L', 'Left'), ('B', 'Both')])
    market_value = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    
    class Meta:
        ordering = ['position', 'jersey_number']
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    def __str__(self):
        return f"{self.full_name} (#{self.jersey_number})"

class Match(models.Model):
    COMPETITION_CHOICES = [
        ('TR', 'Tournament'),
        ('FR', 'Friendly'),
    ]
    
    home_team = models.ForeignKey(
        'Team', 
        on_delete=models.CASCADE, 
        related_name='home_matches'
    )
    away_team = models.ForeignKey(
        'Team', 
        on_delete=models.CASCADE, 
        related_name='away_matches'
    )
    competition = models.CharField(max_length=2, choices=COMPETITION_CHOICES)
    match_date = models.DateTimeField()
    venue = models.CharField(max_length=100)
    home_score = models.PositiveIntegerField(blank=True, null=True)
    away_score = models.PositiveIntegerField(blank=True, null=True)
    highlights_url = models.URLField(blank=True)
    match_report = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-match_date']
        verbose_name_plural = "Matches"
    
    @property
    def result(self):
        if self.home_score is not None and self.away_score is not None:
            return f"{self.home_score}-{self.away_score}"
        return "TBD"
    
    def __str__(self):
        return f"{self.home_team} vs {self.away_team} ({self.match_date.strftime('%Y-%m-%d')})"

class PlayerPerformance(models.Model):
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='performances')
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name='performances')
    
    # General Stats
    minutes_played = models.PositiveIntegerField(validators=[MaxValueValidator(120)])
    goals = models.PositiveIntegerField(default=0)
    assists = models.PositiveIntegerField(default=0)
    shots = models.PositiveIntegerField(default=0)
    shots_on_target = models.PositiveIntegerField(default=0)
    passes_attempted = models.PositiveIntegerField(default=0)
    passes_completed = models.PositiveIntegerField(default=0)
    
    # Defensive Stats
    tackles = models.PositiveIntegerField(default=0)
    interceptions = models.PositiveIntegerField(default=0)
    clearances = models.PositiveIntegerField(default=0)
    
    # Attacking Stats
    dribbles_attempted = models.PositiveIntegerField(default=0)
    dribbles_successful = models.PositiveIntegerField(default=0)
    crosses = models.PositiveIntegerField(default=0)
    
    # Specialized Stats
    saves = models.PositiveIntegerField(default=0)  # GK
    goals_conceded = models.PositiveIntegerField(default=0)  # GK
    key_passes = models.PositiveIntegerField(default=0)  # MF/FW
    offsides = models.PositiveIntegerField(default=0)  # FW
    
    # Rating
    rating = models.FloatField(
        validators=[MinValueValidator(1.0), MaxValueValidator(10.0)],
        blank=True, null=True
    )
    
    class Meta:
        unique_together = ('player', 'match')
        verbose_name_plural = 'Player Performances'
    
    @property
    def pass_accuracy(self):
        if self.passes_attempted > 0:
            return round((self.passes_completed / self.passes_attempted) * 100, 1)
        return 0.0
    
    def __str__(self):
        return f"{self.player} - {self.match}"

class TeamStat(models.Model):
    team = models.ForeignKey(
        'Team', 
        on_delete=models.CASCADE, 
        related_name='stats'
    )
    match = models.ForeignKey(
        Match, 
        on_delete=models.CASCADE, 
        related_name='team_stats'
    )
    
    possession = models.FloatField(
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)]
    )
    shots = models.PositiveIntegerField()
    shots_on_target = models.PositiveIntegerField()
    corners = models.PositiveIntegerField()
    fouls = models.PositiveIntegerField()
    yellow_cards = models.PositiveIntegerField()
    red_cards = models.PositiveIntegerField()
    offsides = models.PositiveIntegerField(default=0)
    total_passes = models.PositiveIntegerField(default=0)
    passes_completed = models.PositiveIntegerField(default=0)
    distance_covered = models.FloatField(
        default=0, 
        help_text="In kilometers",
        validators=[MinValueValidator(0.0)]
    )
    
    class Meta:
        verbose_name_plural = "Team Statistics"
        unique_together = ('team', 'match')
    
    @property
    def pass_accuracy(self):
        """Calculated property, not a database field"""
        if self.total_passes > 0:
            return round((self.passes_completed / self.total_passes) * 100, 1)
        return 0.0
        
    def __str__(self):
        return f"{self.team} stats for {self.match}"
    
class GAAnalysis(models.Model):
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='ga_analysis')
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name='ga_analysis')
    
    goals = models.PositiveIntegerField(default=0)
    assists = models.PositiveIntegerField(default=0)
    goal_contributions = models.PositiveIntegerField(default=0)
    expected_goals = models.FloatField(default=0.0)
    expected_assists = models.FloatField(default=0.0)
    big_chances_created = models.PositiveIntegerField(default=0)
    
    class Meta:
        verbose_name_plural = 'GA Analysis'
        unique_together = ('player', 'match')
    
    def save(self, *args, **kwargs):
        self.goal_contributions = self.goals + self.assists
        super().save(*args, **kwargs)
        
    def __str__(self):
        return f"{self.player}: {self.goals}G {self.assists}A vs {self.match.opponent}"
    
class GraphData(models.Model):
    GRAPH_TYPE_CHOICES = [
        ('PLY', 'Player Performance Trend'),
        ('TEA', 'Team Comparison'),
        ('POS', 'Position Analysis'),
        ('MAT', 'Match Timeline'),
    ]
    
    graph_type = models.CharField(max_length=3, choices=GRAPH_TYPE_CHOICES)
    player = models.ForeignKey(Player, on_delete=models.CASCADE, null=True, blank=True)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, null=True, blank=True)
    match = models.ForeignKey(Match, on_delete=models.CASCADE, null=True, blank=True)
    
    # Data storage as JSON
    data_points = models.JSONField()
    timeframe = models.CharField(max_length=50)  # "Last 5 matches", "Season 2023", etc.
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Visualization parameters
    x_axis = models.CharField(max_length=100)
    y_axis = models.CharField(max_length=100)
    additional_metrics = models.JSONField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.get_graph_type_display()} - {self.timeframe}"
    
class PositionalAnalysis(models.Model):
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name='positional_analysis')
    position = models.CharField(max_length=2, choices=Player.POSITION_CHOICES)
    
    # Aggregated stats
    total_goals = models.PositiveIntegerField(default=0)
    total_assists = models.PositiveIntegerField(default=0)
    avg_rating = models.FloatField(default=0.0)
    total_distance = models.FloatField(default=0.0)
    pass_accuracy = models.FloatField(default=0.0)
    
    # Comparison metrics
    vs_league_avg = models.FloatField(default=0.0, help_text="Percentage above/below league average")
    
    class Meta:
        verbose_name_plural = 'Positional Analyses'
        unique_together = ('match', 'position')
    
    def __str__(self):
        return f"{self.get_position_display()} analysis for {self.match}"
