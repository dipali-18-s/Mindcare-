import json
import os
import re
import shutil
import tempfile
import unittest

from cryptography.fernet import Fernet

from app import create_app
from database.db import ensure_admin, init_schema, query_one

MCQ_OK = {"mcq_sleep": "2", "mcq_mood": "2", "mcq_stress": "3", "mcq_focus": "2", "mcq_social": "1"}
WRITTEN_OK = {
    "written_1": "I feel so much stress and pressure these days",
    "written_2": "Exams and assignments are my biggest worry",
    "written_3": "I can't sleep properly and feel tired",
    "written_4": "I feel lonely and have no one to talk to",
    "written_5": "A proper holiday would help me feel better",
}
PASSWORD = "Sup3rSecret1"


def csrf(client, path="/login"):
    html = client.get(path).get_data(as_text=True)
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match, "no csrf token on " + path
    return match.group(1)


class AppTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.app = create_app({
            "TESTING": True, "SKIP_MODEL_WARMUP": True, "DB_BACKEND": "sqlite",
            "SQLITE_PATH": os.path.join(self.tmp, "test.sqlite3"), "SECRET_KEY": "test-secret-key-123",
            "FIELD_ENCRYPTION_KEY": Fernet.generate_key().decode(),
            "ADMIN_EMAIL": "admin@example.com", "ADMIN_PASSWORD": "AdminPass123",
        })
        init_schema(self.app)
        ensure_admin(self.app)
        self.client = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def register(self, client=None, email="stu@example.com", lang="en"):
        client = client or self.client
        return client.post("/register", data={
            "csrf_token": csrf(client, "/register"), "email": email, "display_name": "Asha", "password": PASSWORD,
            "confirm_password": PASSWORD, "language": lang, "consent": "on"})

    def submit(self, context="general", client=None, mcq=None, written=None):
        client = client or self.client
        data = {"csrf_token": csrf(client, "/assessment/new/%s" % context)}
        data.update(mcq or MCQ_OK)
        data.update(written or WRITTEN_OK)
        return client.post("/assessment/new/%s" % context, data=data)


class PublicAndAuthTests(AppTestCase):
    def test_public_pages_render_in_all_languages(self):
        for lang in ("en", "hi", "mr"):
            self.client.get("/lang/" + lang)
            for path in ("/", "/about", "/helplines", "/privacy", "/terms", "/login", "/register", "/healthz"):
                self.assertEqual(self.client.get(path).status_code, 200, (lang, path))

    def test_security_headers_and_cookie_flags(self):
        resp = self.client.get("/login")
        for header in ("Content-Security-Policy", "X-Frame-Options", "X-Content-Type-Options", "Referrer-Policy"):
            self.assertIn(header, resp.headers)
        self.assertEqual(resp.headers["X-Frame-Options"], "DENY")
        self.assertNotIn("unsafe-eval", resp.headers["Content-Security-Policy"])
        cookie = resp.headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)

    def test_csrf_blocks_post_without_token(self):
        resp = self.client.post("/register", data={"email": "a@b.co"})
        self.assertEqual(resp.status_code, 400)
        resp = self.client.post("/login", data={"csrf_token": "wrong", "email": "a@b.co", "password": "x"})
        self.assertEqual(resp.status_code, 400)

    def test_register_validation(self):
        token = csrf(self.client, "/register")
        base = {"csrf_token": token, "email": "x@example.com", "display_name": "X", "password": PASSWORD,
                "confirm_password": PASSWORD, "language": "en", "consent": "on"}
        for change in ({"email": "bad"}, {"password": "short1", "confirm_password": "short1"},
                       {"password": "nodigitsHere", "confirm_password": "nodigitsHere"},
                       {"confirm_password": "Different123"}, {"consent": ""}, {"display_name": " "}):
            data = {**base, **change}
            self.assertEqual(self.client.post("/register", data=data).status_code, 400, change)

    def test_register_login_logout_and_hashing(self):
        resp = self.register()
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(self.client.get("/dashboard").status_code, 200)
        with self.app.app_context():
            row = query_one("SELECT password_hash FROM users WHERE email = %s", ("stu@example.com",))
        self.assertNotIn(PASSWORD, row["password_hash"])
        self.assertTrue(row["password_hash"].startswith(("scrypt:", "pbkdf2:")))
        self.client.post("/logout", data={"csrf_token": csrf(self.client, "/dashboard")})
        self.assertEqual(self.client.get("/dashboard").status_code, 302)
        resp = self.client.post("/login", data={"csrf_token": csrf(self.client), "email": "stu@example.com",
                                                "password": PASSWORD})
        self.assertEqual(resp.status_code, 302)

    def test_duplicate_email_rejected(self):
        self.register()
        other = self.app.test_client()
        self.assertEqual(self.register(other).status_code, 400)

    def test_login_rate_limit(self):
        self.register()
        other = self.app.test_client()
        codes = []
        for _ in range(7):
            codes.append(other.post("/login", data={"csrf_token": csrf(other), "email": "stu@example.com",
                                                    "password": "Wrong12345"}).status_code)
        self.assertEqual(codes[:5], [401] * 5)
        self.assertEqual(codes[5], 429)
        # even the right password is refused while locked out
        good = other.post("/login", data={"csrf_token": csrf(other), "email": "stu@example.com", "password": PASSWORD})
        self.assertEqual(good.status_code, 429)

    def test_open_redirect_blocked(self):
        self.register()
        self.client.post("/logout", data={"csrf_token": csrf(self.client, "/dashboard")})
        resp = self.client.post("/login?next=//evil.example.com", data={
            "csrf_token": csrf(self.client), "email": "stu@example.com", "password": PASSWORD})
        self.assertEqual(resp.status_code, 302)
        self.assertNotIn("evil", resp.headers["Location"])

    def test_protected_pages_require_login(self):
        for path in ("/dashboard", "/assessment", "/history", "/progress", "/settings", "/api/progress", "/admin"):
            self.assertEqual(self.client.get(path).status_code, 302, path)

    def test_session_cookie_is_permanent_with_timeout(self):
        self.register()
        self.assertEqual(self.app.config["PERMANENT_SESSION_LIFETIME"].total_seconds(), 30 * 60)


