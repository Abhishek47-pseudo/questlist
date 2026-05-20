<p align="center">
  <img src="https://img.shields.io/badge/Django-5.0-092E20?style=for-the-badge&logo=django&logoColor=white" />
  <img src="https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" />
</p>

<h1 align="center">⚔️ QuestList</h1>
<h3 align="center"><em>Slay Your Tasks. Level Up Your Life.</em></h3>

<p align="center">
A gamified task management application built with Django that transforms your mundane to-do list into an RPG adventure. Earn XP, collect coins, buy items, fight enemies, and level up — all by completing your real-life tasks.
</p>

---

## 🎮 The Concept

**QuestList** reimagines productivity as an RPG journey. Instead of just checking off boring tasks, you:

- 🗡️ **Complete quests** (tasks) to earn **XP** and **Gold Coins**
- 📈 **Level up** as you accumulate experience (50 levels!)
- ❤️ **Manage your health** — overdue tasks summon enemies that deal damage
- 🛒 **Visit the shop** to buy healing potions and weapons with your hard-earned coins
- ⚔️ **Fight enemies** that grow stronger based on your neglected tasks
- 🤝 **Add allies** (friends) to your party and track each other's progress
- 🎒 **Build your inventory** with items that have real in-game effects

> *"What if completing homework felt like slaying dragons?"*

---

## ✨ Features

### Core Task System
- **Create, update, and delete tasks** with XP and coin rewards
- **Mark tasks complete** to instantly earn rewards
- **Due date tracking** — overdue tasks have consequences!
- **Search** through your quest log

### RPG Progression
- **Experience Points (XP)** — Earned by completing tasks
- **50-Level System** — Each level requires `level × 1000` XP
- **Health Points (HP)** — Scales with your level (`100 + level × 5`)
- **Gold Coins** — In-game currency earned through quests

### Combat System
- **Enemies** with unique stats (health, damage, attack frequency)
- **Damage calculation** based on your overdue tasks count
- **Items** — Weapons deal damage to enemies, potions restore your health
- **Enemy display pictures** for visual immersion

### Social Features
- **Friends/Allies system** — Add, remove, and view friends
- **Friend profiles** — See their XP, health, and level
- **Friend requests** — Send, accept, and decline

### Economy
- **Item Shop** — Purchase items with gold coins
- **Inventory management** — Track your collected items
- **Healing items** — Restore health points
- **Weapons** — Deal damage to enemies during challenges

---

## 🏗️ Architecture

```
todo_list/
├── base/                           # Main application
│   ├── models.py                   # Data models
│   │   ├── Task                    # Quest/task with XP & coin rewards
│   │   ├── UserProfile             # Player stats (XP, coins, HP, level)
│   │   ├── Enemy                   # Enemies with damage & health
│   │   ├── EnemyAttackLog          # Combat history
│   │   ├── Item                    # Shop items (weapons & potions)
│   │   ├── InventoryItem           # Player's owned items
│   │   ├── FriendList              # Mutual friend relationships  
│   │   └── FriendRequest           # Pending friend requests
│   ├── views.py                    # Views (CBV + FBV)
│   ├── urls.py                     # URL routing
│   ├── admin.py                    # Django admin configuration
│   ├── templates/base/             # HTML templates
│   │   ├── main.html               # Base layout with navigation
│   │   ├── task_list.html          # Dashboard (tasks + inventory + stats)
│   │   ├── login.html / register.html
│   │   ├── shop.html               # Item shop
│   │   ├── allies.html             # Friends list
│   │   ├── challenges.html         # Enemy encounters
│   │   ├── enemy_detail.html       # Combat screen
│   │   └── task_form.html          # Create/edit task
│   └── static/
│       ├── CSS/                    # Stylesheets
│       ├── JS/                     # JavaScript (health bar)
│       └── image/                  # Background images
└── todo_list/                      # Django project config
    ├── settings.py
    ├── urls.py
    └── wsgi.py
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- pip

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd "Django Project - Copy (3)"
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv .env
   # Windows
   .env\Scripts\activate
   # macOS/Linux
   source .env/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run database migrations**
   ```bash
   cd todo_list
   python manage.py migrate
   ```

5. **Create a superuser** (for admin panel access)
   ```bash
   python manage.py createsuperuser
   ```

6. **Start the development server**
   ```bash
   python manage.py runserver
   ```

7. **Open your browser** and navigate to `http://127.0.0.1:8000/`

### Setting Up Game Content

After starting the server, visit `http://127.0.0.1:8000/admin/` to:
- Add **Enemies** with display pictures, damage stats, and health
- Add **Items** (weapons & healing potions) to the shop with prices
- View and manage **User Profiles**, **Tasks**, and **Friend Lists**

---

## 🎯 Game Mechanics

### Leveling System
| Level Range | XP Required per Level | Max HP |
|:-----------:|:---------------------:|:------:|
| 1-10        | 1,000 - 10,000       | 105 - 150 |
| 11-25       | 11,000 - 25,000      | 155 - 225 |
| 26-50       | 26,000 - 50,000      | 230 - 350 |

### Combat Damage Formula
```
damage_received = enemy.damage_strength × count(overdue_tasks)
```
> The more tasks you neglect, the harder enemies hit! 💀

### Item Types
- **⚔️ Weapons**: Deal direct damage to enemies
- **🧪 Potions**: Restore health points (capped at max HP)

---

## 🛣️ Roadmap

- [x] User authentication (login/register/logout)
- [x] Task CRUD with XP & coin rewards
- [x] Leveling system (50 levels)
- [x] Health & damage system
- [x] Item shop & inventory
- [x] Enemy challenges with damage preview
- [x] Friends/allies system
- [ ] Turn-based combat loop
- [ ] Task categories & priorities
- [ ] Daily quests & streaks
- [ ] Achievements & badges
- [ ] Leaderboard
- [ ] Boss battles
- [ ] Party system (collaborative tasks)
- [ ] Profile page with avatar

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

<p align="center">
  <strong>Built with ❤️ and Django</strong><br>
  <em>Originally created as a 2nd semester project</em>
</p>
