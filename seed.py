"""Fill the database with demo data:  python seed.py

Demo logins (password for all: Passw0rd!):
  admin@helpdesk.local   (admin)
  thabo@helpdesk.local   (agent)
  lerato@helpdesk.local  (agent)
  naledi@helpdesk.local  (requester)
"""
import random
from datetime import timedelta

from werkzeug.security import generate_password_hash

from app import create_app, db
from app.ml_data import TRAINING
from app.util import ts, utcnow

PASSWORD = "Passw0rd!"
RESOLUTIONS = {
    "network": "Restarted the switch and renewed the DHCP lease; connection restored.",
    "hardware": "Replaced the faulty part and tested on the bench before returning it.",
    "software": "Reinstalled the application and applied the latest patch.",
    "access": "Reset the account, forced a password change at next login.",
    "email": "Rebuilt the mail profile and cleared the mailbox cache.",
    "printer": "Cleared the print queue and reinstalled the printer driver.",
}


def seed():
    app = create_app()
    with app.app_context():
        if db.query("SELECT 1 FROM users LIMIT 1", one=True):
            print("Database already has data - skipping seed.")
            return
        rnd = random.Random(42)
        now = utcnow()
        pw = generate_password_hash(PASSWORD)

        people = [
            ("Admin User", "admin@helpdesk.local", "admin"),
            ("Thabo Mokoena", "thabo@helpdesk.local", "agent"),
            ("Lerato Dlamini", "lerato@helpdesk.local", "agent"),
            ("Naledi Sithole", "naledi@helpdesk.local", "requester"),
            ("Pieter van Wyk", "pieter@helpdesk.local", "requester"),
            ("Ayesha Khan", "ayesha@helpdesk.local", "requester"),
        ]
        ids = {}
        for name, email, role in people:
            ids[email] = db.execute(
                "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
                (name, email, pw, role, ts(now - timedelta(days=30))),
            )
        staff = [ids["thabo@helpdesk.local"], ids["lerato@helpdesk.local"]]
        requesters = [ids[e] for e in ("naledi@helpdesk.local", "pieter@helpdesk.local", "ayesha@helpdesk.local")]

        t_infra = db.execute("INSERT INTO teams (name, description) VALUES ('Infrastructure', 'Network, servers, hardware')")
        t_apps = db.execute("INSERT INTO teams (name, description) VALUES ('Application Support', 'Software, access, email')")
        for team, uid in ((t_infra, staff[0]), (t_apps, staff[1]), (t_apps, ids["admin@helpdesk.local"])):
            db.execute("INSERT INTO team_members (team_id, user_id) VALUES (?, ?)", (team, uid))

        for i, (text, category, priority) in enumerate(TRAINING * 1):
            created = now - timedelta(hours=rnd.randint(2, 24 * 20))
            status = rnd.choices(["open", "in_progress", "resolved", "closed"], weights=[3, 3, 3, 2])[0]
            assignee = None if status == "open" and rnd.random() < 0.6 else rnd.choice(staff)
            first = resolved = resolution = None
            if status != "open":
                first = min(created + timedelta(minutes=rnd.randint(10, 600)), now)
            if status in ("resolved", "closed"):
                resolved = min(first + timedelta(hours=rnd.randint(1, 40)), now)
                resolution = RESOLUTIONS[category]
            team = t_infra if category in ("network", "hardware", "printer") else t_apps
            db.execute(
                "INSERT INTO tickets (title, description, status, priority, category, requester_id, assignee_id, "
                "team_id, resolution, created_at, updated_at, first_response_at, resolved_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (text, f"{text}. Reported by the user; please investigate.", status, priority, category,
                 rnd.choice(requesters), assignee, team, resolution, ts(created),
                 ts(resolved or first or created), ts(first) if first else None, ts(resolved) if resolved else None),
            )
        print(f"Seeded {len(people)} users, 2 teams, {len(TRAINING)} tickets. Password for all users: {PASSWORD}")


if __name__ == "__main__":
    seed()