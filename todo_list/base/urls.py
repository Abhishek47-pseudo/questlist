from django.urls import path
from django.contrib.auth.views import LogoutView
from .views import (
    # Auth
    CustomLoginView,
    RegisterPage,
    # Dashboard
    TaskAndInventoryView,
    # Task CRUD
    TaskCreate,
    TaskUpdate,
    TaskDetail,
    TaskDelete,
    mark_task_complete,
    # Profile
    ProfileView,
    # Shop / Inventory
    ShopView,
    PurchaseItemView,
    use_inventory_item,
    # Combat
    ChallengesView,
    EnemyDetailView,
    fight_enemy,
    attack_enemy,
    # Social
    FriendView,
    send_friend_request,
    accept_friend_request,
    decline_friend_request,
    remove_friend,
    # Leaderboard
    LeaderboardView,
)

urlpatterns = [
    # ── Auth ──
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(next_page='login'), name='logout'),
    path('register/', RegisterPage.as_view(), name='register'),

    # ── Dashboard ──
    path('', TaskAndInventoryView.as_view(), name='tasks_and_inventory'),

    # ── Tasks ──
    path('task/<int:pk>/', TaskDetail.as_view(), name='task'),
    path('task-create/', TaskCreate.as_view(), name='task-create'),
    path('task-update/<int:pk>/', TaskUpdate.as_view(), name='task-update'),
    path('task-delete/<int:pk>/', TaskDelete.as_view(), name='task-delete'),
    path('mark-complete/<int:task_id>/', mark_task_complete, name='mark_task_complete'),

    # ── Profile ──
    path('profile/', ProfileView.as_view(), name='profile'),

    # ── Shop & Inventory ──
    path('shop/', ShopView.as_view(), name='shop'),
    path('purchase/<int:item_id>/', PurchaseItemView.as_view(), name='purchase_item'),
    path('use-item/<int:item_id>/', use_inventory_item, name='use_item'),

    # ── Combat ──
    path('challenges/', ChallengesView.as_view(), name='challenges'),
    path('enemy/<int:pk>/', EnemyDetailView.as_view(), name='enemy_detail'),
    path('fight/<int:enemy_id>/', fight_enemy, name='fight_enemy'),
    path('attack/<int:enemy_id>/', attack_enemy, name='attack_enemy'),

    # ── Social ──
    path('allies/', FriendView.as_view(), name='friends'),
    path('send-request/<int:user_id>/', send_friend_request, name='send_friend_request'),
    path('accept-request/<int:request_id>/', accept_friend_request, name='accept_friend_request'),
    path('decline-request/<int:request_id>/', decline_friend_request, name='decline_friend_request'),
    path('remove-friend/<int:user_id>/', remove_friend, name='remove_friend'),

    # ── Leaderboard ──
    path('leaderboard/', LeaderboardView.as_view(), name='leaderboard'),
]
