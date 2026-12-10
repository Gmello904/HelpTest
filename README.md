# Helpdesk

A helpdesk ticketing system with role-based access, SLA tracking, team routing and machine-learning ticket triage. Requesters log tickets, agents work them, and admins manage users, teams and the dashboard. A read-only public view lets visitors explore a demo without signing in.

Built in Python with Flask, SQLite and a single-page vanilla JavaScript front end. Set up for deployment on AWS Elastic Beanstalk or any WSGI host.

## Features

- **Three roles:** requester, agent and admin, enforced on every API route.
- **Ticket lifecycle:** open, in progress, resolved and closed, with comments, history and a recorded resolution.
- **Categories:** network, hardware, software, access, email and printer.
- **Teams:** agents are grouped into teams (for example Infrastructure and Application Support) and tickets can be assigned to a team and an agent.
- **SLA tracking:** each ticket records its first-response and resolution times, and the API reports its SLA status.
- **Dashboard:** totals by status, unassigned open tickets and other summary numbers for staff.
- **AI triage:** a scikit-learn model trained on labelled example tickets suggests a category and priority from the ticket text.
- **Read-only public view:** anonymous visitors can browse tickets and the dashboard. It never exposes requester names, emails, comments or history, and it can be switched off with `PUBLIC_VIEW=0`.
- **Seed script:** one command fills the database with realistic demo users, teams and tickets.

## Architecture

```mermaid
flowchart LR
    U["Requester, agent<br/>or admin"] -->|"login (JWT)"| F["index.html<br/>single-page app"]
    G["Visitor<br/>(no login)"] -->|"read-only"| F
    F -->|"signed API calls"| A["Flask app<br/>application.py"]
    F -->|"no token"| P["public routes<br/>/api/public"]
    A --> R["routes<br/>auth, users, teams,<br/>tickets, dashboard"]
    R --> DB[("SQLite<br/>users, teams, tickets")]
    P --> DB
    R --> AI["ai route<br/>scikit-learn triage"]
    ML["ml_data.py<br/>training examples"] --> AI
    R --> SLA["sla.py<br/>SLA status"]
    S["seed.py"] -->|"demo data"| DB
```

**Request flow:** the front end sends signed requests to the Flask API, where role checks decide what each person can do. Ticket data lives in SQLite. The AI route suggests a category and priority from the ticket text, and `sla.py` works out each ticket's SLA status. Visitors who are not signed in only reach the public routes, which return a trimmed, read-only view of the same data.

## Tech stack

| Area | Technology |
|------|------------|
| Language | Python 3 |
| Web framework | Flask |
| Authentication | JWT (PyJWT), passwords hashed with Werkzeug |
| Machine learning | scikit-learn |
| Storage | SQLite |
| Front end | Single-page vanilla JavaScript app (`app/static/index.html`) |
| Server | Gunicorn |
| Deployment | AWS Elastic Beanstalk (`application.py`) |

## Quick start

```bash
git clone https://github.com/Gmello904/HelpTest.git
cd HelpTest
python -m pip install -r requirements.txt
python seed.py            # creates demo users, teams and tickets
python application.py     # open http://localhost:5000
```

The seed script does nothing if the database already has users, so it is safe to run twice.

### Demo logins

These accounts exist only after you run `seed.py`. They are fictional and for local demonstration only. Never reuse the demo password for a real account.

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@helpdesk.local | Passw0rd! |
| Agent | thabo@helpdesk.local | Passw0rd! |
| Agent | lerato@helpdesk.local | Passw0rd! |
| Requester | naledi@helpdesk.local | Passw0rd! |

## Configuration

| Variable | Purpose | Default |
|----------|---------|---------|
| `PUBLIC_VIEW` | Turns the anonymous read-only view on or off (`0`, `false` or `no` disables it) | on |

## Public read-only view

The public endpoints live under `/api/public`:

- `GET /api/public/tickets` lists up to 100 tickets and accepts `status`, `priority` and `q` (text search) filters.
- `GET /api/public/tickets/<id>` returns one ticket.
- `GET /api/public/dashboard` returns the same summary numbers staff see.

Public tickets include the title, description, status, priority, category, assignee, team, resolution and SLA information. Because titles and descriptions are visible, only run the public view on demo or fictional data. For a real deployment set `PUBLIC_VIEW=0`.

## Security

- Every non-public route requires a signed token, and tokens expire after 8 hours.
- Role checks decide who can see and change what (admin, agent or requester).
- Passwords are stored as salted hashes, never in plain text.
- Database queries use parameter placeholders, so user input is not concatenated into SQL.
- The public view hides requester details, comments and history, and can be disabled completely.
- Secrets and local data (`.env`, `*.db`) are excluded by `.gitignore`. Never commit a real `.env`.

## Deploy

**AWS Elastic Beanstalk:** the platform looks for a WSGI callable named `application` in `application.py`, which this project provides. Zip the project and deploy it to a Python environment.

**Any server:**

```bash
gunicorn application:application
```

SQLite keeps its data in a local file, so use a persistent volume if the host can restart the container.

## Project structure

```
application.py     WSGI entry point (Elastic Beanstalk and Gunicorn)
seed.py            demo users, teams and tickets
requirements.txt   dependencies
app/
  __init__.py      app factory and configuration
  routes/          auth_routes, users, teams, tickets, dashboard, public, ai
  static/          single-page front end (index.html)
  ml_data.py       labelled examples used to train the triage model
  sla.py           SLA calculations
  constants.py     statuses and priorities
  util.py          shared helpers and error handling
```

## Limitations

- SQLite suits a single server. Running several instances would need a shared database such as PostgreSQL.
- The triage model learns from a small set of example tickets, so its suggestions are hints for an agent to confirm, not final decisions.
- Built as a portfolio-scale system, not a replacement for a full service-management product.
