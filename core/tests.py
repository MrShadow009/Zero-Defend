from django.test import TestCase, Client
from django.contrib.auth.models import User, Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.cache import cache
from .engine import *
from .monitor import monitor, alert, Baseline, rates
from types import SimpleNamespace


class LiveTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        Policy.objects.create(pk=1, cuts=[25, 50, 75])
        for name, role in [
            ("admin", "Administrator"),
            ("reader", "Viewer"),
            ("analyst", "Security Analyst"),
        ]:
            u = User.objects.create_user(name)
            u.groups.add(Group.objects.create(name=role))

    def setUp(self):
        cache.clear()
        self.client.force_login(User.objects.get(username="admin"))
        self.viewer = Client()
        self.viewer.force_login(User.objects.get(username="reader"))

    def cmd(self, op, code=200, **data):
        r = self.client.post(
            "/api/command", dict(op=op, **data), content_type="application/json"
        )
        self.assertEqual(r.status_code, code, r.content)
        return r.json()

    def add(self):
        r = self.client.post(
            "/api/upload", {"file": SimpleUploadedFile("notes.txt", b"private text")}
        )
        self.assertEqual(r.status_code, 200)

    def fetch(self, c, code):
        r = c.post(
            "/api/vault", dict(file="notes.txt"), content_type="application/json"
        )
        self.assertEqual(r.status_code, code)
        if code != 200:
            self.assertNotIn(b"private text", r.content)
        else:
            self.assertEqual(r.content, b"private text")

    def plan(self, ctrl, op="approve"):
        self.add()
        for _ in range(3):
            self.fetch(self.viewer, 403)
        self.cmd("acl", file="notes.txt", names=["admin", "reader"])
        self.fetch(self.viewer, 200)
        i = Incident.objects.get()
        self.cmd("investigate", id=i.id)
        self.cmd("modify", id=i.id, control=ctrl, minutes=10)
        self.cmd("submit", id=i.id)
        return self.cmd(op, id=i.id, control=ctrl, minutes=10, limit=5)

    def test_empty(self):
        s = self.client.get("/api/state").json()
        self.assertFalse(s["monitor"]["running"])
        self.assertEqual(s["events"] + s["files"] + s["monitor"]["samples"], [])

    def test_vault(self):
        self.add()
        self.assertNotIn(b"private text", bytes(Resource.objects.get().encrypted))
        self.fetch(self.client, 200)
        self.fetch(self.viewer, 403)

    def test_rollback(self):
        self.assertEqual(self.plan("Suspend vault access")["message"], "Verified")
        self.fetch(self.viewer, 403)
        self.fetch(self.client, 200)
        self.cmd("restore", id=Action.objects.get().id)
        self.fetch(self.viewer, 200)

    def test_file_lock(self):
        self.plan("Restrict file")
        self.fetch(self.client, 403)

    def test_revocation(self):
        self.plan("Revoke sessions")
        self.assertEqual(self.viewer.get("/api/state").status_code, 403)
        self.fetch(self.client, 200)

    def test_ip_expiration(self):
        self.plan("Block vault IP")
        self.fetch(self.viewer, 403)
        Action.objects.update(expires=now() - timedelta(seconds=1))
        self.fetch(self.viewer, 200)

    def test_limit(self):
        self.plan("Rate limit")
        for i in range(4):
            self.fetch(self.viewer, 200)
        self.fetch(self.viewer, 429)

    def test_rejection(self):
        self.plan("Restrict file", "reject")
        self.fetch(self.viewer, 200)
        self.assertFalse(Action.objects.exists())

    def test_download_incident(self):
        self.add()
        for _ in range(8):
            self.fetch(self.client, 200)
        self.assertEqual(Incident.objects.get().category, "Unusual download activity")

    def test_roles(self):
        for name in ["reader", "analyst"]:
            self.client.force_login(User.objects.get(username=name))
            for op in ("start", "stop", "approve", "policy", "acl", "label"):
                self.cmd(op, 403)

    def test_csrf(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(User.objects.get(username="admin"))
        self.assertEqual(c.post("/api/command", {"op": "start"}).status_code, 403)

    def test_network(self):
        a = SimpleNamespace(bytes_recv=200, bytes_sent=300)
        b = SimpleNamespace(bytes_recv=300, bytes_sent=320)
        self.assertEqual(rates(None, {}, 1), (None, None))
        self.assertEqual(rates({"net": a}, {"net": b}, 2), (50, 10))
        self.assertEqual(rates({"net": b}, {"net": a}, 1), (0, 0))

    def test_alert(self):
        s = {"cpu": 97, "tx": 0}
        alert(s, [s, s], "local")
        self.assertFalse(Incident.objects.exists())
        alert(s, [s, s, s], "local")
        alert(s, [s, s, s], "local")
        self.assertEqual(Incident.objects.count(), 1)

    def test_login_control(self):
        for _ in range(5):
            self.viewer.post("/api/login", {})
        i = Incident.objects.get()
        self.cmd("investigate", id=i.pk)
        self.cmd("submit", id=i.pk)
        self.cmd("approve", id=i.pk, control=i.control, minutes=i.minutes, limit=5)
        self.assertEqual(self.viewer.post("/api/login", {}).status_code, 429)

    def test_hybrid(self):
        b = Baseline()
        for j in range(85):
            s = dict(cpu=j % 8 + 5, memory=44, count=58, rx=j + 60, tx=j + 1)
            if j > 60:
                ReviewedSample.objects.create(
                    observed=now() + timedelta(seconds=j),
                    vector=list(s.values()),
                    operator="test",
                    unusual=j % 2 == 0,
                )
            b.update(s)
        self.assertIn("vote", s)
        self.assertIn("mse", s)
        self.assertGreater(b.report["test"], 0)
