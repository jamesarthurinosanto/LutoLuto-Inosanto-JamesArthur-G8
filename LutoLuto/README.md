# LutoLuto

A recipe website built with **Django** and a **Supabase (PostgreSQL)** database. Plain HTML templates.

> **Access controls are intentionally removed in this version.**
> * Anyone can open **Share a recipe** without logging in (they type their name as the author).
> * The **Dashboard** (`/dashboard/`) has no login or role check: anyone who can reach the site can approve, reject, edit and delete recipes and users.
> * There are no roles any more. Do not deploy this publicly.

## What it does

* **Everyone:** browse, search and read recipes; open a recipe page with its author; share a recipe (it stays *pending* until approved in the dashboard).
* **Optional accounts** (register / log in): save recipes, see the status of recipes shared while logged in under *My recipes*, edit a pending or rejected one.
* **Dashboard:** review queue (approve / reject with a note), and create / read / update / delete for recipes and users.

## Layout

```
LutoLuto/
├── manage.py, requirements.txt, .env(.example), .gitignore
├── lutoluto/      project settings and urls
├── main/          recipes: home, detail, share form, save
├── users/         accounts: login (by email), register, account, My recipes, Saved
├── dashboard/     review queue + CRUD for recipes and users
├── templates/     base.html, 404.html, main/, users/, dashboard/, partials/
└── static/css/style.css
```

## Setup

Requires Python 3.10+.

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt   # Django + the PostgreSQL driver

cp .env.example .env              # then fill in .env (see comments inside)

python manage.py makemigrations users main
python manage.py migrate
python manage.py enable_rls       # keeps Supabase's public API from reading your tables
python manage.py runserver
```

Open http://127.0.0.1:8000/ and go to **Dashboard** in the top bar. Commit the generated `migrations/` folders.

If you already migrated an earlier version, the same `makemigrations` / `migrate` steps apply the changes
(`role` and `reviewed_by` removed, `author` made optional, `author_name` added).

### The `.env` file

| Variable | Where to find it in Supabase |
| --- | --- |
| `SECRET_KEY` | Generate: `python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"` |
| `DEBUG` | `True` locally, `False`/blank in production |
| `DB_NAME` | `postgres` (default Supabase database) |
| `DB_USER` | Project → **Connect** → *Session pooler* → user (`postgres.<project-ref>`) |
| `DB_PASSWORD` | Database password set at project creation (Project Settings → Database → *Reset database password*) |
| `DB_HOST` | Same connection string, e.g. `aws-0-<region>.pooler.supabase.com` |
| `DB_PORT` | `5432` (Session pooler) |

## Notes

* **Passwords:** at least 5 characters, nothing else. Different users may share a password.
* **Dependencies:** only Django and psycopg (the PostgreSQL driver). Photos are stored as links; `.env` is read by a small built-in loader.
* **Why `enable_rls`:** Supabase exposes `public` tables through its REST API with a public anon key. This command turns Row Level Security on for every table with no policies; Django still works because it connects as `postgres`. Run it again after migrations that add tables.
* **Tables:** `users_user`, `main_recipe`, `main_favorite`, plus Django's `django_migrations`, `django_session`, `django_content_type` and the unused `auth_group`, `auth_permission`, `auth_group_permissions`. See `DATABASE_MODEL.txt`.
* **Production:** static files are served by `runserver` only when `DEBUG=True`; set `ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` in `lutoluto/settings.py` when deploying.