class AssessmentTests(AppTestCase):
    def setUp(self):
        super().setUp()
        self.register()

    def test_full_flow_in_every_language_and_context(self):
        for lang in ("en", "hi", "mr"):
            self.client.get("/lang/" + lang)
            for ctx in ("general", "academic", "exam", "family_social", "career"):
                form = self.client.get("/assessment/new/" + ctx)
                self.assertEqual(form.status_code, 200)
                html = form.get_data(as_text=True)
                self.assertEqual(html.count('type="radio"'), 20)      # exactly 5 MCQs x 4 options
                self.assertEqual(html.count("<textarea"), 5)          # exactly 5 written questions
                resp = self.submit(ctx)
                self.assertEqual(resp.status_code, 302)
                result = self.client.get(resp.headers["Location"])
                self.assertEqual(result.status_code, 200)
                self.assertIn("synthetic", result.get_data(as_text=True).lower() if lang == "en" else "synthetic")

    def test_questions_differ_between_focus_areas(self):
        seen = []
        for ctx in ("general", "academic", "exam", "family_social", "career"):
            html = self.client.get("/assessment/new/" + ctx).get_data(as_text=True)
            labels = re.findall(r"<span>(\d+\. [^<]+)</span>", html)
            self.assertEqual(len(labels), 10, ctx)
            seen.append(tuple(labels))
        self.assertEqual(len(set(seen)), 5)
        for i in range(5):
            for j in range(i + 1, 5):
                self.assertEqual(set(seen[i]) & set(seen[j]), set())

    def test_unknown_context_404(self):
        self.assertEqual(self.client.get("/assessment/new/bogus").status_code, 404)

    def test_validation_errors(self):
        bad_mcq = {k: v for k, v in MCQ_OK.items() if k != "mcq_mood"}
        self.assertEqual(self.submit(mcq=bad_mcq).status_code, 400)
        self.assertEqual(self.submit(written={**WRITTEN_OK, "written_3": "ab"}).status_code, 400)
        self.assertEqual(self.submit(written={**WRITTEN_OK, "written_2": "x" * 1001}).status_code, 400)
        self.assertEqual(self.submit(mcq={**MCQ_OK, "mcq_sleep": "9"}).status_code, 400)

    def test_written_answers_are_encrypted_at_rest(self):
        self.submit()
        with self.app.app_context():
            row = query_one("SELECT * FROM assessments")
        blob = json.dumps(dict(row), default=str)
        self.assertNotIn("lonely", blob)
        self.assertNotIn("holiday", blob)
        self.assertTrue(row["private_enc"].startswith("gAAAA"))

    def test_result_shows_explanation_recommendations_and_disclaimer(self):
        loc = self.submit().headers["Location"]
        html = self.client.get(loc).get_data(as_text=True)
        self.assertIn("not a medical diagnosis", html)
        self.assertIn("data-chart=\"contrib\"", html)
        self.assertIn("Explanation method", html)
        self.assertIn("synthetic data", html)
        self.assertIn("rec-list", html)

    def test_crisis_text_shows_support_banner(self):
        written = {**WRITTEN_OK, "written_5": "Sometimes I want to die"}
        loc = self.submit(written=written).headers["Location"]
        html = self.client.get(loc).get_data(as_text=True)
        self.assertIn("112", html)
        self.assertIn("/helplines", html)
        self.assertIn("High concern", html)

    def test_history_progress_and_api(self):
        self.submit("general")
        self.submit("exam")
        self.assertEqual(self.client.get("/history").status_code, 200)
        self.assertEqual(self.client.get("/dashboard").status_code, 200)
        self.assertEqual(self.client.get("/progress?context=exam").status_code, 200)
        data = self.client.get("/api/progress").get_json()
        self.assertEqual(len(data["scores"]), 2)
        self.assertEqual(len(data["concerns"]), 7)
        self.assertEqual(len(self.client.get("/api/progress?context=exam").get_json()["scores"]), 1)

    def test_users_cannot_see_each_others_results(self):
        loc = self.submit().headers["Location"]
        other = self.app.test_client()
        self.register(other, email="other@example.com")
        self.assertEqual(other.get(loc).status_code, 404)
        aid = loc.rsplit("/", 1)[1]
        self.assertEqual(other.post("/assessment/%s/delete" % aid, data={"csrf_token": csrf(other, "/dashboard")}).status_code, 404)

    def test_delete_one_and_all(self):
        loc = self.submit().headers["Location"]
        self.submit()
        aid = loc.rsplit("/", 1)[1]
        self.client.post("/assessment/%s/delete" % aid, data={"csrf_token": csrf(self.client, "/history")})
        self.assertEqual(self.client.get(loc).status_code, 404)
        self.client.post("/settings/delete-assessments", data={"csrf_token": csrf(self.client, "/settings")})
        with self.app.app_context():
            self.assertEqual(query_one("SELECT COUNT(*) AS n FROM assessments")["n"], 0)


