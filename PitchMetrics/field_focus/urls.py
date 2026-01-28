from django.urls import path
from . import views 


urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    # path('teams/', views.team_list, name='team-list'),
    # path('teams/<int:pk>/', views.team_detail, name='team-detail'),
    
    # # Player URLs
    path('players/', views.player_list, name='player-list'),
    path('players/<int:pk>/', views.player_detail, name='player-detail'),
    
    # # Match URLs
    path('matches/', views.match_list, name='match-list'),
    path('matches/<int:pk>/', views.match_detail, name='match-detail'),
    
    # # Analytics URLs
    path('analytics/ga/', views.ga_analysis, name='ga-analysis'),
    path('analytics/compare-players/', views.compare_players, name='compare-players'),

    # 

]
