"""Browser test of the production setup: built app, Vercel headers, Postgres and Supabase-style login.

Supabase Auth and Sarvam are local stand-ins, so nothing leaves this machine.
Needs `npm run build` and TEST_POSTGRES_URL (a DISPOSABLE database prepared by backend/tests/test_postgres.py):
    python tests/e2e/test_production_mode.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import uuid
from functools import partial
from http.server import BaseHTTPRequestHandler, SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import jwt
import psycopg
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "frontend" / "dist"
DB = os.environ["TEST_POSTGRES_URL"]
WEB, API, SARVAM = 5180, 8010, 9110
BASE = f"http://127.0.0.1:{WEB}"
SUPABASE = "https://mock.supabase.co"
SECRET = "local-e2e-secret-not-used-anywhere-else"
SHOTS = Path(os.environ.get("SHOTS", ROOT / "tests" / "e2e" / "screenshots"))
MARATHI = "नमस्कार दादी, आज तुमची आठवण आली."
HEADERS = {h["key"]: h["value"] for h in json.loads((ROOT / "vercel.json").read_text())["headers"][0]["headers"]}
sarvam_calls: list[tuple[str, dict]] = []


class Web(SimpleHTTPRequestHandler):
    """Serves the build with the headers from vercel.json and forwards /api to the backend."""

    def log_message(self, *_args):
        pass

    def end_headers(self):
        if not self.path.startswith("/api/"):
            for key, value in HEADERS.items():
                self.send_header(key, value)
        super().end_headers()

    def _api(self):
        body = self.rfile.read(int(self.headers.get("content-length") or 0)) or None
        keep = {k: v for k, v in self.headers.items() if k.lower() in ("authorization", "content-type")}
        try:
            resp = urlopen(Request(f"http://127.0.0.1:{API}{self.path}", body, keep, method=self.command), timeout=30)
        except HTTPError as err:
            resp = err
        data = resp.read()
        self.send_response(resp.status)
        self.send_header("content-type", resp.headers.get("content-type", "application/json"))
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith("/api/"):
            return self._api()
        if not (DIST / self.path.split("?")[0].lstrip("/")).is_file():
            self.path = "/index.html"
        return super().do_GET()

    do_POST = do_PATCH = do_DELETE = _api


class Sarvam(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        sarvam_calls.append((self.path, body))
        content = {"memories": [{"content": "Wants the Diwali photos.", "category": "preference"}],
                   "starters": [{"text": "Ask about the Diwali photos.", "basis": "Approved memory"}]}
        reply = {
            "/translate": {"translated_text": MARATHI, "source_language_code": "en-IN"},
            "/v2/chat/completions": {"choices": [{"message": {"content": json.dumps(content)}}]},
            "/text-to-speech": {"audios": ["UklGRiQAAABXQVZFZm10IBAAAAABAAEAwF0AAIC7AAACABAAZGF0YQAAAAA="]},
        }[self.path]
        data = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class FakeSupabase:
    """Just enough of Supabase Auth: anonymous signup, confirmed signup, single-use refresh tokens."""

    def __init__(self):
        self.users: dict[str, dict] = {}
        self.refresh: dict[str, str] = {}
        self.ttl = 3600
        self.refreshes = 0

    def create(self, email: str | None, meta: dict) -> str:
        uid = str(uuid.uuid4())
        self.users[uid] = {"email": email or "", "user_metadata": meta}
        with psycopg.connect(DB, autocommit=True) as conn:
            conn.execute("insert into auth.users values (%s)", (uid,))
        return uid

    def session(self, uid: str) -> dict:
        now = int(time.time())
        claims = {"sub": uid, "aud": "authenticated", "iss": f"{SUPABASE}/auth/v1", "iat": now, "exp": now + self.ttl}
        token = uuid.uuid4().hex
        self.refresh[token] = uid
        return {"access_token": jwt.encode({**claims, **self.users[uid], "n": token}, SECRET), "refresh_token": token}

    def handle(self, route):
        req = route.request
        cors = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*"}
        status, data = 200, {}
        if req.method != "OPTIONS":
            body = req.post_data_json if req.post_data else {}
            if "/settings" in req.url:
                data = {"external": {"anonymous_users": True}}
            elif "/signup" in req.url:
                uid = self.create(body.get("email"), body["data"])
                data = {"id": uid} if body.get("email") else self.session(uid)  # email needs confirming first
            elif "grant_type=password" in req.url:
                data = self.session(next(u for u, v in self.users.items() if v["email"] == body["email"]))
            elif "grant_type=refresh_token" in req.url:
                uid = self.refresh.pop(body["refresh_token"], None)
                self.refreshes += 1
                status, data = (200, self.session(uid)) if uid else (400, {"msg": "Invalid Refresh Token"})
        route.fulfill(status=status, headers=cors, json=data)


def run(page, elder, auth: FakeSupabase) -> None:
    # 1. A judge opens the sample family without signing up.
    page.goto(BASE, wait_until="networkidle")
    page.get_by_role("button", name="Try a sample family, no signup").click()
    expect(page.get_by_text("Gentle Reminders")).to_be_visible(timeout=15000)
    page.screenshot(path=str(SHOTS / "09_demo_home_mobile.png"))

    # 2. Expired session: renewed silently, the note is saved.
    page.goto(f"{BASE}/relatives", wait_until="networkidle")
    page.get_by_text("Kamla Sharma").first.click()
    expect(page.get_by_text("Conversation Preparation Card")).to_be_visible(timeout=10000)
    profile = page.url
    auth.ttl = 1
    page.evaluate("localStorage.setItem('aangan_access_token', 'expired')")
    page.reload(wait_until="networkidle")
    time.sleep(2)  # the renewed token has now expired too
    auth.ttl = 3600
    before = auth.refreshes
    page.get_by_label("Conversation note").fill("She wants the Diwali photos. Her OTP is 492817.")
    page.get_by_role("button", name="Save note & propose memories").click()
    expect(page.get_by_text("Note saved!")).to_be_visible(timeout=10000)
    assert auth.refreshes == before + 1, "parallel requests must share one refresh"
    sent = [b for p, b in sarvam_calls if p == "/v2/chat/completions"]
    assert sent and "492817" not in json.dumps(sent), "a credential reached Sarvam"

    # 3. Translate the greeting, share it, and reply at length as the elder.
    page.get_by_role("button", name="Elder link").click()
    page.get_by_label("Language for voice playback").select_option("mr-IN")
    page.get_by_role("button", name="Translate to Marathi").click()
    expect(page.get_by_label("Warm message to display & read aloud")).to_have_value(MARATHI)
    page.wait_for_timeout(400)  # opening animation
    box = page.get_by_role("dialog").bounding_box()
    assert box and box["x"] >= 0 and box["y"] >= 0 and box["x"] + box["width"] <= 390, f"dialog off-screen: {box}"
    page.screenshot(path=str(SHOTS / "10_translate_greeting.png"))
    page.get_by_role("button", name="Generate link").click()
    share = page.get_by_label("Elder link URL").input_value()
    assert page.get_by_role("link", name="Share on WhatsApp").get_attribute("href").startswith("https://wa.me/?text=")
    page.get_by_role("button", name="Done").click()
    elder.goto(BASE + "/elder/" + share.rsplit("/", 1)[1], wait_until="networkidle")
    expect(elder.get_by_text("संदेश ऐका")).to_be_visible()
    elder.screenshot(path=str(SHOTS / "11_elder_marathi.png"), full_page=True)
    elder.get_by_text("संदेश ऐका").click()
    elder.wait_for_timeout(800)
    spoken = [b for p, b in sarvam_calls if p == "/text-to-speech"][-1]
    assert (spoken["speaker"], spoken["language_code"], spoken["text"]) == ("ishita_mr_conversational", "mr-IN", MARATHI)
    elder.get_by_label("किंवा छोटा संदेश लिहा").fill("आ" * 600)
    elder.get_by_role("button", name="संदेश पाठवा").click()
    expect(elder.get_by_text("तुमचा संदेश कुटुंबापर्यंत पोहोचला!")).to_be_visible()

    # 4. A dead session goes to sign-in; the unsaved note survives in the tab.
    page.goto(f"{BASE}/reminders", wait_until="networkidle")
    assert "RRULE" in page.get_by_role("link", name="Add to Google Calendar").first.get_attribute("href")
    page.goto(profile, wait_until="networkidle")
    page.get_by_label("Conversation note").fill("Half-written note")
    assert page.evaluate("sessionStorage.length") == 1
    page.evaluate("localStorage.setItem('aangan_access_token','bad'); localStorage.setItem('aangan_refresh_token','bad')")
    page.get_by_role("button", name="Save note & propose memories").click()
    expect(page.get_by_text("Your session ended.")).to_be_visible(timeout=10000)
    assert "Half-written note" in page.evaluate("Object.values(sessionStorage).join()")

    # 5. A real signup keeps its details through email confirmation and always reaches onboarding.
    page.get_by_role("tab", name="Create account").click()
    page.get_by_label("Your name").fill("Abhi")
    page.get_by_label("Family space name").fill("Aware Aangan")
    page.get_by_label("Preferred language").select_option("mr-IN")
    email = f"user{uuid.uuid4().hex[:6]}@example.com"
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password", exact=True).fill("StrongPass123!")
    page.get_by_role("button", name="Open your private Aangan").click()
    expect(page.get_by_text("check your email to confirm")).to_be_visible()
    page.get_by_role("tab", name="Sign in").click()
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password", exact=True).fill("StrongPass123!")
    page.get_by_role("button", name="Sign in to Aangan").click()
    page.wait_for_url("**/onboarding")
    expect(page.get_by_label("How should your family see your name?")).to_have_value("Abhi")

    # 6. A server outage must not sign anyone out.
    page.route("**/api/v1/auth/me", lambda r: r.abort())
    page.reload(wait_until="networkidle")
    expect(page.get_by_text("You are still signed in.")).to_be_visible()
    page.unroute("**/api/v1/auth/me")
    page.get_by_role("button", name="Try again").click()
    expect(page.get_by_text("Welcome to your Aangan")).to_be_visible()


def main() -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    for port, handler in ((WEB, partial(Web, directory=str(DIST))), (SARVAM, Sarvam)):
        threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever, daemon=True).start()
    env = {**os.environ, "DATABASE_URL": DB, "APP_ENV": "production", "AUTH_MODE": "supabase", "SUPABASE_URL": SUPABASE,
           "SUPABASE_ANON_KEY": "anon", "SUPABASE_JWT_SECRET": SECRET, "SARVAM_API_KEY": "fake",
           "SARVAM_BASE_URL": f"http://127.0.0.1:{SARVAM}", "PUBLIC_APP_URL": BASE}
    server = [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(API), "--log-level", "warning"]
    backend = subprocess.Popen(server, cwd=ROOT / "backend", env=env)
    problems: list[str] = []
    auth = FakeSupabase()
    try:
        for _ in range(50):
            try:
                urlopen(f"http://127.0.0.1:{API}/health", timeout=1)
                break
            except OSError:
                time.sleep(0.2)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            pages = []
            for _ in range(2):
                ctx = browser.new_context(viewport={"width": 390, "height": 844})
                ctx.route(f"{SUPABASE}/**", auth.handle)
                page = ctx.new_page()
                page.on("pageerror", lambda err: problems.append(str(err)))
                page.on("console", lambda m: problems.append(m.text) if "Content Security Policy" in m.text else None)
                pages.append(page)
            run(pages[0], pages[1], auth)
            browser.close()
    finally:
        backend.terminate()
    assert not problems, problems
    print("PRODUCTION-MODE E2E PASSED")


if __name__ == "__main__":
    main()
