from django.shortcuts import render,get_object_or_404
from django.utils import timezone
from datetime import timedelta
from django.http import JsonResponse
import json
from django.db import models
from django.db.models import (
    Sum, Count, Avg, F, 
    Case, When, Value, IntegerField, 
    FloatField, ExpressionWrapper
)
from django.db.models.functions import Coalesce
from django.db.models import Sum, F,Count,Avg,Q,ExpressionWrapper,FloatField
from .models import (
    Team, Player, Match,
    PlayerPerformance, GAAnalysis,
    PositionalAnalysis,TeamStat
)

def home(request):
    recent_matches = Match.objects.select_related(
        'home_team', 'away_team'
    ).filter(
        home_score__isnull=False,
        away_score__isnull=False
    ).order_by('-match_date')[:3]
    top_players = Player.objects.annotate(
        total_contributions=Sum(F('performances__goals') + F('performances__assists'))
    ).exclude(
        total_contributions=None
    ).order_by('-total_contributions')[:3]
    
    # Team with most recent wins
    winning_teams = Team.objects.annotate(
        recent_wins=Sum(
            models.Case(
                models.When(home_matches__home_score__gt=F('home_matches__away_score'), then=1),
                models.When(away_matches__away_score__gt=F('away_matches__home_score'), then=1),
                default=0,
                output_field=models.IntegerField()
            ),
            filter=models.Q(
                home_matches__match_date__gte=timezone.now()-timedelta(days=30)
            ) | models.Q(
                away_matches__match_date__gte=timezone.now()-timedelta(days=30)
            )
        )
    ).order_by('-recent_wins')[:1]
    
    context = {
        'recent_matches': recent_matches,
        'top_players': top_players,
        'top_team': winning_teams[0] if winning_teams else None,
        'last_updated': timezone.now().strftime("%B %d, %Y")
    }
    return render(request, 'field_focus/home.html', context)

def player_list(request):
    """
    Enhanced player listing with better sorting, filtering and performance optimizations
    """
    # Base queryset with annotations
    players = Player.objects.select_related('team').prefetch_related('performances').annotate(
        total_goals=Coalesce(Sum('performances__goals'), 0),
        total_assists=Coalesce(Sum('performances__assists'), 0),
        matches_played=Count('performances', distinct=True),
        avg_rating=Avg('performances__rating'),
        total_shots=Coalesce(Sum('performances__shots'), 0),
        shots_on_target=Coalesce(Sum('performances__shots_on_target'), 0),
    )

    # Position filter
    position_filter = request.GET.get('position', 'all')
    if position_filter != 'all':
        players = players.filter(position=position_filter)

    # Enhanced sorting options
    sort_by = request.GET.get('sort', 'position')
    if sort_by == 'name':
        players = players.order_by('last_name', 'first_name')  # More precise than full_name
    elif sort_by == 'goals':
        players = players.order_by('-total_goals', '-total_assists', 'last_name')
    elif sort_by == 'assists':
        players = players.order_by('-total_assists', '-total_goals', 'last_name')
    elif sort_by == 'rating':
        players = players.order_by('-avg_rating', 'last_name')
    elif sort_by == 'efficiency':
        players = players.annotate(
            goal_efficiency=ExpressionWrapper(
                F('shots_on_target') * 100.0 / F('total_shots'),
                output_field=FloatField()
            )
        ).order_by('-goal_efficiency', 'last_name')
    else:  # Default sort
        players = players.order_by(
            Case(
                When(position='GK', then=0),
                When(position='DF', then=1),
                When(position='MF', then=2),
                When(position='FW', then=3),
                default=4,
                output_field=IntegerField()
            ),
            '-total_goals',
            '-total_assists'
        )

    context = {
        'players': players,
        'positions': Player.POSITION_CHOICES,
        'selected_position': position_filter,
        'selected_sort': sort_by,
        'sort_options': [
            ('position', 'By Position'),
            ('name', 'By Name'),
            ('goals', 'Top Scorers'),
            ('assists', 'Top Assisters'),
            ('rating', 'Best Rated'),
            ('efficiency', 'Most Efficient')
        ]
    }
    return render(request, 'field_focus/players.html', context)

