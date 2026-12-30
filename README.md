# Open When You Need Me

A personalised, vintage stationery-inspired New Year 2027 web application gifted by **Priyam** to **Muthu (Muthe)**.

> *"You don't need to have everything figured out. Take your time, discover yourself, and remember that someone believes in you."*

---

## Features

- **Home & New Year Surprise** — Large vintage wax-seal envelope revealing an editable New Year 2027 letter, today's date, a consistent daily reminder, a button to draw another reminder, quick access links, an optional celebratory countdown to June 30, 2027, and the **Need a hug?** corner (virtual hug or explicitly confirmed Telegram hug request).
- **Open When** — 18 unique handwritten-style vintage envelopes with mood filtering, repeatable opening/closing, and persistent favourites. Never sends notifications.
- **My Little Steps** — Private personal to-do list with categories, optional priority, optional due date, notes, views (`Today`, `Upcoming`, `All tasks`, `Completed`), search, filters, editing, reopening, deletion, and gentle progress messages.
- **Little Wins** — Achievement journal with chronological timeline, month/category filters, editing, deletion, two separated actions (**Save privately** vs **Save and share with Priyam**), message preview, explicit confirmation, honest delivery status, duplicate prevention, and manual retry.
- **Quiet Corner** — Strictly private journaling space with optional prompts, date filtering, edit/delete confirmation, and Markdown/JSON export. No scoring or external sharing.
- **Through My Eyes** — Editable appreciation cards with a **"Remind me who I am"** random highlight button.
- **Monthly Letters** — Six sealed envelopes (January–June 2027) gated server-side by date in the configured timezone (`Asia/Colombo` by default).
- **Future Me & Six-Month Reflection** — Digital time capsule with customisable opening date (defaults to June 30, 2027), countdown, emergency delete, and a warm six-month reflection summary with export and Priyam's closing letter.

---

## Privacy & Security Notes

- **Authentication**: Protected behind a salted `bcrypt` password hash stored in `APP_PASSWORD_HASH`. Plaintext passwords are never stored. Every view is blocked until authenticated.
- **Selective Sharing**: Only explicitly confirmed **Little Wins** shares (title, category, feeling, date only—never description or reflection) and **Hug requests** are ever sent to Telegram. Tasks, journals, opened letters, favourites, and time capsules are never sent.
- **Server-Side Gating**: Future monthly letter bodies and sealed time capsule text are omitted server-side before their unlock date.
- **Important Honesty Note**: Repository owners or server administrators with direct access to the source files or database can technically inspect stored records and future letter JSON files unless additional application-level encryption is added. Time capsules use application-level date gating, **not** cryptographic time-locking.
- **No Tracking**: No third-party analytics, hidden monitoring, or AI APIs are used.

---

## 1. Running Locally on Windows

### Prerequisites
- Python 3.11+ (tested on Python 3.12)

### Create a virtual environment & install dependencies

Open PowerShell inside `D:\open_when_you_need_me`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Configure environment variables

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

### Configure secure authentication

Generate a salted `bcrypt` hash for your chosen passphrase:

```powershell
python scripts/generate_password_hash.py
```

Copy the printed `APP_PASSWORD_HASH=...` line into your `.env` file.

> For a quick isolated local preview before setting a password, you can temporarily set `ALLOW_UNAUTHENTICATED_LOCAL=true` in `.env`. Always set it back to `false` (and set `APP_PASSWORD_HASH`) before sharing or deploying.

### Run the application

```powershell
streamlit run app.py
```

Open the local URL shown in the terminal (typically `http://localhost:8501`).

---

## 2. Setting Up Telegram Notifications (Optional)

### Create a bot with BotFather
1. Open Telegram and search for **`@BotFather`**.
2. Send `/newbot`.
3. Follow the prompts to pick a display name (e.g., *Open When Little Wins*) and a unique username ending in `bot`.
4. Copy the **HTTP API token** provided by BotFather (`123456789:ABC...`).

### Obtain your Telegram Chat ID
1. Search for your new bot in Telegram and send it `/start` (or any message like `hi`).
2. Visit this URL in your browser (replacing `<YOUR_TOKEN>` with your bot token):
   ```text
   https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates
   ```
3. Look for `"chat":{"id":123456789,...}` in the JSON response. That number is your `TELEGRAM_CHAT_ID`.

### Save credentials securely
Add both values to `.env` (for local use) or Streamlit Cloud Secrets (for cloud deployment):

```env
TELEGRAM_BOT_TOKEN=123456789:YOUR_REAL_TOKEN
TELEGRAM_CHAT_ID=123456789
```

