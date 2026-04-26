# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Django 5.2 task management web application (Spanish-language UI). Users can create, assign, and track tasks with status/priority workflows. Built with Django templates + Bootstrap 5 (no REST API).

## Common Commands

```bash
# Activate virtual environment (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Start dev server
python manage.py runserver

# Run all tests
python manage.py test

# Run tests for a specific app
python manage.py test accounts
python manage.py test tasks

# Run a single test class
python manage.py test tasks.tests.test_models.TaskModelTest
```

## Architecture

Two Django apps inside the `config/` project package:

**`accounts/`** — User auth & profiles
- Extends Django's User model via a `Profile` model (OneToOneField) with bio and avatar fields
- Profile is auto-created via a `post_save` signal on User
- Views: register, login/logout (Django built-ins), profile edit, password change

**`tasks/`** — Core task management
- `Task` model: title, description, status (pending/in_progress/completed), priority (low/medium/high), created_by (FK→User), assigned_to (FK→User, nullable), due_date, and an `is_overdue` computed property
- Views use class-based views with `LoginRequiredMixin`; all task views require authentication
- Dashboard (`home`) shows stats (total, pending, in_progress, completed) and recent tasks
- `TaskListView` supports filtering by search text, status, priority, and assignment (all/mine created/mine assigned)

**`templates/`** — All HTML templates at project root
- `base.html` uses Bootstrap 5.3.3 (CDN), Bootstrap Icons, and Google Fonts (Inter)
- UI language is Spanish throughout

**`static/css/style.css`** — Custom styles on top of Bootstrap

## URL Structure

| Pattern | View |
|---------|------|
| `/` | Dashboard (home) |
| `/tasks/` | Task list with filters |
| `/tasks/create/` | Create task |
| `/tasks/<pk>/` | Task detail |
| `/tasks/<pk>/edit/` | Edit task |
| `/tasks/<pk>/delete/` | Delete task |
| `/tasks/completed/` | Completed tasks only |
| `/accounts/register/` | Registration |
| `/accounts/login/` | Login |
| `/accounts/profile/` | Profile view/edit |
| `/accounts/change-password/` | Password change |

## Key Design Decisions

- `assigned_to` uses `SET_NULL` on delete; `created_by` uses `CASCADE`
- Media files (avatars) served under `/media/` in DEBUG mode only — configured in `config/urls.py`
- Tests are scaffolded with TODO placeholders in `accounts/tests/` and `tasks/tests/` but not yet implemented
- SQLite database (`db.sqlite3`) is used for development; the file is in the repo root
- `LOGIN_REDIRECT_URL = 'home'`, `LOGOUT_REDIRECT_URL = 'login'`
