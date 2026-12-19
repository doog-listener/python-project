# 🤖 AI Code Reviewer

A production-ready, full-stack web application where users paste source code,
pick a programming language, and get a detailed AI-generated code review —
bugs, security issues, complexity analysis, refactored code, an interview
readiness score, and more. Built with **Django + Django REST Framework** on
the backend and **Bootstrap 5 + vanilla JavaScript** on the frontend, backed
by **OpenAI or Google Gemini**.

This README explains **every file**, in plain language, plus full setup,
testing, and deployment instructions.

---

## 1. Features

- 🔐 JWT authentication (signup, login, logout, protected APIs)
- 📝 Paste code, pick from 12 languages, get an AI review
- 📊 Dashboard: total reviews, average score, favorite language, recent activity
- 🕓 Searchable, filterable, paginated review history
- 📄 Download any review as **PDF** or **Markdown**
- 🔍 Compare original vs AI-refactored code side by side
- 🌗 Dark mode, toast notifications, syntax highlighting, loading states
- 🧪 Automated tests (13 tests covering auth + review flows)
- 📚 Interactive Swagger API docs at `/api/docs/`
- 🐳 One-command Docker deployment with PostgreSQL
- 🛡️ Rate limiting, CORS, CSRF, input validation, secure password hashing

---

## 2. Tech Stack

| Layer      | Technology |
|------------|------------|
| Backend    | Python 3.12, Django 5, Django REST Framework |
| Auth       | JWT (`djangorestframework-simplejwt`) |
| Database   | SQLite (dev) / PostgreSQL (production) |
| AI         | OpenAI API **or** Google Gemini API (switchable via `.env`) |
| Frontend   | HTML5, CSS3, Bootstrap 5, vanilla JavaScript (no framework/build step) |
| Docs       | Swagger / OpenAPI (`drf-yasg`) |
| Deployment | Docker, docker-compose, Gunicorn, WhiteNoise |

---

## 3. Folder Structure

```
code-reviewer/
├── backend/
│   ├── backend_config/        # Django project settings, root URLs, WSGI/ASGI
│   │   ├── settings.py        # ⚙️ the app's "control panel" (env-driven config)
│   │   ├── urls.py            # top-level URL router
│   │   ├── wsgi.py / asgi.py  # server entrypoints
│   │
│   ├── accounts/               # 👤 users, auth, profile
│   │   ├── models.py          # custom User model (bio, avatar, favorite language)
│   │   ├── serializers.py     # signup/login/profile input & output shapes
│   │   ├── views.py           # signup, login, logout, profile API + HTML pages
│   │   ├── urls.py            # HTML page routes (/login/, /signup/, /profile/)
│   │   ├── admin.py           # Django admin config
│   │   └── tests.py           # auth unit tests
│   │
│   ├── review/                 # 📝 the core code-review feature
│   │   ├── models.py          # Review, FavoriteLanguage tables
│   │   ├── serializers.py     # review input/output shapes
│   │   ├── views.py           # submit review, history, dashboard stats
│   │   ├── urls.py            # HTML page routes (/dashboard/, /review/, /history/)
│   │   ├── services/
│   │   │   └── ai_service.py  # 🧠 talks to OpenAI/Gemini, parses the response
│   │   ├── prompts/
│   │   │   └── code_review_prompt.py  # the exact prompt sent to the AI
│   │   └── tests.py            # review unit tests (AI calls are mocked)
│   │
│   ├── api/                    # 🌐 central REST API wiring
│   │   ├── urls.py             # every /api/... endpoint in one place
│   │   ├── exceptions.py       # consistent JSON error responses
│   │   └── downloads.py        # PDF / Markdown export endpoints
│   │
│   ├── templates/               # server-rendered HTML pages
│   │   ├── base.html           # shared layout: navbar, dark mode, toasts
│   │   ├── accounts/           # login.html, signup.html, profile.html
│   │   └── review/             # dashboard.html, review.html, history.html, history_detail.html
│   │
│   ├── static/
│   │   ├── css/style.css       # all custom styling
│   │   └── js/                 # main.js, auth.js, dashboard.js, review.js, history.js, ...
│   │
│   ├── manage.py
│   └── requirements.txt
│
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md   ← you are here
```

---

## 4. How Authentication Works

1. User signs up (`POST /api/signup/`) or logs in (`POST /api/login/`).
2. The server returns two **JWT tokens**: a short-lived `access` token (60
   minutes) and a longer-lived `refresh` token (7 days).
3. The frontend stores both in `localStorage` (see `static/js/main.js`).
4. Every API call attaches `Authorization: Bearer <access_token>`.
5. If the access token expires, `main.js` automatically calls
   `/api/login/refresh/` to get a new one — the user never notices.
6. "Logging out" blacklists the refresh token server-side so it can't be
   reused, even if someone captured it.

Passwords are **never stored in plain text** — Django's `create_user()`
hashes them with PBKDF2 before saving.

---

## 5. How the AI Review Works

1. The user pastes code and picks a language on `/review/`.
2. `POST /api/review/` validates the input, then calls
   `review/services/ai_service.get_ai_review()`.
3. That function builds a strict prompt (see
   `review/prompts/code_review_prompt.py`) asking the AI to respond with
   **14 fixed Markdown headings**: Code Summary, Bugs, Logic Errors,
   Security Issues, Time/Space Complexity, Performance, Code Smells, Best
   Practices, Readability, PEP8 Violations, Refactored Code, Interview
   Feedback, and an Overall Rating (`RATING: X/10`).
