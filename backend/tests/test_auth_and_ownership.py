import copy
import os
import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx
from bson import ObjectId
from fastapi.testclient import TestClient
from openai import RateLimitError
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

os.environ.setdefault("GROQ_API_KEY", "test-placeholder-key")
os.environ.setdefault("GOOGLE_CLIENT_ID", "test-google-client-id.apps.googleusercontent.com")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173")
os.environ.setdefault("COOKIE_SECURE", "false")
os.environ.setdefault("COOKIE_SAMESITE", "lax")

# Provide lightweight google-auth stubs only if google-auth is not installed in the env.
try:
    import google.oauth2.id_token  # noqa: F401
except ImportError:
    import google  # preserve existing google namespace package (e.g. google.protobuf)

    google_auth_pkg = types.ModuleType("google.auth")
    google_auth_exceptions = types.ModuleType("google.auth.exceptions")

    class GoogleAuthError(Exception):
        pass

    google_auth_exceptions.GoogleAuthError = GoogleAuthError
    google_auth_pkg.exceptions = google_auth_exceptions

    google_auth_transport = types.ModuleType("google.auth.transport")
    google_auth_transport_requests = types.ModuleType("google.auth.transport.requests")
    google_auth_transport_requests.Request = MagicMock
    google_auth_transport.requests = google_auth_transport_requests

    google_oauth2 = types.ModuleType("google.oauth2")
    google_oauth2_id_token = types.ModuleType("google.oauth2.id_token")
    google_oauth2_id_token.verify_oauth2_token = MagicMock()
    google_oauth2.id_token = google_oauth2_id_token

    google.auth = google_auth_pkg
    google.oauth2 = google_oauth2
    sys.modules["google.auth"] = google_auth_pkg
    sys.modules["google.auth.exceptions"] = google_auth_exceptions
    sys.modules["google.auth.transport"] = google_auth_transport
    sys.modules["google.auth.transport.requests"] = google_auth_transport_requests
    sys.modules["google.oauth2"] = google_oauth2
    sys.modules["google.oauth2.id_token"] = google_oauth2_id_token

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.database import (  # noqa: E402
    get_db,
    get_sessions_collection,
    get_users_collection,
)
from app.main import app  # noqa: E402
from app.services.auth_service import auth_service, hash_session_token  # noqa: E402
from app.services.research_limiter import ResearchSubmissionLimiter  # noqa: E402
from app.schemas.requests import AnalysisRequest  # noqa: E402


class InMemoryCursor:
    def __init__(self, docs):
        self._docs = docs

    def sort(self, key_list):
        docs = list(self._docs)
        for field, direction in reversed(key_list):
            docs.sort(key=lambda d: d.get(field), reverse=(direction == -1))
        return InMemoryCursor(docs)

    def __iter__(self):
        return iter(self._docs)


class InMemoryDeleteResult:
    def __init__(self, deleted_count: int):
        self.deleted_count = deleted_count


class InMemoryInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class InMemoryCollection:
    def __init__(self, unique_fields=None):
        self.docs = []
        self.unique_fields = unique_fields or []

    def _matches(self, doc, query):
        for k, v in query.items():
            if doc.get(k) != v:
                return False
        return True

    def _check_unique(self, candidate):
        for fields in self.unique_fields:
            if all(f in candidate and candidate[f] is not None for f in fields):
                for existing in self.docs:
                    if all(existing.get(f) == candidate[f] for f in fields):
                        raise DuplicateKeyError("duplicate key")

    def find_one(self, query):
        for doc in self.docs:
            if self._matches(doc, query):
                return copy.deepcopy(doc)
        return None

    def find(self, query=None, projection=None):
        query = query or {}
        matched = []
        for doc in self.docs:
            if self._matches(doc, query):
                if projection:
                    matched.append({k: copy.deepcopy(doc[k]) for k in projection if k in doc})
                else:
                    matched.append(copy.deepcopy(doc))
        return InMemoryCursor(matched)

    def insert_one(self, document):
        doc = copy.deepcopy(document)
        if "_id" not in doc:
            doc["_id"] = ObjectId()
        self._check_unique(doc)
        self.docs.append(doc)
        return InMemoryInsertResult(doc["_id"])

    def find_one_and_update(self, query, update, upsert=False, return_document=ReturnDocument.AFTER):
        target = None
        for doc in self.docs:
            if self._matches(doc, query):
                target = doc
                break

        if target is None:
            if not upsert:
                return None
            target = {"_id": ObjectId()}
            for k, v in update.get("$setOnInsert", {}).items():
                target[k] = copy.deepcopy(v)
            for k, v in update.get("$set", {}).items():
                target[k] = copy.deepcopy(v)
            self._check_unique(target)
            self.docs.append(target)
            return copy.deepcopy(target)

        for k, v in update.get("$set", {}).items():
            target[k] = copy.deepcopy(v)
        return copy.deepcopy(target)

    def delete_one(self, query):
        for idx, doc in enumerate(self.docs):
            if self._matches(doc, query):
                self.docs.pop(idx)
                return InMemoryDeleteResult(1)
        return InMemoryDeleteResult(0)


