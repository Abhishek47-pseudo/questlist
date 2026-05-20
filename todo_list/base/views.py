from django.shortcuts import redirect, render, get_object_or_404
from django.views.generic import View
from django.views.generic.list import ListView
from django.views.generic.detail import DetailView
from django.views.generic.edit import CreateView, UpdateView, DeleteView, FormView
from django.views.generic.base import TemplateView
from django.contrib.auth.views import LoginView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.contrib import messages
from django.urls import reverse_lazy
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from .models import (
    Task, FriendList, FriendRequest, UserProfile,
    Enemy, Item, InventoryItem, EnemyAttackLog,
)


# ──── Auth Views ──────────────────────────────────────────────

class CustomLoginView(LoginView):
    template_name = 'base/login.html'
    fields = '__all__'
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy('tasks_and_inventory')


class RegisterPage(FormView):
    template_name = 'base/register.html'
    form_class = UserCreationForm
    redirect_authenticated_user = True
    success_url = reverse_lazy('tasks_and_inventory')

    def form_valid(self, form):
        user = form.save()
        if user is not None:
            login(self.request, user)
        return super().form_valid(form)

    def get(self, *args, **kwargs):
        if self.request.user.is_authenticated:
            return redirect('tasks_and_inventory')
        return super().get(*args, **kwargs)


# ──── Dashboard ──────────────────────────────────────────────

class TaskAndInventoryView(LoginRequiredMixin, TemplateView):
    template_name = 'base/task_list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        user_profile = UserProfile.objects.get(user=user)

        # Tasks
        tasks = Task.objects.filter(user=user)
        search_input = self.request.GET.get('search-area', '')
        if search_input:
            tasks = tasks.filter(title__icontains=search_input)

        context['tasks'] = tasks
        context['completed_tasks'] = tasks.filter(complete=True)
        context['incomplete_tasks'] = tasks.filter(complete=False)
        context['count'] = tasks.filter(complete=False).count()
        context['search_input'] = search_input

        # Inventory
        context['inventory'] = InventoryItem.objects.filter(user=user_profile)

        # Profile stats
        context['profile'] = user_profile
        context['health'] = user_profile.health
        context['total_exp'] = user_profile.total_exp
        context['total_coins'] = user_profile.total_coins
        context['max_health'] = user_profile.max_health
        context['required_xp'] = user_profile.required_xp
        context['level'] = user_profile.level
        context['health_percent'] = user_profile.health_percent
        context['xp_progress_percent'] = user_profile.xp_progress_percent
        context['tasks_completed'] = user_profile.tasks_completed
        context['current_streak'] = user_profile.current_streak

        return context


# ──── Task CRUD ──────────────────────────────────────────────

@login_required
def mark_task_complete(request, task_id):
    try:
        task = Task.objects.get(pk=task_id, user=request.user)
        task.mark_as_complete()
        request.user.userprofile.record_task_completion()
        messages.success(
            request,
            f"⚔️ Quest complete! You earned {task.xp_offered} XP and {task.coins_offered} coins!"
        )
    except Task.DoesNotExist:
        messages.error(request, "Quest not found.")
    return redirect('tasks_and_inventory')


class TaskDetail(LoginRequiredMixin, DetailView):
    model = Task
    context_object_name = 'task'
    template_name = 'base/task.html'


class TaskCreate(LoginRequiredMixin, CreateView):
    model = Task
    fields = ['title', 'description', 'difficulty', 'category', 'xp_offered', 'coins_offered', 'due_date']
    success_url = reverse_lazy('tasks_and_inventory')

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, "📜 New quest created!")
        return super().form_valid(form)


class TaskUpdate(LoginRequiredMixin, UpdateView):
    model = Task
    fields = ['title', 'description', 'difficulty', 'category', 'xp_offered', 'coins_offered', 'due_date']
    success_url = reverse_lazy('tasks_and_inventory')


class TaskDelete(LoginRequiredMixin, DeleteView):
    model = Task
    context_object_name = 'task'
    success_url = reverse_lazy('tasks_and_inventory')


