# ⚔️ LifeRPG — Project Deep Dive

> *"What if completing homework felt like slaying dragons?"*

A full-stack web application built with **Python** and **Django 5.0** that gamifies personal productivity by transforming everyday tasks into an RPG adventure — complete with XP, gold, combat, loot, and allies.

---

## 📌 Table of Contents

1. [The Idea](#the-idea)
2. [Tech Stack](#tech-stack)
3. [Implementation](#implementation)
   - [Data Models & ORM Design](#1-data-models--orm-design)
   - [Authentication & Session Management](#2-authentication--session-management)
   - [Task Management (CRUD)](#3-task-management-crud)
   - [RPG Progression Engine](#4-rpg-progression-engine)
   - [Combat System](#5-combat-system)
   - [Item Economy & Inventory](#6-item-economy--inventory)
   - [Social System](#7-social-system)
   - [Leaderboard](#8-leaderboard)
   - [Frontend & Templates](#9-frontend--templates)
4. [Impact & What It Demonstrates](#impact--what-it-demonstrates)

---

## 💡 The Idea

### The Problem
Traditional to-do apps suffer from one fatal flaw: **they are boring**. There is no consequence for missing a deadline, no reward for finishing a hard task, and no social accountability. Productivity habits collapse because the feedback loop is weak.

### The Solution
**LifeRPG** applies RPG game design to personal productivity. The core insight is:

> **Real consequences and real rewards create real habits.**

Every task becomes a "quest" with associated XP and gold. Failing to complete tasks by their deadline doesn't just move a date — it causes enemies to **deal more damage to you**. Completing tasks levels you up, gives you currency to spend in a shop, and lets you track your progress against your friends on a leaderboard.

The result is a system where productivity has stakes, progress is visible, and the emotional feedback of "leveling up" replaces the hollow checkbox.

### Target User
Students and self-learners who struggle with traditional task managers — people who understand game loops and respond better to visual progression and consequence systems than plain productivity tools.

---

## 🛠️ Tech Stack

### Backend

| Technology | Version | Role |
|---|---|---|
| **Python** | 3.10+ | Core language |
| **Django** | 5.0 | Web framework (ORM, routing, auth, admin, templates) |
| **SQLite** | Built-in | Relational database for all persistent data |
| **Django ORM** | — | Database abstraction layer; full CRUD without raw SQL |
| **Django Signals** | — | Event-driven auto-creation of user profiles |

### Frontend

| Technology | Role |
|---|---|
| **Django Templates (DTL)** | Server-side HTML rendering with template inheritance |
| **Vanilla CSS** | Custom design system with CSS variables, gradients, animations |
| **JavaScript** | Dynamic health bar animations, interactive UI elements |
| **Google Fonts** | Typography (heading + body font system) |

### Architecture Pattern

| Concept | Implementation |
|---|---|
| **MVT** | Django's Model-View-Template pattern throughout |
| **CBV** | Class-Based Views for all major pages (dashboard, shop, combat, social) |
| **FBV** | Function-Based Views for stateful actions (mark complete, purchase item, fight, accept request) |
| **Django Admin** | Full admin panel for managing enemies, items, and user data |

---

## 🏗️ Implementation

### 1. Data Models & ORM Design

The entire application is built on **8 interconnected Django models** defined in `models.py`. Each model maps to a database table and encapsulates its own business logic as methods.

```
User (Django built-in)
 ├── UserProfile       (OneToOneField)   — XP, coins, HP, level, streak
 ├── FriendList        (OneToOneField)   — ManyToMany friend graph
 ├── Task              (ForeignKey)      — quests with XP/coin rewards
 └── FriendRequest     (ForeignKey ×2)  — sender/receiver with is_active flag

Enemy                  — standalone, shared across all users
Item                   — shop catalog
InventoryItem          (ForeignKey → UserProfile + Item) — owned items
EnemyAttackLog         (ForeignKey → User, Enemy, Task) — combat history
```

**Key design decisions:**

- **`OneToOneField` for UserProfile** — ensures every `User` has exactly one profile. Auto-created on registration via Django's `post_save` signal.
- **`ManyToManyField` for FriendList.friends** — models a symmetric graph of mutual friendships. The `unfriend()` method removes the relationship from both sides manually.
- **`FriendRequest` as an explicit model** — rather than a direct M2M, friend requests have lifecycle state (`is_active`) and ownership (`sender`, `receiver`), making accept/decline/cancel operations clean and auditable.
- **`InventoryItem` as a join table with extra data** — instead of a raw M2M between `UserProfile` and `Item`, the `InventoryItem` model adds a `quantity` column, enabling item stacking.

**Model-level business logic (no fat views):**

```python
# Task model — auto-sets due_date and computes overdue status
def save(self, *args, **kwargs):
    if self.due_date is None and not self.pk:
        self.due_date = timezone.now().date() + timezone.timedelta(days=1)
    super().save(*args, **kwargs)

@property
def is_overdue(self):
    if self.due_date and not self.complete:
        return timezone.now().date() > self.due_date
    return False
```

```python
# UserProfile — XP/coin/health all managed internally
def mark_as_complete(self):
    if not self.complete:
        self.complete = True
        self.completed_at = timezone.now()
        self.save()
        self.user.userprofile.increase_xp(self.xp_offered)
        self.user.userprofile.increase_coins(self.coins_offered)
```

---

### 2. Authentication & Session Management

Django's built-in authentication system is used throughout with zero external dependencies.

- **Login:** `CustomLoginView` extends Django's `LoginView`, overriding `get_success_url()` to redirect to the dashboard.
- **Registration:** `RegisterPage` uses `UserCreationForm` (Django built-in), logs the user in immediately after form submission.
- **Route protection:** All authenticated views use `LoginRequiredMixin` (CBVs) or `@login_required` (FBVs).
- **Auto-redirect:** Already-authenticated users visiting `/login` or `/register` are redirected to the dashboard via a `get()` override.

**Django Signals — automatic profile bootstrapping:**
```python
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def create_friend_list(sender, instance, created, **kwargs):
    if created:
        FriendList.objects.create(user=instance)
```
No view code is needed — the moment a `User` is saved for the first time, both their `UserProfile` and `FriendList` are created automatically.

---

### 3. Task Management (CRUD)

The task system is the core of the application. Tasks ("quests") have:

| Field | Type | Purpose |
|---|---|---|
| `title` | CharField | Quest name |
| `description` | TextField | Optional details |
| `difficulty` | CharField (choices) | Easy / Medium / Hard / Epic |
| `category` | CharField (choices) | Study / Work / Health / etc. |
| `xp_offered` | IntegerField | XP reward on completion |
| `coins_offered` | IntegerField | Gold reward on completion |
| `due_date` | DateField | Deadline (auto-set to tomorrow) |
| `complete` | BooleanField | Completion state |
| `completed_at` | DateTimeField | Timestamp of completion |

**Views used:**

```python
class TaskCreate(LoginRequiredMixin, CreateView): ...   # New quest
class TaskUpdate(LoginRequiredMixin, UpdateView): ...   # Edit quest
class TaskDelete(LoginRequiredMixin, DeleteView): ...   # Abandon quest
class TaskDetail(LoginRequiredMixin, DetailView): ...   # Quest details

@login_required
def mark_task_complete(request, task_id): ...           # Complete quest → triggers XP/coin reward
```

**Dashboard (`TaskAndInventoryView`)** fetches tasks, profile stats, and inventory in a single view, passing them all as context to the template:

```python
tasks = Task.objects.filter(user=user)
if search_input:
    tasks = tasks.filter(title__icontains=search_input)   # Live search
```

---

### 4. RPG Progression Engine

The entire leveling and health system lives inside `UserProfile` model methods — zero game logic in views.

#### XP & Leveling

```python
def update_level_and_health(self):
    level_thresholds = {level: 1000 * level for level in range(1, 51)}
    for level, threshold in level_thresholds.items():
        if self.total_exp >= threshold:
            self.level = level
    self.max_health = 100 + (self.level * 5)
    self.required_xp = (self.level + 1) * 1000
    self.save()
```

- **50 levels**, each requiring `level × 1,000` total XP to reach
- Level 1 → 50 requires accumulating 1,000 → 50,000 XP
- Max HP scales linearly: `100 + (level × 5)` → ranges from 105 HP (Lv.1) to 350 HP (Lv.50)

#### Progress Bars (Computed Properties)
```python
@property
def xp_progress_percent(self):
    current_level_threshold = self.level * 1000
    next_level_threshold = (self.level + 1) * 1000
    xp_in_current_level = self.total_exp - current_level_threshold
    xp_needed = next_level_threshold - current_level_threshold
    return min(100, max(0, int((xp_in_current_level / xp_needed) * 100)))

@property
def health_percent(self):
    return min(100, max(0, int((self.health / self.max_health) * 100)))
```
Both are exposed directly to the Django template as `{{ profile.xp_progress_percent }}` — no calculation in the view or template.

#### Streak Tracking
```python
def record_task_completion(self):
    today = timezone.now().date()
    if self.last_completed_date:
        delta = (today - self.last_completed_date).days
        if delta == 1:
            self.current_streak += 1     # Consecutive day
        elif delta > 1:
            self.current_streak = 1      # Streak broken, restart
    else:
        self.current_streak = 1
    self.longest_streak = max(self.longest_streak, self.current_streak)
    self.last_completed_date = today
    self.save()
```

---

### 5. Combat System

The combat system ties together the task manager and the game — **overdue tasks directly affect combat outcomes**, creating a meaningful consequence loop.

#### Damage Formula
```
damage_received = enemy.damage_strength × count(overdue_tasks)
```

The more tasks you neglect, the harder enemies hit. This is computed live:

```python
@login_required
def fight_enemy(request, enemy_id):
    overdue_count = Task.objects.filter(
        user=request.user,
        complete=False,
        due_date__lt=timezone.now().date()
    ).count()
    damage = enemy.damage_strength * max(1, overdue_count)
    profile.take_damage(damage)
```

#### Player Attack Formula
```
base_damage = 5 + (level × 2) + optional_weapon_bonus
```

Players attack enemies with level-scaled damage. Using a weapon item adds bonus damage from the item's `damage` field.

#### Enemy Defeat & Rewards
When an enemy's HP reaches 0:
```python
xp_reward = enemy.max_health * 2
coin_reward = enemy.max_health
profile.increase_xp(xp_reward)
profile.increase_coins(coin_reward)
enemy.health = enemy.max_health   # Enemy resets for next fight
```

#### Death & Revival
```python
if profile.health <= 0:
    profile.health = profile.max_health // 2   # Revived at 50% HP
    profile.save()
```
Players cannot die permanently — they are revived with a penalty, incentivizing task completion to avoid future damage.

---

### 6. Item Economy & Inventory

A full in-game economy simulates resource management and strategic decision-making.

#### Item Model
```python
class Item(models.Model):
    name        # e.g. "Iron Sword", "Health Potion"
    damage      # > 0 = weapon
    healing     # > 0 = potion
    price       # Cost in gold coins
    rarity      # Common / Uncommon / Rare / Epic / Legendary

    @property
    def item_type(self):
        if self.damage > 0: return 'weapon'
        if self.healing > 0: return 'potion'
        return 'misc'
```

#### Purchasing Logic (no duplicate rows)
```python
class PurchaseItemView(LoginRequiredMixin, View):
    def post(self, request, item_id):
        if profile.total_coins >= item.price:
            profile.total_coins -= item.price
            profile.save()
            inv_item, created = InventoryItem.objects.get_or_create(
                user=profile, item=item, defaults={'quantity': 1}
            )
            if not created:
                inv_item.quantity += 1   # Stack, don't duplicate
                inv_item.save()
```

#### Item Usage
```python
@login_required
def use_inventory_item(request, item_id):
    result = inv_item.use_item()
    if result < 0:
        messages.success(request, f"❤️ Restored {abs(result)} HP.")
    inv_item.quantity -= 1
    if inv_item.quantity <= 0:
        inv_item.delete()   # Clean up zero-quantity rows
```

---

### 7. Social System

A complete social graph built on top of Django's `User` model.

#### Friend Requests — State Machine
```
[Pending] → accept() → [Accepted, is_active=False]
          → decline() → [Declined, is_active=False]
          → cancel()  → [Cancelled, is_active=False]
```

Accepting a request creates a **bidirectional** friendship:
```python
def accept(self):
    receiver_friend_list = FriendList.objects.get(user=self.receiver)
    receiver_friend_list.add_friend(self.sender)
    sender_friend_list = FriendList.objects.get(user=self.sender)
    sender_friend_list.add_friend(self.receiver)
    self.is_active = False
    self.save()
```

#### Friend View — Aggregated Profile Data
```python
for friend in friends:
    friend_info = {
        'username': friend.username,
        'total_exp': friend.userprofile.total_exp,
        'health': friend.userprofile.health,
        'level': friend.userprofile.level,
    }
```

Each friend card shows their level, XP, and current HP — creating social visibility and mild competition.

---

### 8. Leaderboard

```python
class LeaderboardView(LoginRequiredMixin, TemplateView):
    def get_context_data(self, **kwargs):
        context['rankings'] = UserProfile.objects.all().order_by('-total_exp')[:20]
        context['profile'] = self.request.user.userprofile
        return context
```

Top 20 players by total XP, with the current user's profile highlighted. A single ORM query with `order_by` and slice — no pagination needed at this scale.

---

### 9. Frontend & Templates

The frontend uses **Django Template Language (DTL)** with a base layout (`main.html`) and a custom CSS design system.

**Template inheritance tree:**
```
main.html (base layout: navbar, messages, CSS vars)
 ├── task_list.html      (dashboard)
 ├── shop.html           (item store)
 ├── challenges.html     (enemy list)
 ├── enemy_detail.html   (combat screen)
 ├── allies.html         (friends)
 ├── leaderboard.html    (rankings)
 ├── profile.html        (player stats)
 ├── login.html
 ├── register.html
 └── task_form.html      (create/edit quest)
```

**CSS Design System** uses CSS custom properties for a consistent theme:
```css
--gold: hsl(38, 90%, 55%);
--gradient-gold: linear-gradient(135deg, #f59e0b, #d97706);
--bg-card: rgba(255, 255, 255, 0.04);
--border-gold: rgba(245, 158, 11, 0.3);
--font-heading: 'Cinzel', serif;
```

Progress bars are rendered directly from computed model properties:
```html
<div class="stat-bar-fill" style="width: {{ profile.xp_progress_percent }}%;"></div>
<div class="stat-bar-fill" style="width: {{ profile.health_percent }}%;"></div>
```

---

## 🎯 Impact & What It Demonstrates

### Behavioral Impact
The project addresses a real UX problem — **low engagement with productivity tools** — through applied game design:

| Traditional To-Do App | LifeRPG |
|---|---|
| Checkbox completion | XP + level-up animation |
| Missed deadline = nothing | Missed deadline = enemy deals more damage |
| No currency/economy | Gold coins → shop → strategic item use |
| No social layer | Friend requests, ally profiles, leaderboard |
| Progress invisible | HP bars, XP bars, streak counter, profile page |

### Technical Demonstration

| Skill | Evidence in this project |
|---|---|
| **Django ORM** | 8 models, FK/O2O/M2M relationships, custom `save()`, `@property` computed fields |
| **Python** | Dict comprehensions, timezone logic, property decorators, clean OOP in models |
| **Web Architecture** | Full MVT pattern, CBV + FBV hybrid, `LoginRequiredMixin`, signals |
| **Database Design** | Normalized schema, join tables with extra columns (`InventoryItem`), M2M friend graph |
| **Business Logic** | All game rules encapsulated in model methods — views remain thin and clean |
| **Django Admin** | Admin panel configured for all models for content management |
| **Defensive Programming** | `hasattr` guards on friend data, `max(1, overdue_count)` floor for damage, `.delete()` cleanup on zero-quantity items |
| **Full-stack Ownership** | Designed schema → implemented backend → built templates → styled UI end-to-end |

### Project Scale

| Metric | Count |
|---|---|
| Django models | 8 |
| Views (CBV + FBV) | 20+ |
| URL routes | 20+ |
| Template files | 12 |
| Lines of Python (models + views) | ~700 |
| Game mechanics implemented | 5 (leveling, combat, economy, social, streaks) |

---

## 📁 Project Structure

```
Django Project/
├── todo_list/
│   ├── base/                        # Core application
│   │   ├── models.py                # 8 Django models + signals
│   │   ├── views.py                 # 20+ CBV/FBV views
│   │   ├── urls.py                  # URL routing
│   │   ├── utils.py                 # Helper: get_friend_request_or_false()
│   │   ├── admin.py                 # Admin panel config
│   │   ├── templates/base/          # 12 HTML templates
│   │   └── static/
│   │       ├── CSS/index.css        # Design system
│   │       ├── JS/                  # Health bar animations
│   │       └── image/               # Background assets
│   ├── todo_list/                   # Django project config
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   ├── manage.py
│   └── db.sqlite3                   # SQLite database
├── requirements.txt
└── README.md
```

---

<p align="center">
  <strong>Built with Python · Django 5.0 · SQLite · Vanilla CSS</strong><br>
  <em>2nd Semester Academic Project</em>
</p>
