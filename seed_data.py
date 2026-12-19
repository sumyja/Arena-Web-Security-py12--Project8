from datetime import date

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from workshops.models import Registration, Workshop


DEMO_WORKSHOPS = [
    {
        "code": "PY101",
        "title": "Python Programming Fundamentals",
        "description": (
            "Hands-on introduction to Python syntax, control flow, functions, file handling, "
            "and writing clean command-line scripts."
        ),
        "duration": "4 weeks",
        "venue": "Room 302, Tech Hub",
        "scheduled_date": date(2026, 2, 10),
        "registration_open": True,
    },
    {
        "code": "WEB105",
        "title": "Modern HTML & CSS Layout Lab",
        "description": (
            "Practical workshop covering semantic markup, Flexbox, CSS Grid, and responsive "
            "page structure without heavy frameworks."
        ),
        "duration": "12 hours",
        "venue": "Online",
        "scheduled_date": date(2026, 2, 14),
        "registration_open": True,
    },
    {
        "code": "PY201",
        "title": "Web Automation with Python",
        "description": (
            "Build resilient HTTP clients, parse HTML documents, validate structured records, "
            "and export clean CSV and JSON reports using Python."
        ),
        "duration": "3 weeks",
        "venue": "Online",
        "scheduled_date": date(2026, 2, 20),
        "registration_open": True,
    },
    {
        "code": "SQL110",
        "title": "Relational Databases and SQLite",
        "description": (
            "Design normalized database schemas, enforce foreign-key integrity, write aggregate "
            "queries, and optimize common lookups."
        ),
        "duration": "2 weeks",
        "venue": "Lab B, Innovation Center",
        "scheduled_date": date(2026, 2, 26),
        "registration_open": True,
    },
    {
        "code": "PY301",
        "title": "Building Web Apps with Python and Django",
        "description": (
            "Full walkthrough of Django models, ModelForms, class-free function views, templates, "
            "admin customization, and automated testing."
        ),
        "duration": "5 weeks",
        "venue": "Room 204, Tech Hub",
        "scheduled_date": date(2026, 3, 5),
        "registration_open": True,
    },
    {
        "code": "CLOUD201",
        "title": "Cloud Deployment and Linux Basics",
        "description": (
            "Deploy web services on Linux instances, configure environment variables, manage "
            "process supervision, and inspect server logs."
        ),
        "duration": "16 hours",
        "venue": "Online",
        "scheduled_date": date(2026, 3, 12),
        "registration_open": False,
    },
    {
        "code": "PY401",
        "title": "Applied Data Analysis in Python",
        "description": (
            "Clean tabular datasets, summarize trends, catch malformed records, and produce "
            "reproducible analytical scripts with Python."
        ),
        "duration": "4 weeks",
        "venue": "Room 108, Science Annex",
        "scheduled_date": date(2026, 3, 19),
        "registration_open": True,
    },
    {
        "code": "GIT102",
        "title": "Git Collaboration Workflows",
        "description": (
            "Master branching, pull requests, resolving merge conflicts, and maintaining clean "
            "commit histories across team repositories."
        ),
        "duration": "8 hours",
        "venue": "Online",
        "scheduled_date": date(2026, 3, 25),
        "registration_open": True,
    },
]

DEMO_REGISTRATIONS = [
    {
        "workshop_code": "PY101",
        "full_name": "Nadia Rahman",
        "email": "nadia.rahman@example.com",
        "phone": "+880 1711-234501",
        "message": "Looking forward to practicing Python fundamentals.",
        "status": Registration.Status.CONFIRMED,
    },
    {
        "workshop_code": "PY301",
        "full_name": "Tariq Mahmud",
        "email": "tariq.mahmud@example.com",
        "phone": "+880 1812-345602",
        "message": "Interested in learning Django forms and ORM.",
        "status": Registration.Status.PENDING,
    },
    {
        "workshop_code": "CLOUD201",
        "full_name": "Samira Chowdhury",
        "email": "samira.c@example.com",
        "phone": "+880 1913-456703",
        "message": "Applied before registration closed.",
        "status": Registration.Status.CANCELLED,
    },
    {
        "workshop_code": "WEB105",
        "full_name": "Farhan Ahmed",
        "email": "farhan.ahmed@example.com",
        "phone": "+880 1614-567804",
        "message": "",
        "status": Registration.Status.CONFIRMED,
    },
]


class Command(BaseCommand):
    help = "Populate demonstration workshops, registrations, and optional staff admin account."

    def add_arguments(self, parser):
        parser.add_argument(
            "--with-admin",
            action="store_true",
            help="Create a local demo staff superuser (admin / admin123) if not present.",
        )

    def handle(self, *args, **options):
        created_ws = 0
        workshops_by_code = {}
        for item in DEMO_WORKSHOPS:
            ws, created = Workshop.objects.update_or_create(
                code=item["code"],
                defaults=item,
            )
            workshops_by_code[ws.code] = ws
            if created:
                created_ws += 1

        created_regs = 0
        for reg_data in DEMO_REGISTRATIONS:
            ws = workshops_by_code[reg_data["workshop_code"]]
            exists = Registration.objects.filter(
                workshop=ws,
                email=reg_data["email"],
            ).exists()
            if not exists:
                Registration.objects.create(
                    workshop=ws,
                    full_name=reg_data["full_name"],
                    email=reg_data["email"],
                    phone=reg_data["phone"],
                    message=reg_data["message"],
                    status=reg_data["status"],
                )
                created_regs += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: {created_ws} workshop(s) created ({Workshop.objects.count()} total), "
                f"{created_regs} registration(s) created ({Registration.objects.count()} total)."
            )
        )

        if options["with_admin"]:
            User = get_user_model()
            if not User.objects.filter(username="admin").exists():
                User.objects.create_superuser("admin", "admin@example.com", "admin123")
                self.stdout.write(
                    self.style.SUCCESS("Created demo superuser: username='admin', password='admin123'")
                )
            else:
                self.stdout.write("Superuser 'admin' already exists.")
