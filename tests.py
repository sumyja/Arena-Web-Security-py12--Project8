from datetime import date, timedelta
import re

from django.contrib import admin
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from .admin import RegistrationAdmin, RegistrationInline, WorkshopAdmin
from .models import Registration, Workshop


class WorkshopPortalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        base_date = date(2026, 4, 1)
        cls.workshops = []
        specs = [
            ("PY101", "Python Basics", True),
            ("WEB101", "HTML & CSS", True),
            ("PY201", "Python Automation", True),
            ("SQL101", "SQLite Foundations", True),
            ("PY301", "Django with Python", True),
            ("CLOUD101", "Cloud Fundamentals", False),
            ("PY401", "Data Analysis in Python", True),
        ]
        for idx, (code, title, is_open) in enumerate(specs):
            cls.workshops.append(
                Workshop.objects.create(
                    code=code,
                    title=title,
                    description=f"Detailed syllabus for {title}.",
                    duration="3 weeks",
                    venue="Online" if idx % 2 else "Room 101",
                    scheduled_date=base_date + timedelta(days=idx),
                    registration_open=is_open,
                )
            )
        cls.open_ws = cls.workshops[0]
        cls.closed_ws = cls.workshops[5]

        cls.closed_reg = Registration.objects.create(
            workshop=cls.closed_ws,
            full_name="Archived Applicant",
            email="archived@example.com",
            phone="555-0100",
            status=Registration.Status.CONFIRMED,
        )

    def test_model_id_format_default_status_and_protect_deletion(self):
        reg = Registration.objects.create(
            workshop=self.open_ws,
            full_name="Rafi Hasan",
            email="rafi@example.com",
            phone="555-0199",
        )
        self.assertEqual(reg.status, Registration.Status.PENDING)
        self.assertRegex(reg.registration_id, r"^REG-[0-9A-F]{8}$")
        self.assertEqual(len(reg.registration_id), 12)
        self.assertIsNotNone(reg.submitted_at)

        with self.assertRaises(ProtectedError):
            self.open_ws.delete()

    def test_admin_configuration(self):
        ws_admin = admin.site._registry[Workshop]
        reg_admin = admin.site._registry[Registration]
        self.assertIsInstance(ws_admin, WorkshopAdmin)
        self.assertIsInstance(reg_admin, RegistrationAdmin)
        self.assertEqual(ws_admin.list_display, ("code", "title", "scheduled_date", "registration_open"))
        self.assertEqual(ws_admin.search_fields, ("code", "title"))
        self.assertIn(RegistrationInline, ws_admin.inlines)
        self.assertEqual(
            reg_admin.list_display,
            ("registration_id", "full_name", "workshop", "status", "submitted_at"),
        )
        self.assertEqual(reg_admin.readonly_fields, ("registration_id", "submitted_at"))
        self.assertEqual(reg_admin.list_filter, ("workshop", "status"))

    def test_catalog_pagination_and_case_insensitive_search(self):
        resp = self.client.get(reverse("workshops:catalog"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.context["page_obj"].object_list), 3)
        self.assertContains(resp, "Page 1 of 3")
        self.assertContains(resp, "Next")

        # Search 'python' spans 2 pages (4 matching workshops, 3 per page)
        resp_p1 = self.client.get(reverse("workshops:catalog"), {"q": "python"})
        self.assertEqual(len(resp_p1.context["page_obj"].object_list), 3)
        self.assertContains(resp_p1, 'value="python"')
        self.assertContains(resp_p1, "Page 1 of 2")
        self.assertContains(resp_p1, "?q=python&amp;page=2")

        resp_p2 = self.client.get(reverse("workshops:catalog"), {"q": "python", "page": 2})
        self.assertEqual(len(resp_p2.context["page_obj"].object_list), 1)
        self.assertContains(resp_p2, 'value="python"')
        self.assertContains(resp_p2, "Page 2 of 2")
        self.assertContains(resp_p2, "All workshops")

        # Search by workshop code case-insensitively
        resp_code = self.client.get(reverse("workshops:catalog"), {"q": "sql101"})
        self.assertEqual(len(resp_code.context["page_obj"].object_list), 1)
        self.assertContains(resp_code, "SQLite Foundations")

        # Empty search results
        resp_empty = self.client.get(reverse("workshops:catalog"), {"q": "nonexistent999"})
        self.assertEqual(len(resp_empty.context["page_obj"].object_list), 0)
        self.assertContains(resp_empty, "No workshops found")

    def test_workshop_detail_open_closed_and_404(self):
        open_resp = self.client.get(reverse("workshops:detail", args=[self.open_ws.pk]))
        self.assertEqual(open_resp.status_code, 200)
        self.assertContains(open_resp, self.open_ws.title)
        self.assertContains(open_resp, f"{reverse('workshops:register')}?workshop={self.open_ws.pk}")

        closed_resp = self.client.get(reverse("workshops:detail", args=[self.closed_ws.pk]))
        self.assertEqual(closed_resp.status_code, 200)
        self.assertContains(closed_resp, "closed")
        self.assertNotContains(closed_resp, "Apply for this workshop")

        missing_resp = self.client.get(reverse("workshops:detail", args=[99999]))
        self.assertEqual(missing_resp.status_code, 404)

    def test_registration_form_preselect_validation_and_refresh_safety(self):
        pre_resp = self.client.get(reverse("workshops:register"), {"workshop": self.open_ws.pk})
        self.assertEqual(pre_resp.status_code, 200)
        self.assertEqual(pre_resp.context["form"].initial["workshop"].pk, self.open_ws.pk)
        # Closed workshop must not appear in open dropdown choices
        choice_ids = [ws.pk for ws in pre_resp.context["form"].fields["workshop"].queryset]
        self.assertNotIn(self.closed_ws.pk, choice_ids)

        # Invalid email retains entered fields and selected workshop
        bad_resp = self.client.post(
            reverse("workshops:register"),
            {
                "full_name": "Lina Karim",
                "email": "not-an-email",
                "phone": "555-0123",
                "workshop": self.open_ws.pk,
                "message": "Keep my text",
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, "Enter a valid email address.")
        self.assertContains(bad_resp, 'value="Lina Karim"')
        self.assertContains(bad_resp, "Keep my text")
        self.assertContains(bad_resp, f'<option value="{self.open_ws.pk}" selected>')

        # Attempt to register for a closed workshop is rejected
        closed_post = self.client.post(
            reverse("workshops:register"),
            {
                "full_name": "Lina Karim",
                "email": "lina@example.com",
                "phone": "555-0123",
                "workshop": self.closed_ws.pk,
                "message": "",
            },
        )
        self.assertEqual(closed_post.status_code, 200)
        self.assertContains(closed_post, "closed")

        # Valid registration redirects to confirmation page and refresh does not duplicate
        count_before = Registration.objects.count()
        ok_resp = self.client.post(
            reverse("workshops:register"),
            {
                "full_name": "Lina Karim",
                "email": "lina@example.com",
                "phone": "555-0123",
                "workshop": self.open_ws.pk,
                "message": "Excited to join",
            },
        )
        self.assertEqual(Registration.objects.count(), count_before + 1)
        created = Registration.objects.get(email="lina@example.com")
        expected_url = reverse("workshops:register_success", args=[created.registration_id])
        self.assertRedirects(ok_resp, expected_url)

        # Refreshing confirmation page keeps total registration count unchanged
        refresh_resp = self.client.get(expected_url)
        self.assertEqual(refresh_resp.status_code, 200)
        self.assertContains(refresh_resp, created.registration_id)
        self.assertContains(refresh_resp, self.open_ws.title)
        self.assertContains(refresh_resp, "Pending")
        self.assertEqual(Registration.objects.count(), count_before + 1)

    def test_status_lookup_validation_case_insensitivity_and_updates(self):
        url = reverse("workshops:registration_status")

        empty_resp = self.client.post(url, {"registration_id": "   "})
        self.assertContains(empty_resp, "Please enter your registration ID.")

        bad_fmt = self.client.post(url, {"registration_id": "BAD-123"})
        self.assertContains(bad_fmt, "Invalid reference format")

        unknown = self.client.post(url, {"registration_id": "REG-00000000"})
        self.assertContains(unknown, "No registration found")

        # Lowercase lookup works, including for closed workshop registration
        lower_ref = self.closed_reg.registration_id.lower()
        ok = self.client.post(url, {"registration_id": lower_ref})
        self.assertContains(ok, self.closed_reg.registration_id)
        self.assertContains(ok, self.closed_ws.title)
        self.assertContains(ok, "Confirmed")

        # Admin changes status -> subsequent lookup shows updated status
        self.closed_reg.status = Registration.Status.CANCELLED
        self.closed_reg.save()
        updated = self.client.post(url, {"registration_id": lower_ref})
        self.assertContains(updated, "Cancelled")