def player_detail(request, pk):
    player = get_object_or_404(
        Player.objects.select_related('team'),
        pk=pk
    )
    performances = PlayerPerformance.objects.filter(player=player).select_related('match')
    return render(request, 'field_focus/player_detail.html', {
        'player': player,
        'performances': performances
    })

def match_list(request):
    matches = Match.objects.select_related('home_team', 'away_team')
    season = request.GET.get('season', 'all')
    competition = request.GET.get('competition', 'all')
    if season != 'all':
        matches = matches.filter(match_date__year=season)
    if competition != 'all':
        matches = matches.filter(competition=competition)

    matches = matches.order_by('-match_date')
    seasons = Match.objects.dates('match_date', 'year').order_by('-match_date')
    
    return render(request, 'field_focus/matches.html', {
        'matches': matches,
        'seasons': seasons,
        'selected_season': season,
        'selected_competition': competition,
        'competition_choices': Match.COMPETITION_CHOICES,
    })

def match_detail(request, pk):
    match = get_object_or_404(
        Match.objects.select_related('home_team', 'away_team'),
        pk=pk
    )
    
    # Get performances with related player data
    performances = PlayerPerformance.objects.filter(match=match)\
                         .select_related('player')\
                         .order_by('-goals', '-assists', 'player__position')
    
    # Get team stats for both teams
    team_stats = TeamStat.objects.filter(match=match)\
                     .select_related('team')
    
    # Create context with all needed data
    context = {
        'match': match,
        'performances': performances,
        'team_stats': team_stats,
        'home_stats': team_stats.filter(team=match.home_team).first(),
        'away_stats': team_stats.filter(team=match.away_team).first(),
    }
    
    return render(request, 'field_focus/match_detail.html', context)

def ga_analysis(request):
    # Get top scorers (players with at least 1 goal)
    scorers = Player.objects.filter(ga_analysis__goals__gt=0).annotate(
        total_goals=Sum('ga_analysis__goals'),
        total_xg=Sum('ga_analysis__expected_goals')
    ).order_by('-total_goals')[:10]

    # Get top playmakers (players with at least 1 assist)
    playmakers = Player.objects.filter(ga_analysis__assists__gt=0).annotate(
        total_assists=Sum('ga_analysis__assists'),
        total_xa=Sum('ga_analysis__expected_assists')
    ).order_by('-total_assists')[:10]

    # Get recent performances
    recent_data = GAAnalysis.objects.select_related(
        'player', 'match'
    ).order_by('-match__match_date')[:20]

    context = {
        'scorers': scorers,
        'playmakers': playmakers,
        'recent_data': recent_data,
    }
    return render(request, 'field_focus/ga_analysis.html', context)