**Never commit `.env` or `.streamlit/secrets.toml` to Git.**

### Send a manual test notification

```powershell
python scripts/test_telegram.py
```

Confirm you receive the test message in Telegram.

---

## 3. Running Automated Tests

All tests use isolated temporary SQLite databases and **mocked Telegram HTTP requests**—zero real Telegram messages are ever sent.

```powershell
pytest -v
```

---

## 4. Customising Personal Letters & Content

All personal writing lives inside `content/` as plain UTF-8 JSON files. You can edit them without touching Python code:

| File | Purpose |
| --- | --- |
| `content/welcome_letter.json` | New Year 2027 homepage surprise letter |
| `content/letters.json` | All 18 "Open When" envelopes |
| `content/reminders.json` | 52 supportive daily reminders |
| `content/through_my_eyes.json` | Editable admiration cards (replace samples with personal memories!) |
| `content/monthly_letters.json` | Six sealed monthly letters (Jan–Jun 2027) |
| `content/closing_letter.json` | Personal June 30, 2027 closing reflection letter |

To preview future unlock dates locally during testing, temporarily set `APP_TODAY_OVERRIDE=2027-03-15` in `.env` and restart the app. Remember to remove it afterwards.

---

## 5. Deploying to Streamlit Community Cloud (with Persistent PostgreSQL)

### Important Hosting Limitation
Streamlit Community Cloud's local filesystem is **ephemeral**: if you use SQLite there, your tasks, achievements, journals, and time capsules can be wiped on restarts or redeploys. **Always use PostgreSQL for cloud deployments.**

### Step-by-step
1. **Create a private Git repository** on GitHub and push this folder. Double-check that `.env`, `.streamlit/secrets.toml`, and `data/` are NOT committed (`git status`).
2. **Create a PostgreSQL database** (for example, on Neon, Supabase, or Railway). Copy the connection string:
   `postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require`
3. **Uncomment the PostgreSQL driver** in `requirements.txt`:
   ```text
   psycopg[binary]>=3.1.18,<4.0.0
   ```
4. **Deploy on Streamlit Community Cloud**:
   - Sign in at `share.streamlit.io`.
   - Select your **private** GitHub repo, branch `main`, main file `app.py`.
   - Open **Advanced settings → Secrets** and paste your secrets following `.streamlit/secrets.toml.example` (`DATABASE_URL`, `APP_PASSWORD_HASH`, `APP_TIMEZONE`, and optional `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID`).
   - Click **Deploy**.
5. **Verify**:
   - Confirm the password gate appears.
   - Sign in, add a test task, refresh/reboot the app, and confirm it persists.

---

## 6. Backing Up & Restoring Data

### Local SQLite
- **Backup**: Close the app and copy `data\open_when.db` to a safe private backup folder (e.g., `backups\open_when_2027-01-31.db`).
- **Restore**: Close the app and copy your backup file back to `data\open_when.db`.

### Cloud PostgreSQL
- **Backup**:
  ```bash
  pg_dump "postgresql://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require" > open_when_backup.sql
  ```
- **Restore**:
  ```bash
  psql "postgresql://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require" < open_when_backup.sql
  ```

### In-app personal exports
- **Quiet Corner**: Export journal entries anytime as Markdown or JSON.
- **Future Me → Six-Month Reflection**: Export achievements & reflections as Markdown or JSON.

---

## Project Structure

```text
open_when_you_need_me/
    app.py
    requirements.txt
    README.md
    .env.example
    .gitignore
    .streamlit/
        config.toml
        secrets.toml.example
    assets/
        styles.css
        decorations/
    content/
        welcome_letter.json
        letters.json
        reminders.json
        through_my_eyes.json
        monthly_letters.json
        closing_letter.json
    views/
        auth.py
        home.py
        open_when.py
        tasks.py
        little_wins.py
        quiet_corner.py
        through_my_eyes.py
        monthly_letters.py
        future_me.py
    services/
        database.py
        authentication.py
        telegram_service.py
        task_service.py
        achievement_service.py
        journal_service.py
        favourite_service.py
        time_capsule_service.py
        reflection_service.py
    components/
        navigation.py
        envelope.py
        cards.py
        notifications.py
    models/
        database_models.py
    utils/
        config.py
        date_utils.py
        validators.py
        content_loader.py
    scripts/
        generate_password_hash.py
        test_telegram.py
    tests/
        conftest.py
        test_authentication.py
        test_tasks.py
        test_achievements.py
        test_telegram.py
        test_monthly_letters.py
        test_time_capsule.py
        test_journal_and_content.py
```
