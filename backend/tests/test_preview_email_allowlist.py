"""Preview-only email allowlist: in preview only @resend.dev and PREVIEW_EMAIL_ALLOWLIST get real mail."""
import asyncio
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import core.db
import services.email as em


class _Coll:
    def __init__(self):
        self.docs = []

    async def insert_one(self, doc):
        self.docs.append(dict(doc))

    async def update_one(self, q, upd):
        for d in self.docs:
            if d.get("_id") == q.get("_id"):
                d.update(upd["$set"])

    async def find_one(self, q, proj=None):
        return next((d for d in self.docs if d.get("_id") == q.get("_id")), None)


class _DB:
    def __init__(self):
        self.email_outbox = _Coll()


@pytest.fixture
def env(monkeypatch):
    sent = []
    fake_db = _DB()
    monkeypatch.setattr(core.db, "db", fake_db)
    monkeypatch.setattr(em, "RESEND_API_KEY", "re_fake_for_tests")
    monkeypatch.setattr(em, "PREVIEW_ALLOWLIST", {"owner@allowed.test"})
    monkeypatch.setattr(em.resend.Emails, "send", lambda params, options=None: sent.append(params) or {"id": "x"})
    return sent, fake_db


def _preview(monkeypatch, on):
    monkeypatch.setattr(em, "IS_LOCAL_DEV", on)


def test_resend_dev_address_is_sent(env, monkeypatch):
    sent, _ = env
    _preview(monkeypatch, True)
    assert asyncio.run(em.send_email("delivered+allow@resend.dev", "Hi", "<p>x</p>"))
    assert [p["to"] for p in sent] == [["delivered+allow@resend.dev"]]


def test_allowlisted_address_is_sent(env, monkeypatch):
    sent, _ = env
    _preview(monkeypatch, True)
    assert asyncio.run(em.send_email("Owner@Allowed.test", "Hi", "<p>x</p>"))
    assert len(sent) == 1


def test_admin_inbox_passes_through(monkeypatch):
    import importlib

    import core.config
    monkeypatch.setenv("PREVIEW_EMAIL_ALLOWLIST", "owner@allowed.test")
    monkeypatch.setattr(core.config, "ADMIN_INBOX", "inbox@inbox-host.app")
    reloaded = importlib.reload(em)
    try:
        assert reloaded.PREVIEW_ALLOWLIST == {"owner@allowed.test", "inbox@inbox-host.app"}
        assert reloaded._preview_allowed(["Inbox@Inbox-Host.app", "x@gmail.com"]) == ["Inbox@Inbox-Host.app"]
    finally:
        monkeypatch.undo()
        importlib.reload(em)


def test_admin_forward_reaches_inbox_in_preview(env, monkeypatch):
    sent, fake_db = env
    _preview(monkeypatch, True)
    monkeypatch.setattr(em, "ADMIN_INBOX", "inbox@inbox-host.app")
    monkeypatch.setattr(em, "PREVIEW_ALLOWLIST", {"owner@allowed.test", "inbox@inbox-host.app"})
    asyncio.run(em.admin_forward("bug report", [("Message", "hi")]))
    row = fake_db.email_outbox.docs[-1]
    assert row["status"] == "queued" and row["to"] == "inbox@inbox-host.app"
    row["_id"] = 7
    asyncio.run(em._deliver_outbox_doc(row))
    assert [p["to"] for p in sent] == [["inbox@inbox-host.app"]]


def test_random_address_suppressed_and_recorded(env, monkeypatch):
    sent, fake_db = env
    _preview(monkeypatch, True)
    assert asyncio.run(em.send_email("someone@gmail.com", "Digest", "<p>x</p>"))
    assert asyncio.run(em.enqueue_email("someone@gmail.com", "Verify", "<p>x</p>"))
    assert sent == []
    rows = fake_db.email_outbox.docs
    assert [r["status"] for r in rows] == ["suppressed", "suppressed"]
    assert all(r["html"] is None for r in rows)


def test_mixed_recipients_keep_only_allowed(env, monkeypatch):
    sent, fake_db = env
    _preview(monkeypatch, True)
    assert asyncio.run(em.send_email(["someone@gmail.com", "delivered@resend.dev"], "Hi", "<p>x</p>"))
    assert sent[0]["to"] == ["delivered@resend.dev"]
    assert asyncio.run(em.enqueue_email(["someone@gmail.com", "owner@allowed.test"], "Hi", "<p>x</p>"))
    assert fake_db.email_outbox.docs[-1]["to"] == ["owner@allowed.test"]
    assert fake_db.email_outbox.docs[-1]["status"] == "queued"


def test_queued_row_suppressed_at_delivery(env, monkeypatch):
    sent, fake_db = env
    _preview(monkeypatch, True)
    fake_db.email_outbox.docs.append({"_id": 1, "to": "someone@gmail.com", "subject": "Old", "html": "<p>x</p>",
                                      "status": "sending"})
    asyncio.run(em._deliver_outbox_doc(fake_db.email_outbox.docs[0]))
    assert sent == []
    assert fake_db.email_outbox.docs[0]["status"] == "suppressed"


def test_preview_off_unchanged(env, monkeypatch):
    sent, fake_db = env
    _preview(monkeypatch, False)
    assert asyncio.run(em.send_email("someone@gmail.com", "Hi", "<p>x</p>"))
    assert sent[0]["to"] == ["someone@gmail.com"]
    assert asyncio.run(em.enqueue_email("someone@gmail.com", "Hi", "<p>x</p>"))
    assert fake_db.email_outbox.docs[-1]["status"] == "queued"
    assert fake_db.email_outbox.docs[-1]["to"] == "someone@gmail.com"


def test_reserved_domain_still_skipped(env, monkeypatch):
    sent, fake_db = env
    for on in (True, False):
        _preview(monkeypatch, on)
        assert asyncio.run(em.enqueue_email("member.test@example.com", "Hi", "<p>x</p>"))
    assert sent == [] and fake_db.email_outbox.docs == []