def compare_players(request):
    context = {}
    
    # Get all teams and players for dropdowns
    all_teams = Team.objects.all().order_by('name')
    all_players = Player.objects.select_related('team').order_by('last_name', 'first_name')
    
    context['all_teams'] = all_teams
    context['all_players'] = all_players
    
    if request.method == 'GET' and ('player1' in request.GET or 'player2' in request.GET or 'team1' in request.GET or 'team2' in request.GET):
        # Player comparison
        if 'player1' in request.GET and 'player2' in request.GET:
            player1_id = request.GET.get('player1')
            player2_id = request.GET.get('player2')
            
            try:
                player1 = Player.objects.get(pk=player1_id)
                player2 = Player.objects.get(pk=player2_id)
                
                # Verify players have same position
                if player1.position != player2.position:
                    context['error'] = "Players must play the same position for comparison"
                else:
                    # Get aggregated performance data for both players
                    player1_perf = PlayerPerformance.objects.filter(player=player1).aggregate(
                        avg_rating=Avg('rating'),
                        total_goals=Sum('goals'),
                        total_assists=Sum('assists'),
                        total_shots=Sum('shots'),
                        total_shots_on_target=Sum('shots_on_target'),
                        total_passes_attempted=Sum('passes_attempted'),
                        total_passes_completed=Sum('passes_completed'),
                        total_tackles=Sum('tackles'),
                        total_interceptions=Sum('interceptions'),
                        total_dribbles=Sum('dribbles_attempted'),
                        total_dribbles_success=Sum('dribbles_successful')
                    )
                    
                    player2_perf = PlayerPerformance.objects.filter(player=player2).aggregate(
                        avg_rating=Avg('rating'),
                        total_goals=Sum('goals'),
                        total_assists=Sum('assists'),
                        total_shots=Sum('shots'),
                        total_shots_on_target=Sum('shots_on_target'),
                        total_passes_attempted=Sum('passes_attempted'),
                        total_passes_completed=Sum('passes_completed'),
                        total_tackles=Sum('tackles'),
                        total_interceptions=Sum('interceptions'),
                        total_dribbles=Sum('dribbles_attempted'),
                        total_dribbles_success=Sum('dribbles_successful')
                    )
                    
                    # Calculate pass accuracy
                    player1_pass_accuracy = (player1_perf['total_passes_completed'] / player1_perf['total_passes_attempted'] * 100) if player1_perf['total_passes_attempted'] else 0
                    player2_pass_accuracy = (player2_perf['total_passes_completed'] / player2_perf['total_passes_attempted'] * 100) if player2_perf['total_passes_attempted'] else 0
                    
                    # Prepare data for charts
                    chart_labels = ['Rating', 'Goals', 'Assists', 'Shots on Target', 'Pass Accuracy', 'Tackles', 'Interceptions', 'Dribble Success']
                    player1_data = [
                        round(player1_perf['avg_rating'] or 0, 2),
                        player1_perf['total_goals'] or 0,
                        player1_perf['total_assists'] or 0,
                        player1_perf['total_shots_on_target'] or 0,
                        round(player1_pass_accuracy, 1),
                        player1_perf['total_tackles'] or 0,
                        player1_perf['total_interceptions'] or 0,
                        round((player1_perf['total_dribbles_success'] / player1_perf['total_dribbles']) * 100, 1)
                    ]
                    
                    player2_data = [
                        round(player2_perf['avg_rating'] or 0, 2),
                        player2_perf['total_goals'] or 0,
                        player2_perf['total_assists'] or 0,
                        player2_perf['total_shots_on_target'] or 0,
                        round(player2_pass_accuracy, 1),
                        player2_perf['total_tackles'] or 0,
                        player2_perf['total_interceptions'] or 0,
                        round((player2_perf['total_dribbles_success'] / player2_perf['total_dribbles'] * 100, 1)) if player2_perf['total_dribbles'] else 0
                    ]
                    
                    context.update({
                        'comparison_type': 'players',
                        'player1': player1,
                        'player2': player2,
                        'player1_data': player1_data,
                        'player2_data': player2_data,
                        'chart_labels': json.dumps(chart_labels),
                        'player1_json': json.dumps(player1_data),
                        'player2_json': json.dumps(player2_data),
                        'position': player1.get_position_display(),
                    })
            
            except Player.DoesNotExist:
                context['error'] = "One or both players not found"
        
        # Team comparison
        elif 'team1' in request.GET and 'team2' in request.GET:
            team1_id = request.GET.get('team1')
            team2_id = request.GET.get('team2')
            
            try:
                team1 = Team.objects.get(pk=team1_id)
                team2 = Team.objects.get(pk=team2_id)
                
                # Get aggregated team stats
                team1_stats = TeamStat.objects.filter(team=team1).aggregate(
                    avg_possession=Avg('possession'),
                    avg_shots=Avg('shots'),
                    avg_shots_on_target=Avg('shots_on_target'),
                    avg_corners=Avg('corners'),
                    avg_fouls=Avg('fouls'),
                    avg_pass_accuracy=Avg('pass_accuracy'),
                    avg_distance=Avg('distance_covered')
                )
                
                team2_stats = TeamStat.objects.filter(team=team2).aggregate(
                    avg_possession=Avg('possession'),
                    avg_shots=Avg('shots'),
                    avg_shots_on_target=Avg('shots_on_target'),
                    avg_corners=Avg('corners'),
                    avg_fouls=Avg('fouls'),
                    avg_pass_accuracy=Avg('pass_accuracy'),
                    avg_distance=Avg('distance_covered')
                )
                
                # Prepare data for charts
                chart_labels = ['Possession', 'Shots per Game', 'Shots on Target', 'Corners', 'Pass Accuracy', 'Distance Covered']
                team1_data = [
                    round(team1_stats['avg_possession'] or 0, 1),
                    round(team1_stats['avg_shots'] or 0, 1),
                    round(team1_stats['avg_shots_on_target'] or 0, 1),
                    round(team1_stats['avg_corners'] or 0, 1),
                    round(team1_stats['avg_pass_accuracy'] or 0, 1),
                    round(team1_stats['avg_distance'] or 0, 1)
                ]
                
                team2_data = [
                    round(team2_stats['avg_possession'] or 0, 1),
                    round(team2_stats['avg_shots'] or 0, 1),
                    round(team2_stats['avg_shots_on_target'] or 0, 1),
                    round(team2_stats['avg_corners'] or 0, 1),
                    round(team2_stats['avg_pass_accuracy'] or 0, 1),
                    round(team2_stats['avg_distance'] or 0, 1)
                ]
                
                context.update({
                    'comparison_type': 'teams',
                    'team1': team1,
                    'team2': team2,
                    'team1_data': team1_data,
                    'team2_data': team2_data,
                    'chart_labels': json.dumps(chart_labels),
                    'team1_json': json.dumps(team1_data),
                    'team2_json': json.dumps(team2_data),
                })
            
            except Team.DoesNotExist:
                context['error'] = "One or both teams not found"
    
    return render(request, 'field_focus/compare_players.html', context)