def _fresh_claims(sub="google-sub-1", email="user1@example.com", name="User One", offset_sec=0):
    now = int(datetime.now(timezone.utc).timestamp())
    return {
        "iss": "https://accounts.google.com",
        "sub": sub,
        "email": email,
        "email_verified": True,
        "name": name,
        "picture": "https://example.com/pic.png",
        "iat": now - offset_sec,
        "exp": now + 3600,
    }


class TestAuthAndReportOwnership(unittest.TestCase):
    def setUp(self):
        self.users = InMemoryCollection(unique_fields=[("provider", "google_sub")])
        self.sessions = InMemoryCollection(unique_fields=[("token_hash",)])
        self.reports = InMemoryCollection(unique_fields=[("owner_id", "research_id")])
        app.dependency_overrides[get_users_collection] = lambda: self.users
        app.dependency_overrides[get_sessions_collection] = lambda: self.sessions
        app.dependency_overrides[get_db] = lambda: self.reports
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()

    def _login_user(self, sub="google-sub-1", email="user1@example.com", name="User One", client=None):
        target_client = client or TestClient(app)
        claims = _fresh_claims(sub=sub, email=email, name=name)
        with patch(
            "app.services.auth_service.google_id_token.verify_oauth2_token",
            return_value=claims,
        ):
            res = target_client.post(
                "/auth/google",
                json={"id_token": f"token-for-{sub}"},
                headers={"Origin": "http://localhost:5173"},
            )
        self.assertEqual(res.status_code, 200, res.text)
        cookie_val = res.cookies.get("ascent_session")
        self.assertTrue(cookie_val)
        return res.json(), {"ascent_session": cookie_val}, target_client

    def test_google_token_verification_success_and_rejections(self):
        claims = _fresh_claims()
        with patch(
            "app.services.auth_service.google_id_token.verify_oauth2_token",
            return_value=claims,
        ):
            verified = auth_service.verify_google_id_token("valid-token")
            self.assertEqual(verified["sub"], "google-sub-1")

        # Invalid signature / ValueError
        with patch(
            "app.services.auth_service.google_id_token.verify_oauth2_token",
            side_effect=ValueError("bad sig"),
        ):
            res = self.client.post("/auth/google", json={"id_token": "bad"})
            self.assertEqual(res.status_code, 401)

        # Unverified email
        bad_claims = _fresh_claims()
        bad_claims["email_verified"] = False
        with patch(
            "app.services.auth_service.google_id_token.verify_oauth2_token",
            return_value=bad_claims,
        ):
            self.assertEqual(self.client.post("/auth/google", json={"id_token": "t"}).status_code, 401)

        # Wrong issuer
        bad_iss = _fresh_claims()
        bad_iss["iss"] = "https://evil.example.com"
        with patch(
            "app.services.auth_service.google_id_token.verify_oauth2_token",
            return_value=bad_iss,
        ):
            self.assertEqual(self.client.post("/auth/google", json={"id_token": "t"}).status_code, 401)

        # Stale iat (> 5 minutes + 60s skew)
        stale_claims = _fresh_claims(offset_sec=500)
        with patch(
            "app.services.auth_service.google_id_token.verify_oauth2_token",
            return_value=stale_claims,
        ):
            self.assertEqual(self.client.post("/auth/google", json={"id_token": "t"}).status_code, 401)

    def test_user_identity_and_concurrent_upsert_race(self):
        user_json, _, _ = self._login_user(sub="sub-abc", email="a@example.com")
        self.assertTrue(ObjectId.is_valid(user_json["id"]))
        self.assertNotEqual(user_json["id"], "sub-abc")

        # Simulate DuplicateKeyError race on insert, resolved by retry find_one_and_update
        calls = {"count": 0}
        orig_find_one_and_update = self.users.find_one_and_update

        def race_upsert(query, update, upsert=False, return_document=ReturnDocument.AFTER):
            calls["count"] += 1
            if calls["count"] == 1 and upsert:
                raise DuplicateKeyError("concurrent insert")
            return orig_find_one_and_update(query, update, upsert=False, return_document=return_document)

        with patch.object(self.users, "find_one_and_update", side_effect=race_upsert):
            doc = auth_service.upsert_google_user(self.users, _fresh_claims(sub="sub-abc", email="a@example.com"))
        self.assertEqual(str(doc["_id"]), user_json["id"])

    def test_session_lifecycle_expiration_and_logout(self):
        browser = TestClient(app)
        user_json, cookies, _ = self._login_user(client=browser)
        self.assertEqual(len(self.sessions.docs), 1)
        stored_session = self.sessions.docs[0]
        # Raw token is never stored; only SHA-256 hash
        self.assertEqual(stored_session["token_hash"], hash_session_token(cookies["ascent_session"]))
        self.assertNotEqual(stored_session["token_hash"], cookies["ascent_session"])
        self.assertEqual(browser.get("/auth/me").status_code, 200)

        # New login revokes previous session presented by browser
        _, cookies2, _ = self._login_user(client=browser)
        self.assertEqual(len(self.sessions.docs), 1)
        old_client = TestClient(app)
        old_client.cookies.set("ascent_session", cookies["ascent_session"])
        self.assertEqual(old_client.get("/auth/me").status_code, 401)
        self.assertEqual(browser.get("/auth/me").status_code, 200)

        # Expired session is rejected and cleaned up
        self.sessions.docs[0]["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=5)
        self.assertEqual(browser.get("/auth/me").status_code, 401)
        self.assertEqual(len(self.sessions.docs), 0)

        # Logout revokes current session
        _, cookies3, _ = self._login_user(client=browser)
        self.assertEqual(len(self.sessions.docs), 1)
        logout_res = browser.post(
            "/auth/logout",
            headers={"Origin": "http://localhost:5173"},
        )
        self.assertEqual(logout_res.status_code, 200)
        self.assertEqual(len(self.sessions.docs), 0)
        self.assertEqual(browser.get("/auth/me").status_code, 401)

    def test_invalid_or_missing_cookies_and_cache_headers(self):
        me_res = self.client.get("/auth/me")
        self.assertEqual(me_res.status_code, 401)
        self.assertEqual(me_res.headers.get("cache-control"), "no-store")
        self.assertEqual(
            self.client.get("/auth/me", cookies={"ascent_session": "bogus"}).status_code,
            401,
        )

    def test_origin_and_content_type_validation(self):
        # Untrusted Origin rejected on login, logout, report create, report delete
        self.assertEqual(
            self.client.post(
                "/auth/google",
                json={"id_token": "x"},
                headers={"Origin": "https://evil.example.com"},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                "/auth/logout",
                headers={"Origin": "https://evil.example.com"},
            ).status_code,
            403,
        )
        _, _, authed_client = self._login_user()
        self.assertEqual(
            authed_client.post(
                "/reports",
                json={"research_id": "r1", "ticker": "AAPL", "query": "q"},
                headers={"Origin": "https://evil.example.com"},
            ).status_code,
            403,
        )
        self.assertEqual(
            authed_client.delete(
                f"/reports/{ObjectId()}",
                headers={"Sec-Fetch-Site": "cross-site"},
            ).status_code,
            403,
        )
        # Non-JSON Content-Type rejected with 415
        self.assertEqual(
            self.client.post(
                "/auth/google",
                content="id_token=abc",
                headers={"Content-Type": "text/plain"},
            ).status_code,
            415,
        )

    def test_unauthenticated_report_access_rejected(self):
        fake_id = str(ObjectId())
        self.assertEqual(
            self.client.post("/reports", json={"research_id": "r1", "ticker": "AAPL", "query": "q"}).status_code,
            401,
        )
        self.assertEqual(self.client.get("/reports").status_code, 401)
        self.assertEqual(self.client.get(f"/reports/{fake_id}").status_code, 401)
        self.assertEqual(self.client.get(f"/reports/{fake_id}/pdf").status_code, 401)
        self.assertEqual(self.client.delete(f"/reports/{fake_id}").status_code, 401)

    def test_two_user_report_isolation_and_ownership_enforcement(self):
        user1, _, client1 = self._login_user(sub="sub-1", email="u1@example.com")
        user2, _, client2 = self._login_user(sub="sub-2", email="u2@example.com")

        # Client cannot inject owner_id
        forged = client1.post(
            "/reports",
            json={"research_id": "r-forge", "ticker": "AAPL", "query": "q", "owner_id": user2["id"]},
        )
        self.assertEqual(forged.status_code, 422)

        # User 1 creates report
        create1 = client1.post(
            "/reports",
            json={"research_id": "res-1", "ticker": "AAPL", "query": "Analyze AAPL", "report": "# Apple"},
        )
        self.assertEqual(create1.status_code, 200, create1.text)
        self.assertEqual(create1.headers.get("cache-control"), "no-store")
        rep1_id = create1.json()["id"]
        self.assertEqual(str(self.reports.docs[0]["owner_id"]), user1["id"])

        # User 2 sees empty list and gets 404 on retrieval, PDF, and delete
        self.assertEqual(client2.get("/reports").json(), [])
        self.assertEqual(client2.get(f"/reports/{rep1_id}").status_code, 404)
        self.assertEqual(client2.get(f"/reports/{rep1_id}/pdf").status_code, 404)
        self.assertEqual(client2.delete(f"/reports/{rep1_id}").status_code, 404)

        # User 1 can retrieve, export PDF, and delete
        self.assertEqual(client1.get(f"/reports/{rep1_id}").status_code, 200)
        pdf_res = client1.get(f"/reports/{rep1_id}/pdf")
        self.assertEqual(pdf_res.status_code, 200)
        self.assertTrue(pdf_res.content.startswith(b"%PDF-"))
        self.assertEqual(client1.delete(f"/reports/{rep1_id}").status_code, 200)
        self.assertEqual(client1.get(f"/reports/{rep1_id}").status_code, 404)

    def test_duplicate_save_prevention_and_same_ticker_allowed(self):
        _, _, authed_client = self._login_user()
        payload = {"research_id": "res-dup", "ticker": "MSFT", "query": "Analyze MSFT", "report": "# MSFT"}
        first = authed_client.post("/reports", json=payload)
        second = authed_client.post("/reports", json=payload)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.json()["id"], second.json()["id"])
        self.assertEqual(len(self.reports.docs), 1)

        # Different research_id for same ticker creates a separate report
        third = authed_client.post(
            "/reports",
            json={"research_id": "res-new", "ticker": "MSFT", "query": "Analyze MSFT again"},
        )
        self.assertEqual(third.status_code, 200)
        self.assertNotEqual(third.json()["id"], first.json()["id"])
        self.assertEqual(len(self.reports.docs), 2)

    def test_currency_is_preserved_in_report_save_and_retrieval(self):
        _, _, client = self._login_user()
        response = client.post(
            "/reports",
            json={
                "research_id": "currency-research",
                "ticker": "RELIANCE.NS",
                "query": "Review the business.",
                "market": {
                    "ticker": "RELIANCE.NS",
                    "current_price": 1450.25,
                    "currency": "INR",
                },
            },
        )

        self.assertEqual(response.status_code, 200, response.text)
        report_id = response.json()["id"]
        self.assertEqual(response.json()["market"]["currency"], "INR")
        self.assertEqual(self.reports.docs[0]["market"]["currency"], "INR")
        retrieved = client.get(f"/reports/{report_id}")
        self.assertEqual(retrieved.json()["market"]["currency"], "INR")

    def test_legacy_unowned_reports_excluded(self):
        _, _, authed_client = self._login_user()
        legacy_id = ObjectId()
        self.reports.docs.append(
            {
                "_id": legacy_id,
                "ticker": "TSLA",
                "company": "Tesla",
                "query": "Legacy query",
                "created_at": datetime.now(timezone.utc),
                "report": "# Legacy",
            }
        )
        self.assertEqual(authed_client.get("/reports").json(), [])
        self.assertEqual(authed_client.get(f"/reports/{legacy_id}").status_code, 404)
        self.assertEqual(authed_client.get(f"/reports/{legacy_id}/pdf").status_code, 404)
        self.assertEqual(authed_client.delete(f"/reports/{legacy_id}").status_code, 404)
        self.assertEqual(len(self.reports.docs), 1)

    def test_guest_research_without_persistence(self):
        fake_graph = MagicMock()
        fake_graph.stream.return_value = [{"report": {"report": "Guest report"}}]
        fake_graph.invoke.return_value = {"report": "Guest report"}

        with patch("app.api.stock.planner_agent.create_plan", return_value={"agents": ["report"]}), patch(
            "app.api.stock.build_graph", return_value=fake_graph
        ):
            stream_res = self.client.post(
                "/stock/analyze/stream",
                json={"ticker": "AAPL", "query": "Guest research"},
            )
            sync_res = self.client.post(
                "/stock/analyze",
                json={"ticker": "AAPL", "query": "Guest research"},
            )

        self.assertEqual(stream_res.status_code, 200)
        self.assertEqual(stream_res.headers.get("cache-control"), "no-store")
        self.assertIn('"research_id":', stream_res.text)
        self.assertEqual(sync_res.status_code, 200)
        self.assertTrue(sync_res.json()["research_id"])
        self.assertEqual(len(self.reports.docs), 0)

    def test_research_rate_limit_ignores_forwarded_headers(self):
        limiter = ResearchSubmissionLimiter(submissions_per_minute=1)
        fake_graph = MagicMock()
        fake_graph.invoke.return_value = {"report": "Offline report"}

        with patch("app.api.stock.research_limiter", limiter), patch(
            "app.api.stock.planner_agent.create_plan",
            return_value={"agents": ["report"]},
        ), patch("app.api.stock.build_graph", return_value=fake_graph):
            first = self.client.post(
                "/stock/analyze",
                json={"ticker": "AAPL", "query": "Offline research"},
                headers={"X-Forwarded-For": "203.0.113.10"},
            )
            second = self.client.post(
                "/stock/analyze",
                json={"ticker": "AAPL", "query": "Offline research"},
            )

        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(second.status_code, 429)
        self.assertEqual(second.headers.get("retry-after"), "60")
        self.assertEqual(second.json()["detail"]["code"], "research_rate_limited")

    def test_authenticated_research_limit_uses_internal_user_identity(self):
        limiter = ResearchSubmissionLimiter(submissions_per_minute=1)
        _, _, first_user_client = self._login_user(
            sub="rate-user-1",
            email="rate-user-1@example.com",
        )
        _, _, second_user_client = self._login_user(
            sub="rate-user-2",
            email="rate-user-2@example.com",
        )
        fake_graph = MagicMock()
        fake_graph.invoke.return_value = {"report": "Offline report"}

        with patch("app.api.stock.research_limiter", limiter), patch(
            "app.api.stock.planner_agent.create_plan",
            return_value={"agents": ["report"]},
        ), patch("app.api.stock.build_graph", return_value=fake_graph):
            first = first_user_client.post(
                "/stock/analyze",
                json={"ticker": "AAPL", "query": "Offline research"},
            )
            second = second_user_client.post(
                "/stock/analyze",
                json={"ticker": "AAPL", "query": "Offline research"},
            )

        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(second.status_code, 200, second.text)

    def test_provider_rate_limit_is_returned_as_friendly_http_and_sse_errors(self):
        rate_error = RateLimitError(
            "provider quota",
            response=httpx.Response(
                status_code=429,
                headers={"retry-after": "30"},
                json={"error": {"message": "provider quota"}},
                request=httpx.Request(
                    "POST",
                    "https://api.groq.com/openai/v1/chat/completions",
                ),
            ),
            body=None,
        )
        limiter = ResearchSubmissionLimiter(submissions_per_minute=5)

        with patch("app.api.stock.research_limiter", limiter), patch(
            "app.api.stock.build_analysis", side_effect=rate_error
        ):
            sync_response = self.client.post(
                "/stock/analyze",
                json={"ticker": "AAPL", "query": "Offline research"},
            )
            stream_response = self.client.post(
                "/stock/analyze/stream",
                json={"ticker": "AAPL", "query": "Offline research"},
            )

        self.assertEqual(sync_response.status_code, 503)
        self.assertEqual(sync_response.headers.get("retry-after"), "30")
        self.assertEqual(
            sync_response.json()["detail"]["code"],
            "provider_rate_limited",
        )
        self.assertEqual(stream_response.status_code, 200)
        self.assertIn('"code": "provider_rate_limited"', stream_response.text)

        released = limiter.acquire("ip:testclient")
        released.release()

    def test_stream_disconnect_releases_its_slot(self):
        from app.api.stock import event_generator

        limiter = ResearchSubmissionLimiter()
        slot = limiter.acquire("ip:stream-client")
        fake_graph = MagicMock()
        fake_graph.stream.return_value = iter([{"report": {"report": "Offline report"}}])

        with patch(
            "app.api.stock.planner_agent.create_plan",
            return_value={"agents": ["report"]},
        ), patch("app.api.stock.build_graph", return_value=fake_graph):
            events = event_generator(
                AnalysisRequest(ticker="AAPL", query="Offline research"),
                slot,
            )
            next(events)
            next(events)
            events.close()

        replacement = limiter.acquire("ip:another-client")
        replacement.release()


if __name__ == "__main__":
    unittest.main()
