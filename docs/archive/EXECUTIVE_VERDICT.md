> **Archived document (historical snapshot).** Superseded by [AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md](../../AANGAN_PUBLIC_HACKATHON_RELEASE_REPORT.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Executive Verdict (Investor & Founder Lens)

**Date:** 2026-12-25
**Target Evaluated:** `https://dragyo7-aangan.vercel.app` (`a3234cb`)
**Tone:** Unfiltered, critical, investment-grade.

---

## Overall Verdict: **Promising Wedge, Not Yet a Fundable Business Without Fixing Retention & Onboarding**

Aangan is **dramatically better engineered and more trustworthy** than a typical hackathon project: live multilingual Sarvam AI passed 6/6 hostile safety probes, security boundaries held tight under active attack, and the zero-login Elder Voice Link is genuinely heartwarming.

**However, engineering cleanliness does NOT equal Product-Market Fit.** Right now Aangan suffers from **five adoption blockers** that would kill a public launch if you started spending marketing money tomorrow:
1. **No external reminder trigger** (email/push/WhatsApp) → weekly users forget the app exists.
2. **Slow cross-region latency (`2.8s–8.5s`) + uncached LLM calls on every prep-card reload** → breaks the "20-second effortless note" promise.
3. **Auth/signup fragility** (`HTTP 429` email rate limit on hosted Supabase + bounce warning + no `"Forgot password?"` + no Google OAuth).
4. **Missing trust & conversion basics** (no Privacy Policy/Terms, no product preview before signup, jargon-heavy hero, mobile `Sign in` buried at `y=623`, `dashboard_mobile_overflowX: true`).
5. **No shared sibling/caregiver loop yet** (the clearest reason a family pays repeatedly instead of using free WhatsApp + Calendar).

---

## The Seven Brutal Questions

### 1. What is genuinely differentiated?
**The closed, ethical, multilingual family loop** — specifically the combination of **(a) human-approved memories traced to source notes** (`sarvam-105b` preserving Marathi negation & stripping OTPs/injections) + **(b) zero-login, large-text, voice-enabled Elder Links** (`bulbul:v4-flash`) that open straight from WhatsApp with zero app install. Neither Dex, Monica, Cozi, Storyworth, nor Khyaal combines those two seamlessly for Indian households.

### 2. What is the strongest customer segment?
**Adult children (26–42) living in another city or country from aging parents (58–80+)** — specifically **co-caregiver siblings** (32–55) once shared circles launch. They feel the context loss most acutely *and* have the purchasing power to pay ₹149/mo ($6/mo) for calm peace of mind.

### 3. What would make people return?
**Not** the family tree. People return for:
1. A **well-timed Sunday email/push reminder** with 1–2 lines of real context (*"Ask Dadi about physiotherapy walks"*).
2. The **emotional reward** of an elder tapping *"Please call me"* or *"I am doing well"* on a voice greeting link.
3. **Co-caregiver continuity** (seeing a sibling's post-call update before you dial home).

### 4. What would make people pay?
**Nobody will pay just for a family tree or reminders.** People will pay **₹1,199/yr ($49/yr)** for:
- Effortless **multilingual voice capture** (60+ clips/mo)
- **Unlimited zero-login Bulbul voice greetings**
- **Shared private sibling/spouse circle**
- **Annual printable PDF / keepsake memory book**

Unit economics are remarkably attractive: verified Sarvam AI cost is only **~₹4.40/mo (~$0.05/mo) per active family** *once starter & TTS caching are added* — leaving **~75–85% contribution margin**.

### 5. What currently prevents adoption?
- **Inertia vs. WhatsApp + Calendar** (₹0, already installed).
- **Hosted Supabase email rate limit (`429`) & missing `"Forgot password?"`**.
- **No external notification channel** (in-app reminders don't reach busy adults).
- **`2.8s–8.5s` latency** (`iad1` ↔ `ap-south-1` + uncached prep-card LLM calls).
- **Cold landing page with zero preview, jargon, and no Privacy Policy/Terms.**
- **North-Indian / Hindi-only kinship terms** (plus heteronormative marriage label bug on `("U","B","S")` & `("B","S")`).
- **Zero physical Android testing completed yet.**

### 6. What should we build next? *(In strict order)*
1. **Local Supabase + Mailpit** for all routine auth testing (in progress right now!) + custom SMTP before launch.
2. **Fix `"Forgot password?"`, `terminology.py` same-sex spouse bug, broken elder-link copy, and `390px` dashboard overflow.**
3. **Move Vercel functions to `bom1` (Mumbai) + cache `prep-card` starters & Elder TTS audio.**
4. **Separate marketing `/` (with live interactive preview + Privacy/Terms) from `/auth`.**
5. **Opt-in Email / Web Push reminder digest** *(highest-ROI retention unlock)*.
6. **Recruit 25 real Indian families (15 metro + 10 NRI) for a 30-day concierge test** — *do not write billing or Rust code until ≥10 families are still active in Week 4!*

### 7. What should we absolutely NOT build?
- **NO Rust migration** (FastAPI is nowhere near the bottleneck — network region & LLM caching are!).
- **NO in-app calling, video, or group chat** (WhatsApp already owns it).
- **NO public social feed, leaderboards, or guilt streaks** (kills the entire brand promise).
- **NO AI persona pretending to be a relative / voice cloning** (ethically reckless, trust-destroying).
- **NO heavy genealogy/DNA archive** (FamilySearch is free and funded forever).
- **NO clinical SOS/medical diagnosis platform** (liability & ops trap — Emoha/Anvayaa own physical care).
- **NO paid ads** until W4 retention, Privacy Policy, custom SMTP, and `bom1` speed are verified.

---

## Go / No-Go Investment Recommendation
- **As a Founder:** **GO — run the 30-day, 25-family concierge experiment** right after completing Days 1–30 blockers (est. ~2–3 weeks of focused product work, <₹5,000 cash outlay).
- **As a Seed Investor:** **WATCH — too early to fund.** Come back with **(1) W4 retention ≥40% across 25+ non-friend families, (2) Elder Link unassisted open/reply rate ≥70%, and (3) ≥10% paid intent at ₹1,199/yr.**