def positional_analysis(request):
    # Initialize default context
    context = {
        'position_stats': [],
        'recent_analyses_exists': False,  # Explicit boolean flag
        'recent_analyses': []
    }

    try:
        # Safely get position choices
        positions = dict(getattr(Player, 'POSITION_CHOICES', []))
        
        # Calculate aggregated stats for each position with protection
        position_stats = []
        for code, name in positions.items():
            try:
                analysis = PositionalAnalysis.objects.filter(position=code).aggregate(
                    avg_goals=Avg('total_goals'),
                    avg_assists=Avg('total_assists'),
                    avg_rating=Avg('avg_rating'),
                    avg_distance=Avg('total_distance'),
                    avg_pass_accuracy=Avg('pass_accuracy')
                ) or {}  # Ensure we always get a dict
                
                position_stats.append({
                    'position': code,
                    'position_name': name,
                    'avg_goals': analysis.get('avg_goals', 0),
                    'avg_assists': analysis.get('avg_assists', 0),
                    'avg_rating': analysis.get('avg_rating', 0),
                    'avg_distance': analysis.get('avg_distance', 0),
                    'avg_pass_accuracy': (analysis.get('avg_pass_accuracy', 0) * 100)
                })
            except Exception:
                continue  # Skip problematic positions

        # Get recent analyses with protection
        try:
            recent_analyses = list(PositionalAnalysis.objects
                                 .select_related('match')
                                 .order_by('-match__date')[:10])
            context['recent_analyses'] = recent_analyses
            context['recent_analyses_exists'] = bool(recent_analyses)
        except Exception:
            pass  

        context['position_stats'] = position_stats

    except Exception as e:
        # Log error but ensure we still return a valid response
        import logging
        logging.getLogger(__name__).error(f"Positional analysis error: {str(e)}")

    return render(request, 'field_focus/position_analysis.html', context)   


def about(request):
    return render(request, 'field_focus/about.html')