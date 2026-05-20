from django.contrib import admin
from .models import (
    Task, Item, InventoryItem, UserProfile,
    FriendList, FriendRequest, Enemy, EnemyAttackLog,
)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'difficulty', 'category', 'complete', 'xp_offered', 'coins_offered', 'due_date']
    list_filter = ['complete', 'difficulty', 'category']
    search_fields = ['title', 'user__username']


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'level', 'total_exp', 'total_coins', 'health', 'tasks_completed', 'current_streak']
    list_filter = ['level']
    search_fields = ['user__username']


@admin.register(Enemy)
class EnemyAdmin(admin.ModelAdmin):
    list_display = ['name', 'health', 'max_health', 'damage_strength', 'is_active']
    list_filter = ['is_active']


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'rarity', 'damage', 'healing', 'price']
    list_filter = ['rarity']


@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ['user', 'item', 'quantity']


@admin.register(EnemyAttackLog)
class EnemyAttackLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'enemy', 'damage_inflicted', 'attack_time']
    list_filter = ['enemy']


@admin.register(FriendList)
class FriendListAdmin(admin.ModelAdmin):
    list_display = ['user']
    search_fields = ['user__username']
    readonly_fields = ['user']


@admin.register(FriendRequest)
class FriendRequestAdmin(admin.ModelAdmin):
    list_display = ['sender', 'receiver', 'is_active', 'timestamp']
    list_filter = ['is_active']
    search_fields = ['sender__username', 'receiver__username']