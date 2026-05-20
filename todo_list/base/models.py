from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver


class Enemy(models.Model):
    name = models.CharField(max_length=100)
    attack_frequency_hours = models.IntegerField(default=24)
    damage_strength = models.IntegerField(default=10)
    max_health = models.IntegerField(default=100)
    health = models.IntegerField(default=100)
    is_active = models.BooleanField(default=True)
    display_picture = models.ImageField(upload_to='enemy_display_pictures/', null=True, blank=True)

    class Meta:
        verbose_name_plural = "enemies"

    def __str__(self):
        return self.name


class Task(models.Model):
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
        ('epic', 'Epic'),
    ]

    CATEGORY_CHOICES = [
        ('general', 'General'),
        ('study', 'Study'),
        ('health', 'Health & Fitness'),
        ('work', 'Work'),
        ('personal', 'Personal'),
        ('creative', 'Creative'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    title = models.CharField(max_length=200)
    description = models.TextField(null=True, blank=True)
    complete = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    xp_offered = models.IntegerField(default=10)
    coins_offered = models.IntegerField(default=10)
    due_date = models.DateField(null=True, blank=True)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='general')

    def __str__(self):
        return self.title

    class Meta:
        ordering = ['complete', '-created']

    def save(self, *args, **kwargs):
        """Auto-set due_date to tomorrow if not provided."""
        if self.due_date is None and not self.pk:
            self.due_date = timezone.now().date() + timezone.timedelta(days=1)
        super().save(*args, **kwargs)

    @property
    def is_overdue(self):
        """Check if the task is past its due date and not completed."""
        if self.due_date and not self.complete:
            return timezone.now().date() > self.due_date
        return False

    def mark_as_complete(self):
        if not self.complete:
            self.complete = True
            self.completed_at = timezone.now()
            self.save()
            if self.user and hasattr(self.user, 'userprofile'):
                self.user.userprofile.increase_xp(self.xp_offered)
                self.user.userprofile.increase_coins(self.coins_offered)


class EnemyAttackLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    enemy = models.ForeignKey(Enemy, on_delete=models.CASCADE)
    task = models.ForeignKey(Task, on_delete=models.CASCADE)
    attack_time = models.DateTimeField(auto_now_add=True)
    damage_inflicted = models.IntegerField(default=0)

    def calculate_damage(self):
        due_tasks_count = Task.objects.filter(
            user=self.user,
            due_date__lte=timezone.now().date(),
            complete=False,
        ).count()
        self.damage_inflicted = self.enemy.damage_strength * due_tasks_count
        return self.damage_inflicted


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    total_coins = models.IntegerField(default=0)
    total_exp = models.IntegerField(default=0)
    health = models.IntegerField(default=100)
    max_health = models.IntegerField(default=100)
    level = models.IntegerField(default=1)
    required_xp = models.IntegerField(default=1000)
    display_picture = models.ImageField(upload_to='user_display_pictures/', null=True, blank=True)
    tasks_completed = models.IntegerField(default=0)
    current_streak = models.IntegerField(default=0)
    longest_streak = models.IntegerField(default=0)
    last_completed_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username}'s Profile (Lv.{self.level})"

    @property
    def xp_progress_percent(self):
        """Percentage of XP towards next level (0-100)."""
        if self.level >= 50:
            return 100
        current_level_threshold = self.level * 1000
        next_level_threshold = (self.level + 1) * 1000
        xp_in_current_level = self.total_exp - current_level_threshold
        xp_needed = next_level_threshold - current_level_threshold
        if xp_needed == 0:
            return 100
        return min(100, max(0, int((xp_in_current_level / xp_needed) * 100)))

    @property
    def health_percent(self):
        """Health as a percentage of max health."""
        if self.max_health == 0:
            return 0
        return min(100, max(0, int((self.health / self.max_health) * 100)))

    def increase_xp(self, xp):
        self.total_exp += xp
        self.save()
        self.update_level_and_health()

    def increase_coins(self, coins):
        self.total_coins += coins
        self.save()

    def record_task_completion(self):
        """Track streaks and task count."""
        self.tasks_completed += 1
        today = timezone.now().date()
        if self.last_completed_date:
            delta = (today - self.last_completed_date).days
            if delta == 1:
                self.current_streak += 1
            elif delta > 1:
                self.current_streak = 1
        else:
            self.current_streak = 1
        self.longest_streak = max(self.longest_streak, self.current_streak)
        self.last_completed_date = today
        self.save()

    def update_level_and_health(self):
        level_thresholds = {level: 1000 * level for level in range(1, 51)}
        for level, threshold in level_thresholds.items():
            if self.total_exp >= threshold:
                self.level = level
        self.max_health = 100 + (self.level * 5)
        if self.level < 50:
            self.required_xp = (self.level + 1) * 1000
        if self.health != self.max_health:
            self.health = self.max_health
        self.save()

    def take_damage(self, damage):
        self.health -= damage
        if self.health < 0:
            self.health = 0
        self.save()

    def heal(self, amount):
        self.health += amount
        if self.health > self.max_health:
            self.health = self.max_health
        self.save()

    def use_item(self, item):
        if item.damage > 0:
            return item.damage
        elif item.healing > 0:
            self.heal(item.healing)
            return -item.healing
        return 0


