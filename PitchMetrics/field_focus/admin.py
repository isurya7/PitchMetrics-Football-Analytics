from django.contrib import admin
from .models import (
    Team, Player, Match, 
    PlayerPerformance, TeamStat,
    GAAnalysis, GraphData, PositionalAnalysis
)

class PlayerInline(admin.TabularInline):
    model = Player
    extra = 1
    fields = ('first_name', 'last_name', 'position', 'jersey_number')
    show_change_link = True

@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'founded', 'logo_preview')
    search_fields = ('name',)
    list_filter = ('founded',)
    inlines = [PlayerInline]
    
    def logo_preview(self, obj):
        if obj.logo:
            return f'<img src="{obj.logo.url}" style="max-height: 50px; max-width: 50px;" />'
        return "No logo"
    logo_preview.allow_tags = True
    logo_preview.short_description = 'Logo Preview'

class PlayerPerformanceInline(admin.TabularInline):
    model = PlayerPerformance
    extra = 0
    fields = ('player', 'goals', 'assists', 'rating')
    readonly_fields = ('rating',)

@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = (
        'full_name', 'team', 'position', 
        'jersey_number', 'profile_pic_preview'
    )
    list_filter = ('team', 'position')
    search_fields = ('first_name', 'last_name')
    fieldsets = (
        ('Personal Info', {
            'fields': (
                ('first_name', 'last_name'),
                'profile_pic',
                'profile_pic_preview'
            )
        }),
        ('Team Info', {
            'fields': (
                'team', 'position', 'jersey_number',
            )
        }),
        ('Physical Attributes', {
            'fields': (
                'height', 'weight', 'preferred_foot'
            )
        }),
        ('Additional Info', {
            'fields': (
                'birth_date', 'nationality', 'market_value'
            )
        })
    )
    readonly_fields = ('profile_pic_preview',)
    
    def profile_pic_preview(self, obj):
        if obj.profile_pic:
            return f'<img src="{obj.profile_pic.url}" style="max-height: 100px;" />'
        return "No image"
    profile_pic_preview.allow_tags = True
    profile_pic_preview.short_description = 'Preview'

class TeamStatInline(admin.TabularInline):
    model = TeamStat
    extra = 0
    fields = ('team', 'possession', 'shots', 'shots_on_target', 'pass_accuracy')
    readonly_fields = ('pass_accuracy',)

@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = (
        'match_date', 'competition', 
        'home_team', 'away_team', 'result'
    )
    list_filter = ('competition', 'match_date')
    search_fields = ('home_team__name', 'away_team__name')
    inlines = [PlayerPerformanceInline, TeamStatInline]
    date_hierarchy = 'match_date'

@admin.register(PlayerPerformance)
class PlayerPerformanceAdmin(admin.ModelAdmin):
    list_display = (
        'player', 'match', 'goals', 
        'assists', 'rating', 'pass_accuracy'
    )
    list_filter = ('match__competition', 'player__position')
    search_fields = ('player__first_name', 'player__last_name')
    readonly_fields = ('pass_accuracy',)

@admin.register(TeamStat)
class TeamStatAdmin(admin.ModelAdmin):
    list_display = (
        'team', 'match', 'possession', 
        'shots_on_target', 'pass_accuracy'
    )
    list_filter = ('team', 'match__competition')
    readonly_fields = ('pass_accuracy',)

@admin.register(GAAnalysis)
class GAAnalysisAdmin(admin.ModelAdmin):
    list_display = (
        'player', 'match', 'goals', 
        'assists', 'goal_contributions'
    )
    list_filter = ('match__competition', 'player__team')
    search_fields = ('player__first_name', 'player__last_name')

@admin.register(GraphData)
class GraphDataAdmin(admin.ModelAdmin):
    list_display = (
        'graph_type', 'timeframe', 
        'player', 'team', 'match'
    )
    list_filter = ('graph_type', 'timeframe')
    search_fields = ('player__first_name', 'team__name')

@admin.register(PositionalAnalysis)
class PositionalAnalysisAdmin(admin.ModelAdmin):
    list_display = (
        'match', 'position', 
        'total_goals', 'avg_rating'
    )
    list_filter = ('match__competition', 'position')