4. It sends that prompt to **OpenAI** or **Gemini**, whichever is set in
   `AI_PROVIDER` in your `.env` file.
5. The raw Markdown response is parsed to pull out:
   - a numeric `score` (0–10) via regex on `RATING: X/10`
   - the refactored code block (for the "Compare Code" modal)
   - a rough `ai_confidence` percentage based on how complete the response is
6. Everything is saved as a `Review` row and returned to the frontend, which
   renders the Markdown with `marked.js` and syntax-highlights code blocks
   with `highlight.js`.

**Switching providers** is a one-line change in `.env`:
```
AI_PROVIDER=openai    # or "gemini"
```

---

## 6. REST API Reference

All endpoints are prefixed with `/api/`. Interactive docs live at
**`/api/docs/`** once the server is running.

| Method | Endpoint | Auth required | Description |
|--------|----------|:---:|-------------|
| POST | `/api/signup/` | ❌ | Create an account, returns JWT tokens |
| POST | `/api/login/` | ❌ | Log in, returns JWT tokens |
| POST | `/api/login/refresh/` | ❌ | Exchange a refresh token for a new access token |
| POST | `/api/logout/` | ✅ | Blacklist the refresh token |
| GET  | `/api/profile/` | ✅ | Get the logged-in user's profile |
| PUT  | `/api/profile/` | ✅ | Update bio, avatar, favorite language, dark mode |
| POST | `/api/review/` | ✅ | Submit code, get an AI review back |
| GET  | `/api/history/` | ✅ | Paginated/searchable/filterable list of past reviews |
| GET  | `/api/history/<id>/` | ✅ | Full details of one review |
| DELETE | `/api/history/<id>/` | ✅ | Delete a review |
| GET  | `/api/history/<id>/download/pdf/` | ✅ | Download a review as PDF |
| GET  | `/api/history/<id>/download/markdown/` | ✅ | Download a review as Markdown |
| GET  | `/api/dashboard/` | ✅ | Stats for the dashboard cards |

**Query params on `/api/history/`:** `?search=<text>&language=python&ordering=-score&page=2`

---

## 7. Local Setup (SQLite, no Docker)

```bash
# 1. Clone and enter the project
cd code-reviewer/backend

# 2. Create a virtual environment
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp ../.env.example .env
# Generate a unique Django key:
python -c "import secrets; print(secrets.token_urlsafe(64))"
# Put the generated value in SECRET_KEY in .env.
# Set DEBUG=True only for local development.
# Add your GEMINI_API_KEY or OPENAI_API_KEY.

# 5. Run migrations
python manage.py migrate

# 6. Create an admin user (optional, for /admin/)
python manage.py createsuperuser

# 7. Run the dev server
python manage.py runserver
```

Visit **http://127.0.0.1:8000/signup/** to create an account, then
**http://127.0.0.1:8000/review/** to submit your first code review.

---

## 8. Running Tests

```bash
cd backend
python manage.py test accounts review
```

AI API calls are **mocked** in tests (see `review/tests.py`) so the test
suite runs instantly and never spends real API credits.

---

## 9. Docker Deployment (PostgreSQL)

```bash
# From the project root (where docker-compose.yml lives)
cp .env.example .env
# edit .env: fill in SECRET_KEY, AI_PROVIDER, and your AI API key

docker compose up --build
```

This starts:
- a **PostgreSQL** container (`db`)
- the **Django app** container (`web`), served by Gunicorn on port 8000,
  with migrations run automatically on startup

Visit **http://localhost:8000/**.

To run one-off management commands inside the container:
```bash
docker compose exec web python manage.py createsuperuser
```

---

## 10. Manual Production Deployment (no Docker)

1. Set `DEBUG=False` and a strong `SECRET_KEY` in `.env`.
2. Set `USE_POSTGRES=True` and fill in your PostgreSQL credentials.
3. Set `ALLOWED_HOSTS` to your real domain.
4. Run `python manage.py collectstatic --noinput`.
5. Run `python manage.py migrate`.
6. Serve with Gunicorn behind Nginx:
   ```bash
   gunicorn backend_config.wsgi:application --bind 0.0.0.0:8000 --workers 3
   ```
7. Put Nginx (or a platform like Render/Railway/Heroku) in front for TLS.

---

## 11. Security Notes

- All secrets (API keys, `SECRET_KEY`, DB passwords) come from environment
  variables — nothing sensitive is hard-coded.
- Passwords are hashed with Django's PBKDF2 algorithm.
- JWT access tokens expire in 60 minutes; refresh tokens are blacklisted on
  logout.
- `ScopedRateThrottle` limits the `/api/review/` endpoint to 10 requests/min
  per user, and auth endpoints to 20/min, to protect your AI budget from abuse.
- All model input is validated through DRF serializers before touching the
  database.
- CORS is locked down to an explicit allow-list (`CORS_ALLOWED_ORIGINS`).
- Users can only ever view/delete/download **their own** reviews (enforced
  at the queryset level, not just the UI).
- In production (`DEBUG=False`), Django enables HSTS, secure cookies, and
  SSL redirects automatically.

---

## 12. Extending the Project

- **Add a new language**: add it to `LANGUAGE_CHOICES` in `review/models.py`
  and the `<select>` options in `review.html` / `history.html`.
- **Add a new AI provider**: add a `_call_yourprovider()` function in
  `review/services/ai_service.py` and route to it in `get_ai_review()`.
- **Add a new dashboard stat**: extend `DashboardStatsView` in
  `review/views.py` and `dashboard.js`.

---

## 13. License

This project is provided as an educational, production-style reference
implementation. Adapt it freely for your own portfolio or product.
