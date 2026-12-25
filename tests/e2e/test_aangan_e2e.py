"""End-to-end Playwright verification of the Aangan hackathon MVP.

Run with backend (http://127.0.0.1:8000) and frontend (http://127.0.0.1:5173) running:
    python tests/e2e/test_aangan_e2e.py
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE_URL = os.environ.get("AANGAN_WEB_URL", "http://127.0.0.1:5173")
SCREENSHOT_DIR = Path("tests/e2e/screenshots")


def main() -> None:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    email = f"e2e-{int(time.time())}@example.com"
    console_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 840})
        page = context.new_page()
        page.on("pageerror", lambda err: console_errors.append(str(err)))

        # 1. Sign up & Onboarding
        page.goto(f"{BASE_URL}/auth", wait_until="networkidle")
        page.screenshot(path=str(SCREENSHOT_DIR / "01_auth.png"))
        page.get_by_label("Your name").fill("Aarav Sharma")
        page.get_by_label("Family space name").fill("Sharma Aangan")
        page.get_by_label("Email").fill(email)
        page.get_by_label("Password", exact=True).fill("StrongPass123!")
        page.get_by_role("button", name="Open your private Aangan").click()
        page.wait_for_url("**/onboarding")
        page.screenshot(path=str(SCREENSHOT_DIR / "02_onboarding.png"))

        # Load clearly labeled [DEMO] family (10 relatives, 3 generations, reminders, note)
        page.get_by_role("button", name="Load [DEMO] sample family").click()
        page.wait_for_url(f"{BASE_URL}/")
        expect(page.get_by_text("Gentle Reminders")).to_be_visible()
        page.screenshot(path=str(SCREENSHOT_DIR / "03_dashboard.png"))

        # 2. Verify Family Tree renders nodes & edges
        page.get_by_role("link", name="Tree", exact=True).click()
        page.wait_for_url("**/tree")
        expect(page.get_by_role("heading", name="Family Tree")).to_be_visible()
        expect(page.locator(".react-flow__node").first).to_be_visible(timeout=10000)
        expect(page.get_by_text("Kamla Sharma").first).to_be_visible()
        expect(page.get_by_text("Dadi ji").first).to_be_visible()
        page.wait_for_timeout(500)
        page.screenshot(path=str(SCREENSHOT_DIR / "04_family_tree.png"))

        # 3. Verify Relatives list & open Kamla Sharma's Preparation Card
        page.get_by_role("link", name="Family", exact=True).click()
        page.wait_for_url("**/relatives")
        expect(page.get_by_role("heading", name="Family", exact=True)).to_be_visible(timeout=10000)
        page.get_by_text("Kamla Sharma").first.click()
        page.wait_for_url("**/relatives/**")
        expect(page.get_by_text("Conversation Preparation Card")).to_be_visible(timeout=10000)
        expect(page.get_by_text("Paternal Grandmother")).to_be_visible()

        # 4. Write post-call note -> propose memories -> approve edited memory
        note_text = "She is doing better after her eye checkup and wants photos from Diwali."
        page.get_by_label("Conversation note").fill(note_text)
        page.get_by_role("button", name="Save note & propose memories").click()
        expect(page.get_by_text("Review Proposed Memories")).to_be_visible(timeout=10000)

        # Approve first proposed memory
        page.get_by_role("button", name="Approve memory").first.click()
        page.wait_for_timeout(800)
        expect(page.get_by_text("Inspect source note").first).to_be_visible()
        page.screenshot(path=str(SCREENSHOT_DIR / "05_profile_prep_card.png"))

        # 5. Generate Elder Link, open it in a separate clean browser context (no auth!), reply, revoke
        page.get_by_role("button", name="Elder link").click()
        page.get_by_role("button", name="Generate link").click()
        share_url = page.get_by_label("Elder link URL").input_value()
        assert "/elder/" in share_url
        page.get_by_role("button", name="Done").click()

        elder_ctx = browser.new_context(viewport={"width": 430, "height": 844})
        elder_page = elder_ctx.new_page()
        elder_page.goto(share_url, wait_until="networkidle")
        expect(elder_page.get_by_text("Namaste, Dadi ji")).to_be_visible()
        # Privacy check: private medical/note details MUST NOT leak to elder view
        assert "eye checkup" not in elder_page.content().lower()
        elder_page.get_by_role("button", name="Please call me").click()
        expect(elder_page.get_by_text("Your message has been sent warmly to your family!")).to_be_visible()
        elder_page.screenshot(path=str(SCREENSHOT_DIR / "06_elder_view_mobile.png"))

        # Revoke link from Settings
        page.get_by_role("link", name="Settings", exact=True).click()
        page.wait_for_url("**/settings")
        page.get_by_role("button", name="Revoke link").first.click()
        expect(page.get_by_text("Revoked").first).to_be_visible()
        page.screenshot(path=str(SCREENSHOT_DIR / "07_settings_privacy.png"))

        # Verify revoked link is inaccessible
        elder_page.reload(wait_until="networkidle")
        expect(elder_page.get_by_text("This family link has ended")).to_be_visible()
        elder_ctx.close()

        # 6. Verify Reminders page & Delete a relative cleanly
        page.get_by_role("link", name="Reminders", exact=True).click()
        page.wait_for_url("**/reminders")
        expect(page.get_by_role("heading", name="Reminders", exact=True)).to_be_visible(timeout=10000)
        expect(page.get_by_text("Check on Dadi ji's knee recovery")).to_be_visible()

        page.get_by_role("link", name="Family", exact=True).click()
        page.wait_for_url("**/relatives")
        expect(page.get_by_role("heading", name="Family", exact=True)).to_be_visible(timeout=10000)
        page.get_by_text("Ananya Sharma").first.click()
        page.wait_for_url("**/relatives/**")
        expect(page.get_by_role("heading", name="Ananya Sharma")).to_be_visible(timeout=10000)
        page.get_by_role("button", name="Delete relative").click()
        page.get_by_role("button", name="Delete permanently").click()
        page.wait_for_url("**/relatives")
        expect(page.get_by_text("Ananya Sharma")).to_have_count(0)

        # 7. Verify mobile dashboard layout
        mobile_ctx = browser.new_context(viewport={"width": 390, "height": 844})
        mobile_page = mobile_ctx.new_page()
        mobile_page.goto(f"{BASE_URL}/auth", wait_until="networkidle")
        mobile_page.get_by_role("tab", name="Sign in").click()
        mobile_page.get_by_label("Email").fill(email)
        mobile_page.get_by_label("Password", exact=True).fill("StrongPass123!")
        mobile_page.get_by_role("button", name="Sign in to Aangan").click()
        mobile_page.wait_for_url(f"{BASE_URL}/")
        mobile_page.screenshot(path=str(SCREENSHOT_DIR / "08_dashboard_mobile.png"))
        mobile_ctx.close()

        browser.close()

    assert not console_errors, f"Unexpected page errors: {console_errors}"
    print("E2E PASSED: All critical user journeys verified with zero page errors!")


if __name__ == "__main__":
    main()