# ──── Profile ─────────────────────────────────────────────────

class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = 'base/profile.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile = self.request.user.userprofile
        context['profile'] = profile
        context['total_tasks'] = Task.objects.filter(user=self.request.user).count()
        context['completed_tasks'] = Task.objects.filter(user=self.request.user, complete=True).count()
        return context


# ──── Shop & Inventory ───────────────────────────────────────

class ShopView(LoginRequiredMixin, TemplateView):
    template_name = 'base/shop.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['items'] = Item.objects.all()
        context['total_coins'] = self.request.user.userprofile.total_coins
        return context


class PurchaseItemView(LoginRequiredMixin, View):
    def post(self, request, item_id):
        item = get_object_or_404(Item, pk=item_id)
        profile = request.user.userprofile
        if profile.total_coins >= item.price:
            profile.total_coins -= item.price
            profile.save()
            # Stack items if already owned
            inv_item, created = InventoryItem.objects.get_or_create(
                user=profile, item=item,
                defaults={'quantity': 1}
            )
            if not created:
                inv_item.quantity += 1
                inv_item.save()
            messages.success(request, f"🎒 Purchased {item.name}!")
            return redirect('shop')
        else:
            messages.error(request, f"💰 Not enough coins! You need {item.price - profile.total_coins} more.")
            return redirect('shop')


@login_required
def use_inventory_item(request, item_id):
    """Use an item from inventory (heal or get damage value)."""
    inv_item = get_object_or_404(InventoryItem, pk=item_id, user=request.user.userprofile)
    result = inv_item.use_item()
    if result < 0:
        messages.success(request, f"❤️ Used {inv_item.item.name}! Restored {abs(result)} HP.")
    inv_item.quantity -= 1
    if inv_item.quantity <= 0:
        inv_item.delete()
    else:
        inv_item.save()
    return redirect('tasks_and_inventory')


# ──── Combat / Challenges ────────────────────────────────────

class ChallengesView(LoginRequiredMixin, TemplateView):
    template_name = 'base/challenges.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['enemies'] = Enemy.objects.filter(is_active=True)
        context['profile'] = self.request.user.userprofile
        return context


class EnemyDetailView(LoginRequiredMixin, DetailView):
    model = Enemy
    template_name = 'base/enemy_detail.html'
    context_object_name = 'enemy'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        enemy = self.get_object()
        profile = self.request.user.userprofile
        due_tasks = Task.objects.filter(user=self.request.user, complete=False)
        overdue_tasks = [t for t in due_tasks if t.is_overdue]
        damage_to_receive = enemy.damage_strength * len(overdue_tasks)

        context['profile'] = profile
        context['due_tasks'] = due_tasks
        context['overdue_tasks'] = overdue_tasks
        context['damage_to_be_received'] = damage_to_receive
        context['inventory'] = InventoryItem.objects.filter(user=profile)
        return context


@login_required
def fight_enemy(request, enemy_id):
    """Process a fight turn against an enemy."""
    enemy = get_object_or_404(Enemy, pk=enemy_id)
    profile = request.user.userprofile
    overdue_count = Task.objects.filter(
        user=request.user,
        complete=False,
        due_date__lt=timezone.now().date()
    ).count()

    # Enemy attacks player based on overdue tasks
    damage = enemy.damage_strength * max(1, overdue_count)
    profile.take_damage(damage)

    # Log the attack
    messages.warning(request, f"💥 {enemy.name} dealt {damage} damage to you!")

    if profile.health <= 0:
        messages.error(request, "💀 You were defeated! Complete your quests to recover!")
        profile.health = profile.max_health // 2  # Revive at half health
        profile.save()

    return redirect('enemy_detail', pk=enemy_id)


