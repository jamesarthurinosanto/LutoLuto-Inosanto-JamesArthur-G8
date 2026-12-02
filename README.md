# LutoLuto

A recipe management website built with **Django** and a **Supabase (PostgreSQL)** database.
Plain HTML templates, no JavaScript framework, no mobile app.

* **Visitors** can browse, search and read recipes.
* **Logged-in users** can save recipes, and submit their own. A submitted recipe is **not** shown on the site: it goes to the admin as *pending*, and the admin accepts or rejects it. Authors can follow the status (and any rejection note) under *My recipes*, fix a rejected/pending recipe, and resubmit.
* **Admins** have a dashboard with a review queue and full CRUD on **recipes** and **users**.
* Clicking a recipe opens its own page with the full recipe and its author.

## Project layout

```
LutoLuto/
├── manage.py
├── requirements.txt
├── .env / .env.example      # config (the real .env is git-ignored)
├── .gitignore
├── lutoluto/                # project: settings, urls, wsgi/asgi
├── main/                    # public site: recipes, search, detail, submit, save
├── users/                   # custom User model, login (by email), register, account, my recipes
├── dashboard/               # admin-only: review queue + CRUD for recipes and users
├── templates/
│   ├── base.html
│   ├── 403.html, 404.html
│   ├── main/  users/  dashboard/  partials/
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
python manage.py enable_rls       # IMPORTANT for Supabase, see below
python manage.py createsuperuser  # asks for email, first/last name, password; becomes your admin
python manage.py runserver
```

Open http://127.0.0.1:8000/ and log in with the superuser's **email** (there are no usernames). Admins are sent to
`/dashboard/` after logging in. Commit the generated `migrations/` folders.

### The `.env` file

| Variable | Where to find it in Supabase |
| --- | --- |
| `SECRET_KEY` | Generate: `python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"` |
| `DEBUG` | `True` locally, `False`/blank in production |
| `DB_NAME` | `postgres` (default Supabase database) |
| `DB_USER` | Project → **Connect** → *Session pooler* → user (`postgres.<project-ref>`) |
| `DB_PASSWORD` | The database password you set at project creation (Project Settings → Database → *Reset database password* if lost) |
| `DB_HOST` | Same connection string, e.g. `aws-0-<region>.pooler.supabase.com` |
| `DB_PORT` | `5432` (Session pooler) |

Use the **Session pooler** string: Supabase's direct connection is IPv6-only and fails on many networks.

### Why `enable_rls`?

Supabase exposes every table in the `public` schema through its REST API, and the `anon` key is public.
Tables created by Django start with Row Level Security **off**, which would let anyone with your anon key read
`users_user` (including password hashes). `python manage.py enable_rls` turns RLS on for all tables with no
policies. Django is unaffected because it connects as the `postgres` role, which bypasses RLS.
Run it again after any migration that creates new tables.

## Notes

* Dependencies: only **Django** and **psycopg** (Django can't talk to PostgreSQL without a driver). Recipe photos are stored as links (no Pillow), and `.env` is read by a small built-in loader (no python-dotenv).
* Admin role = a user whose `role` is `admin`. Create more admins from the dashboard (*Users → Edit → Role*).
* Deleting a user also deletes their recipes (the confirm page warns about this). To keep the recipes, untick **Account is active** instead.
* Static files are served by `runserver` only when `DEBUG=True`. For production, serve `python manage.py collectstatic` output with your web server, set `ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` in `lutoluto/settings.py`, and consider adding `SESSION_COOKIE_SECURE` / `CSRF_COOKIE_SECURE`.

## Passwords and database tables

* **Password rule:** at least 5 characters, nothing else (`AUTH_PASSWORD_VALIDATORS` in `lutoluto/settings.py`). Different users may use the same password.
* **Tables you will see in Supabase:** `users_user`, `main_recipe`, `main_favorite`, plus Django essentials: `django_migrations`, `django_session` (logins), `django_content_type`, and `auth_group`, `auth_permission`, `auth_group_permissions`. The last three are created by Django's `auth` app itself and cannot be removed without breaking `migrate`; they are unused. The Django admin site (`django_admin_log`) and the user-to-group/permission tables were removed.

## Starting over (if you already ran an earlier version)

The user model changed, which Django can't migrate in place. Delete `users/migrations/0*.py` and `main/migrations/0*.py`, then run this in the Supabase SQL editor (it only touches this project's tables):

```sql
DROP TABLE IF EXISTS main_favorite, main_recipe, users_user_user_permissions, users_user_groups,
  users_user, django_admin_log, django_session, django_content_type, auth_group_permissions,
  auth_permission, auth_group, django_migrations CASCADE;
```

Then repeat the `makemigrations` / `migrate` / `enable_rls` / `createsuperuser` steps above.