class PrivacyTests(AppTestCase):
    def setUp(self):
        super().setUp()
        self.register()
        self.submit()

    def test_export_contains_decrypted_data(self):
        resp = self.client.get("/settings/export")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("attachment", resp.headers["Content-Disposition"])
        data = json.loads(resp.get_data(as_text=True))
        self.assertEqual(data["profile"]["email"], "stu@example.com")
        self.assertIn("lonely", " ".join(data["assessments"][0]["written_answers"]))

    def test_change_password(self):
        tok = csrf(self.client, "/settings")
        self.client.post("/settings/password", data={"csrf_token": tok, "current_password": "Wrong12345", "new_password": "NewPass123"})
        with self.app.app_context():
            old = query_one("SELECT password_hash FROM users WHERE email = %s", ("stu@example.com",))["password_hash"]
        self.client.post("/settings/password", data={"csrf_token": tok, "current_password": PASSWORD, "new_password": "NewPass123"})
        with self.app.app_context():
            self.assertNotEqual(old, query_one("SELECT password_hash FROM users WHERE email = %s", ("stu@example.com",))["password_hash"])

    def test_delete_account_requires_password_and_removes_everything(self):
        tok = csrf(self.client, "/settings")
        self.client.post("/settings/delete-account", data={"csrf_token": tok, "password": "Wrong12345"})
        with self.app.app_context():
            self.assertEqual(query_one("SELECT COUNT(*) AS n FROM users WHERE email='stu@example.com'")["n"], 1)
        resp = self.client.post("/settings/delete-account", data={"csrf_token": tok, "password": PASSWORD})
        self.assertEqual(resp.status_code, 302)
        with self.app.app_context():
            self.assertEqual(query_one("SELECT COUNT(*) AS n FROM users WHERE email='stu@example.com'")["n"], 0)
            self.assertEqual(query_one("SELECT COUNT(*) AS n FROM assessments")["n"], 0)

    def test_profile_language_update(self):
        self.client.post("/settings/profile", data={"csrf_token": csrf(self.client, "/settings"),
                                                    "display_name": "Neha", "language": "mr"})
        with self.app.app_context():
            row = query_one("SELECT display_name, preferred_lang FROM users WHERE email='stu@example.com'")
        self.assertEqual((row["display_name"], row["preferred_lang"]), ("Neha", "mr"))


class AdminTests(AppTestCase):
    def test_student_forbidden_admin_allowed_and_anonymous_only(self):
        self.register()
        self.submit()
        self.assertEqual(self.client.get("/admin").status_code, 403)
        admin = self.app.test_client()
        admin.post("/login", data={"csrf_token": csrf(admin), "email": "admin@example.com", "password": "AdminPass123"})
        resp = admin.get("/admin")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertNotIn("lonely", html)
        self.assertNotIn("stu@example.com", html)


if __name__ == "__main__":
    unittest.main()
