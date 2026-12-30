"""Seed demo data for ResolveHub.

Creates one demo admin, two demo agents, two demo employees and sample
tickets/comments so the app can be explored immediately.

DEMO ONLY: these credentials are for local/demo use and are documented in the
README. Never use them in a real production deployment.

Run from the backend folder:  python seed.py
Safe to re-run: existing demo users/tickets are skipped.
"""

from datetime import timedelta

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import Activity, Comment, Role, Ticket, User, utcnow
from app.security import hash_password

DEMO_PASSWORD = "demo1234"

DEMO_USERS = [
    {"name": "Demo Admin", "email": "admin@resolvehub.demo", "role": Role.ADMIN.value},
    {"name": "Priya Agent", "email": "agent@resolvehub.demo", "role": Role.AGENT.value},
    {"name": "Rahul Support", "email": "rahul@resolvehub.demo", "role": Role.AGENT.value},
    {"name": "Demo Employee", "email": "employee@resolvehub.demo", "role": Role.EMPLOYEE.value},
    {"name": "Sneha Employee", "email": "sneha@resolvehub.demo", "role": Role.EMPLOYEE.value},
]

# (title, description, category, priority, status, requester_email,
#  assignee_email or None, due_in_hours)
DEMO_TICKETS = [
    (
        "Laptop not booting after Windows update",
        "My laptop shows a blue screen after yesterday's Windows update and "
        "restarts in a loop. I have a client call this afternoon, please help urgently.",
        "hardware", "critical", "in_progress",
        "employee@resolvehub.demo", "agent@resolvehub.demo", 3,
    ),
    (
        "VPN disconnects every 10 minutes",
        "While working from home, the company VPN drops every 10 minutes and "
        "I have to reconnect manually. Started after the network change last week.",
        "network", "high", "open",
        "sneha@resolvehub.demo", None, 20,
    ),
    (
        "Need access to the finance shared drive",
        "I have moved to the finance team and need read/write access to the "
        "shared drive. My manager has approved this request over email.",
        "access", "medium", "open",
        "employee@resolvehub.demo", None, 48,
    ),
    (
        "Outlook not syncing new emails",
        "Outlook desktop app stopped syncing new emails since morning. "
        "Webmail works fine. I already tried restarting the application.",
        "email", "medium", "in_progress",
        "sneha@resolvehub.demo", "rahul@resolvehub.demo", 30,
    ),
    (
        "Request for a second monitor",
        "Requesting a second monitor for my workstation to review code and "
        "documentation side by side.",
        "hardware", "low", "open",
        "employee@resolvehub.demo", None, 24 * 6,
    ),
    (
        "Software installation: VS Code extensions",
        "Please approve installation of the Python and Docker extensions in "
        "VS Code on my office laptop.",
        "software", "low", "resolved",
        "sneha@resolvehub.demo", "agent@resolvehub.demo", -24,
    ),
    (
        "Password reset for internal HR portal",
        "I am locked out of the HR portal after three failed attempts. "
        "Please reset my password.",
        "access", "high", "closed",
        "employee@resolvehub.demo", "rahul@resolvehub.demo", -48,
    ),
    (
        "Wi-Fi slow on the 3rd floor",
        "The office Wi-Fi on the 3rd floor is very slow during stand-up "
        "hours and video calls keep freezing for the whole team.",
        "network", "high", "open",
        "sneha@resolvehub.demo", None, -5,  # overdue, to demo SLA highlighting
    ),
]


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        users: dict[str, User] = {}
        for data in DEMO_USERS:
            user = db.scalar(select(User).where(User.email == data["email"]))
            if user is None:
                user = User(
                    name=data["name"],
                    email=data["email"],
                    role=data["role"],
                    hashed_password=hash_password(DEMO_PASSWORD),
                )
                db.add(user)
                db.flush()
                print(f"Created demo user: {data['email']} ({data['role']})")
            users[data["email"]] = user
        db.commit()

        existing_titles = set(db.scalars(select(Ticket.title)).all())
        created = 0
        for title, desc, category, priority, status, req, assignee, due_hours in DEMO_TICKETS:
            if title in existing_titles:
                continue
            requester = users[req]
            ticket = Ticket(
                title=title,
                description=desc,
                category=category,
                priority=priority,
                status=status,
                requester_id=requester.id,
                assignee_id=users[assignee].id if assignee else None,
                due_date=utcnow() + timedelta(hours=due_hours),
                resolved_at=utcnow() if status in ("resolved", "closed") else None,
            )
            db.add(ticket)
            db.flush()
            db.add(Activity(
                ticket_id=ticket.id, actor_id=requester.id,
                action=f"Ticket created by {requester.name}",
            ))
            if assignee:
                db.add(Activity(
                    ticket_id=ticket.id, actor_id=users["admin@resolvehub.demo"].id,
                    action=f"Assigned to {users[assignee].name} by Demo Admin",
                ))
                db.add(Comment(
                    ticket_id=ticket.id, author_id=users[assignee].id,
                    body="Thanks for reporting this. I am looking into it and "
                         "will update you here shortly.",
                ))
            created += 1
        db.commit()
        print(f"Seed complete. {created} demo ticket(s) created.")
        print(f"Demo password for all demo users: {DEMO_PASSWORD}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
