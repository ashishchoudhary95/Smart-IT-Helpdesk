# Smart IT Helpdesk & Support Ticket Management System

A realistic, production-flavoured web application built with **Python, Flask, SQLite, HTML, CSS, Bootstrap 5 and vanilla JavaScript**. It lets **employees** raise IT support tickets and lets **support engineers** triage, assign, troubleshoot, resolve and close them — with a full audit trail, response/resolution-time tracking and a role-aware dashboard.

Built as a portfolio project for an **entry-level IT Support Engineer** role: it demonstrates practical helpdesk workflows, relational database design, web development and methodical problem solving — no AI gimmicks, just real IT support logic.

---

## Table of contents

1. [Features](#features)
2. [Tech stack](#tech-stack)
3. [Project architecture](#project-architecture)
4. [Folder structure](#folder-structure)
5. [Database schema](#database-schema)
6. [Ticket lifecycle](#ticket-lifecycle)
7. [Setup on Windows (VS Code)](#setup-on-windows-vs-code)
8. [Running the application](#running-the-application)
9. [Demo accounts](#demo-accounts)
10. [Running the tests](#running-the-tests)
11. [Security measures](#security-measures)
12. [Screenshots / demo checklist](#screenshots--demo-checklist)
13. [License](#license)

---

## Features

**Authentication & users**
- Login / logout with role-based sessions (Employee vs. Support Engineer).
- Self-service employee registration with password hashing.
- Passwords never stored in plain text (PBKDF2 via Werkzeug).

**Ticket management**
- Create support tickets with auto-generated IDs (`TKT-2026-0013`).
- 7 categories: Hardware, Software, Network, Printer, Account/Login, Security, Other.
- 4 priorities: Low, Medium, High, Critical.
- 5 lifecycle states: Open, Assigned, In Progress, Resolved, Closed.
- Engineer actions: assign/transfer, change status, add troubleshooting notes,
  add resolution details, close, re-open.
- Full **activity log** on every ticket (audit trail / timeline).
- Comments so employees and engineers can collaborate on the ticket.

**Dashboard**
- **Engineer command center**: unassigned triage queue, my active tickets,
  active tickets by priority (bar chart), critical-ticket count, latest tickets.
- **Employee home**: personal ticket statistics and recent tickets.

**Productivity**
- Search (ticket number, subject, description), filter (category, priority,
  status), sort (date, priority, subject, status) — engineers also filter by
  scope: all / assigned to me / unassigned.
- **Response-time and resolution-time tracking** per ticket.
- SLA indicator (hours allowed per priority).

**Quality**
- Server-side validation on every form + client-side validation (JS).
- CSRF protection on all POST requests.
- Friendly flash messages and custom 400/403/404/500 error pages.

---

## Tech stack

| Layer      | Technology                                   |
|------------|----------------------------------------------|
| Backend    | Python 3 + Flask 3                            |
| ORM / DB   | Flask-SQLAlchemy + SQLite                     |
| Frontend   | HTML + CSS + JavaScript                       |
| UI library | Bootstrap 5 (CDN) with custom CSS skin        |
| Testing    | Pytest (26 tests)                             |

---

## Project architecture

A classic 3-tier web application in the standard Flask MVC style:

```
Browser (Employee / Engineer)
      │  HTTP GET/POST  (forms, query strings)
      ▼
┌───────────────────────────────────────────────┐
│  PRESENTATION LAYER                           │
│  templates/*.html (Jinja2) + static/ (CSS/JS) │
│  Bootstrap 5 + custom styling + validation    │
└───────────────────┬───────────────────────────┘
                    │  route handlers
                    ▼
┌───────────────────────────────────────────────┐
│  APPLICATION LAYER   app.py                    │
│  • session auth + role decorators             │
│  • ticket lifecycle / business rules          │
│  • search, filter, sort, SLA calculation      │
│  • CSRF + input validation                    │
└───────────────────┬───────────────────────────┘
                    │  SQLAlchemy ORM
                    ▼
┌───────────────────────────────────────────────┐
│  DATA LAYER   models.py → instance/helpdesk.db│
│  ticket_user / ticket / activity_log          │
└───────────────────────────────────────────────┘
```

Design decisions worth explaining in an interview:

- **Session-based auth** instead of Flask-Login: fewer dependencies, easy to
  explain, and custom `@login_required` / `@engineer_required` decorators make
  the permission model visible.
- **Activity log as a separate table**: every state change is an auditable row,
  which is exactly how enterprise helpdesk tools (ServiceNow, Zendesk) model history.
- **Response time = first assignment/time-to-triage; resolution time = resolve**
  — computed from stored `assigned_at` / `resolved_at` timestamps, no background jobs.
- **`priority_rank` hybrid property**: lets SQLite sort tickets by importance
  directly in the query (`CASE` expression), not in Python.

---

## Folder structure

```
smart-it-helpdesk/
├── app.py                 # Flask application: routes, auth, business logic
├── models.py              # SQLAlchemy models + shared constants
├── config.py              # Configuration (secret key, DB path, SLA rules)
├── init_db.py             # Create schema + seed realistic sample data
├── requirements.txt
├── .gitignore
├── README.md
├── docs/
│   ├── DEMO_CHECKLIST.md      # Guided walkthrough for screenshots/demo
│   ├── INTERVIEW_QA.md        # Likely interview questions + answers
│   └── RESUME_DESCRIPTION.md  # Resume-ready project bullets
├── tests/
│   ├── conftest.py            # Fixtures (in-memory DB, auth helpers)
│   └── test_app.py            # 26 automated tests
├── instance/
│   └── helpdesk.db            # SQLite DB (auto-generated, git-ignored)
├── static/
│   ├── css/style.css
│   └── js/main.js
└── templates/
    ├── base.html              # Layout, navbar, flash messages
    ├── login.html
    ├── register.html
    ├── dashboard.html         # Role-aware views
    ├── tickets.html           # List + search/filter/sort
    ├── ticket_detail.html     # Timeline + engineer actions
    ├── ticket_form.html       # Create ticket
    ├── users.html             # Employee directory (engineers only)
    ├── error.html
    └── macros.html            # Reusable badge/SLA snippets
```

---

## Database schema

Normalized relational design with three tables.

### `ticket_user`
| Column          | Type      | Notes                              |
|-----------------|-----------|------------------------------------|
| id              | INTEGER   | Primary key                        |
| name            | TEXT      | Full name                          |
| email           | TEXT      | Unique, indexed                    |
| password_hash   | TEXT      | PBKDF2 hash (never plaintext)      |
| role            | TEXT      | `employee` \| `engineer`           |
| department      | TEXT      | IT / HR / Finance / ...            |
| employee_code   | TEXT      | Optional, unique                   |
| created_at      | DATETIME  | Registration timestamp             |

### `ticket`
| Column            | Type      | Notes                                         |
|-------------------|-----------|-----------------------------------------------|
| id                | INTEGER   | Primary key                                   |
| ticket_number     | TEXT      | Unique, e.g. `TKT-2026-0013`                  |
| title             | TEXT      | Subject line (max 150)                        |
| description       | TEXT      | Full problem description                      |
| category          | TEXT      | Hardware/Software/Network/Printer/Account-Login/Security/Other |
| priority          | TEXT      | Low/Medium/High/Critical                      |
| status            | TEXT      | Open/Assigned/In Progress/Resolved/Closed     |
| reported_by_id    | FK        | → ticket_user.id                              |
| assigned_to_id    | FK        | → ticket_user.id (nullable)                   |
| created_at        | DATETIME  | Default utcnow                                |
| updated_at        | DATETIME  | Auto-updated on every change                  |
| assigned_at       | DATETIME  | For response-time calculation                 |
| resolved_at       | DATETIME  | For resolution-time calculation               |
| closed_at         | DATETIME  | Archival timestamp                            |
| troubleshooting   | TEXT      | Engineer's root-cause notes (nullable)        |
| resolution_notes  | TEXT      | Final fix description (nullable)              |

### `activity_log`
| Column    | Type      | Notes                              |
|-----------|-----------|------------------------------------|
| id        | INTEGER   | Primary key                        |
| ticket_id | FK        | → ticket.id                        |
| user_id   | FK        | → ticket_user.id (who acted)       |
| action    | TEXT      | e.g. `Assigned to Anita Rao`       |
| details   | TEXT      | Optional free-text note            |
| timestamp | DATETIME  | Exact time of the action           |

**Derived metrics** (`response_time`, `resolution_time`, `priority_rank`) are
computed, not stored, using timestamps and a `CASE` expression — keeping data
consistent and schema simple.

---

## Ticket lifecycle

```
            (employee)                    (engineer)                         (engineer)
  Open ───────────────► Assigned ─────────────────► In Progress ──► Resolved ──► Closed
   ▲                         │                          ▲               │            │
   │                         │                          │               │            │
   └────────────── Re-open ◄────────────────────────────┴───────────────┴────────────┘
                (owner or engineer can re-open resolved/closed tickets)
```

- **Open** – ticket submitted, awaiting triage.
- **Assigned** – an engineer takes ownership (first assignment also records `assigned_at`).
- **In Progress** – engineer actively working (notes/troubleshooting expected).
- **Resolved** – fix applied, `resolution_notes` + `resolved_at` recorded.
- **Closed** – archived after confirmation. Can be re-opened if the issue persists.

---

## Setup on Windows (VS Code)

### Prerequisites
- Python 3.10+ ([python.org](https://www.python.org/downloads/)) — tick **"Add Python to PATH"** during install.
- Git (optional, for GitHub).

### Steps

```bash
# 1) Clone or copy the project
git clone https://github.com/<your-username>/smart-it-helpdesk.git
cd smart-it-helpdesk

# 2) (Recommended) create and activate a virtual environment
python -m venv venv
venv\Scripts\activate

# 3) Install dependencies
pip install -r requirements.txt

# 4) Create the database and load realistic sample data
python init_db.py

# 5) Run the development server
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

> To start with an empty database instead of sample data:
> `python init_db.py --no-seed`

### VS Code tip
Open the folder, press `F5` (Python: Flask debugger) or just run the command
below in the integrated terminal. VS Code may prompt you to install the
**Python** extension — accept it.

---

## Demo accounts

| Role         | Email               | Password      |
|--------------|---------------------|---------------|
| Engineer     | anita@techcorp.com  | `Engineer@123` |
| Engineer     | vikram@techcorp.com | `Engineer@123` |
| Employee     | rahul@techcorp.com  | `Employee@123` |
| Employee     | priya@techcorp.com  | `Employee@123` |

New employees can also register themselves from the login page.

---

## Running the tests

```bash
# from the project root, with the venv active
python -m pytest tests -v
```

The suite (26 tests) covers authentication, CSRF, validation, employee and
engineer workflows, permissions, search/filter and the ticket lifecycle. It
runs against an **in-memory SQLite database**, so your sample data is untouched.

---

## Security measures

- Passwords hashed with **PBKDF2-SHA256** (`werkzeug.security`).
- **CSRF tokens** validated on every POST via `before_request`.
- Role-based access with `@engineer_required` / `@login_required` decorators.
- Employees can only view/manage **their own** tickets (403 otherwise).
- `next` redirects restricted to local paths (no open-redirect).
- Input validated server side and client side; unknown resources return 404.
- Development secret key is easily replaceable via the `SECRET_KEY` env var.

---

## Screenshots / demo checklist

See **[docs/DEMO_CHECKLIST.md](docs/DEMO_CHECKLIST.md)** for a guided,
step-by-step walkthrough you can follow to capture screenshots or present a
live demo (login → dashboard → create → assign → troubleshoot → resolve → close).

---

## License

Educational project for portfolio use. Free to use, modify and extend.