class Item(models.Model):
    RARITY_CHOICES = [
        ('common', 'Common'),
        ('uncommon', 'Uncommon'),
        ('rare', 'Rare'),
        ('epic', 'Epic'),
        ('legendary', 'Legendary'),
    ]

    name = models.CharField(max_length=100)
    description = models.TextField()
    damage = models.IntegerField(default=0)
    healing = models.IntegerField(default=0)
    price = models.IntegerField(default=0)
    rarity = models.CharField(max_length=15, choices=RARITY_CHOICES, default='common')
    display_picture = models.ImageField(upload_to='item_display_pictures/', null=True, blank=True)

    def __str__(self):
        return f"{self.name} ({self.get_rarity_display()})"

    @property
    def item_type(self):
        if self.damage > 0:
            return 'weapon'
        elif self.healing > 0:
            return 'potion'
        return 'misc'


class InventoryItem(models.Model):
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='inventory_items')
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)

    def __str__(self):
        return f"{self.user.user.username}'s {self.item.name} (x{self.quantity})"

    def use_item(self):
        if self.item.damage > 0:
            return self.item.damage
        elif self.item.healing > 0:
            self.user.heal(self.item.healing)
            return -self.item.healing
        return 0


class FriendList(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='friend_list')
    friends = models.ManyToManyField(User, blank=True, related_name='friends')

    def __str__(self):
        return f"{self.user.username}'s Friends"

    def add_friend(self, account):
        if account not in self.friends.all():
            self.friends.add(account)

    def remove_friend(self, account):
        if account in self.friends.all():
            self.friends.remove(account)

    def unfriend(self, removee):
        self.remove_friend(removee)
        friends_list = FriendList.objects.get(user=removee)
        friends_list.remove_friend(self.user)

    def is_mutual_friend(self, friend):
        return friend in self.friends.all()


class FriendRequest(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_friend_requests')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_friend_requests')
    is_active = models.BooleanField(default=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Friend request from {self.sender.username} to {self.receiver.username}"

    def accept(self):
        receiver_friend_list = FriendList.objects.get(user=self.receiver)
        receiver_friend_list.add_friend(self.sender)
        sender_friend_list = FriendList.objects.get(user=self.sender)
        sender_friend_list.add_friend(self.receiver)
        self.is_active = False
        self.save()

    def decline(self):
        self.is_active = False
        self.save()

    def cancel(self):
        self.is_active = False
        self.save()


# ──── Signals ────────────────────────────────────────────────
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_save, sender=User)
def create_friend_list(sender, instance, created, **kwargs):
    if created:
        FriendList.objects.create(user=instance)