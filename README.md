# TaskFlow

A multi-user Telegram task manager built with Python. TaskFlow is a learning project
focused on backend development, relational data modeling, and
separating Telegram interactions from application logic.

## Features

- Register users by Telegram user ID.
- Create tasks with a title, optional description and deadline, and priority.
- Browse paginated task lists, edit tasks, complete them, and confirm deletion.
- View pending tasks due today in the user's timezone.
- Create, reschedule, and delete reminders; browse upcoming unsent reminders.
- Receive reminders with a button to open the associated task.
- Configure an IANA timezone such as `Asia/Tehran`.
- View task counts and completion percentage.
- Cancel multi-step input using `/cancel`.

## Stack

Python 3.11+, pyTelegramBotAPI (`AsyncTeleBot`), SQLAlchemy, SQLite,
APScheduler 3.x, and python-dotenv. Runtime dependency versions are pinned in
`requirements.txt`; the development environment uses Python 3.11.4.

## Run locally

Clone this repository and open a terminal in its root directory. Create a Telegram
bot using `@BotFather` and obtain its API token.

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

### Linux or macOS

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and replace the placeholder:

```dotenv
API_TOKEN=your_telegram_bot_token_here
```

Start the application from the repository root:

```powershell
# Windows
.\.venv\Scripts\python.exe -m app.main
```

```bash
# Linux / macOS
.venv/bin/python -m app.main
```

Open a private conversation with the bot in Telegram and send `/start`. The token
can also be supplied through the `API_TOKEN` environment variable; an existing
environment value takes precedence over `.env`. Never commit an actual token.

The bot creates `app/db/telegram-task-manager.db` and its tables on first startup.
All users share this database. Run one bot process per token and database.
Stop it with Ctrl+C. The process must remain running for reminders to be delivered.

## Commands

| Command      | Behavior                                                            |
| ------------ | ------------------------------------------------------------------- |
| `/start`     | Register or refresh your account                                    |
| `/add`       | Create a task through guided input                                  |
| `/tasks`     | Browse all your tasks                                               |
| `/pending`   | Browse pending tasks                                                |
| `/completed` | Browse completed tasks                                              |
| `/today`     | Browse pending tasks due today in your timezone                     |
| `/reminders` | Browse future, unsent reminders for pending tasks                   |
| `/stats`     | Show total, pending, and completed counts and completion percentage |
| `/settings`  | Change your timezone                                                |
| `/timezone`  | Display your current timezone                                       |
| `/cancel`    | Cancel the current input flow                                       |
| `/help`      | Display available commands                                          |

Task buttons provide viewing, editing, completion, deletion, and reminder controls.
Statistics exclude deleted tasks. New users default to UTC; change the setting
before entering deadlines if you use another timezone.

## Architecture

```text
app/
  main.py                 # Handler registration, polling, scheduler lifecycle
  config.py               # Environment, paths, logging, shared settings
  bot/
    handlers/             # Commands, callbacks, message formatting
    states.py             # Multi-step conversation states
    reminder_delivery.py  # Telegram reminder delivery
  services/               # Validation, business rules, transaction boundaries
  db/
    models.py             # User, Task, Reminder entities
    database.py           # Engine and session factory
    repositories/         # Queries and persistence
responses.json            # Welcome and help messages
```

Services create their own sessions and transactions. Handlers offload synchronous
database operations with `asyncio.to_thread`. Task access is scoped to the current
user. Timestamps are stored in UTC and converted for display. APScheduler runs a
database-backed due-reminder scan every 30 seconds; overdue unsent reminders can
be picked up after a restart.