@login_required
def attack_enemy(request, enemy_id):
    """Player attacks the enemy (optionally using an item)."""
    enemy = get_object_or_404(Enemy, pk=enemy_id)
    profile = request.user.userprofile

    # Base damage based on level
    base_damage = 5 + profile.level * 2

    # Check if using an item
    item_id = request.POST.get('item_id')
    if item_id:
        inv_item = get_object_or_404(InventoryItem, pk=item_id, user=profile)
        if inv_item.item.damage > 0:
            base_damage += inv_item.item.damage
            inv_item.quantity -= 1
            if inv_item.quantity <= 0:
                inv_item.delete()
            else:
                inv_item.save()
            messages.info(request, f"⚔️ Used {inv_item.item.name} for bonus damage!")

    enemy.health -= base_damage
    if enemy.health <= 0:
        # Enemy defeated!
        xp_reward = enemy.max_health * 2
        coin_reward = enemy.max_health
        profile.increase_xp(xp_reward)
        profile.increase_coins(coin_reward)
        enemy.health = enemy.max_health  # Reset enemy for next fight
        enemy.save()
        messages.success(
            request,
            f"🏆 {enemy.name} defeated! You earned {xp_reward} XP and {coin_reward} coins!"
        )
        return redirect('challenges')
    else:
        enemy.save()
        messages.success(request, f"⚔️ You dealt {base_damage} damage to {enemy.name}!")

    return redirect('enemy_detail', pk=enemy_id)


# ──── Social / Friends ───────────────────────────────────────

class FriendView(LoginRequiredMixin, TemplateView):
    template_name = 'base/allies.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        friends = self.request.user.friend_list.friends.all()
        friend_data = []
        for friend in friends:
            friend_info = {
                'user': friend,
                'username': friend.username,
                'total_exp': friend.userprofile.total_exp if hasattr(friend, 'userprofile') else 0,
                'health': friend.userprofile.health if hasattr(friend, 'userprofile') else 100,
                'level': friend.userprofile.level if hasattr(friend, 'userprofile') else 1,
            }
            friend_data.append(friend_info)

        # Pending friend requests
        pending_requests = FriendRequest.objects.filter(
            receiver=self.request.user, is_active=True
        )
        # All users for search/add
        all_users = User.objects.exclude(pk=self.request.user.pk)

        context['friends'] = friend_data
        context['pending_requests'] = pending_requests
        context['all_users'] = all_users
        return context


@login_required
def send_friend_request(request, user_id):
    receiver = get_object_or_404(User, pk=user_id)
    if receiver == request.user:
        messages.error(request, "You can't send a friend request to yourself!")
        return redirect('friends')

    # Check if request already exists
    existing = FriendRequest.objects.filter(
        sender=request.user, receiver=receiver, is_active=True
    ).exists()
    if existing:
        messages.info(request, f"Friend request to {receiver.username} already pending.")
    else:
        FriendRequest.objects.create(sender=request.user, receiver=receiver)
        messages.success(request, f"🤝 Friend request sent to {receiver.username}!")
    return redirect('friends')


@login_required
def accept_friend_request(request, request_id):
    friend_request = get_object_or_404(FriendRequest, pk=request_id, receiver=request.user, is_active=True)
    friend_request.accept()
    messages.success(request, f"🎉 You and {friend_request.sender.username} are now allies!")
    return redirect('friends')


@login_required
def decline_friend_request(request, request_id):
    friend_request = get_object_or_404(FriendRequest, pk=request_id, receiver=request.user, is_active=True)
    friend_request.decline()
    messages.info(request, "Friend request declined.")
    return redirect('friends')


@login_required
def remove_friend(request, user_id):
    friend = get_object_or_404(User, pk=user_id)
    request.user.friend_list.unfriend(friend)
    messages.info(request, f"Removed {friend.username} from allies.")
    return redirect('friends')


# ──── Leaderboard ────────────────────────────────────────────

class LeaderboardView(LoginRequiredMixin, TemplateView):
    template_name = 'base/leaderboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['rankings'] = UserProfile.objects.all().order_by('-total_exp')[:20]
        context['profile'] = self.request.user.userprofile
        return context