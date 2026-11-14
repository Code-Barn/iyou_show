# iyou_show (show.iyou.me)

**Zero-Custody Video Channel Indexer & Multi-Source Plyr.js Satellite**  
**Specification Identifier:** `OMNI-CREATOR-SPEC-V1` (§2.3, §3, §4, §5.2)  
**Standard UI Specification:** `STANDARD_UI_SPECIFICATION.md` (v2.2.0)  
**Domain:** `show.iyou.me` | **Dev Port:** `8029` | **Accent Palette:** `rose` (`#F43F5E`)  
**Cookie Isolation:** `SESSION_COOKIE_NAME = "show_sessionid"`, `CSRF_COOKIE_NAME = "show_csrftoken"`

---

## 1. System Vision & Architecture

`iyou_show` is a distraction-free, zero-custody video channel indexer and multi-source web player in the omni_social ecosystem. It operates in strict compliance with the **Anti-Silo Paradigm** and **Zero-Custody Storage Invariant**:

- **Zero-Custody Storage:** Never stores raw video files or binary media in SQLite or PostgreSQL. Only cryptographic SHA-256 hashes, handles, content descriptors, and embed URLs are indexed.
- **Canonical `iyou_clar` Manifest Sync:** Ingests creator video channels using `CreatorPlatformLink` manifests (`GET <CLAR_BASE_URL>/api/v1/creators/by-handle/@<handle>/manifest.json`).
- **Plyr.js Multi-Source Engine:** Locally-vendored `plyr.min.js` and `plyr.min.css` (zero runtime CDN dependencies).
- **Blossom Failover Cascade:** Probes sovereign Blossom `BUD-01` mirrors first via client-side `HEAD` request. Plays direct HTML5 MP4/WebM with `[ ⚡ Sovereign Blossom Mirror ]` badge if available; automatically fails over to external embeds (YouTube, Odysee, Rumble, PeerTube) if unavailable.
- **Youth Ring-Fencing (`dep.bracket`):**
  - `U14`: Walled garden discovery strictly filtering `safety_tier="all_ages"`.
  - `U14_U18`: Safe discovery excluding explicit warnings + triggering `.dep-interstitial-guard` modal before navigating out to external platforms.
  - `ADULT`: Full unrestricted playback.
- **Zero Algorithmic Rabbit Holes:** No autoplay recommendation doom-loops, no behavioral ads, strictly creator-curated and chronological feeds.

---

## 2. Directory Layout

```
iyou_show/
├── apps/
│   └── core/
│       ├── admin.py
│       ├── apps.py
│       ├── auth_pkce.py         # Secretless PKCE OIDC ingress (https://iyou.me)
│       ├── clar_sync.py         # Canonical manifest sync & embed derivation
│       ├── context_processors.py
│       ├── guard.py             # dep.bracket youth ring-fencing
│       ├── migrations/
│       │   └── 0001_initial.py
│       ├── models.py            # CreatorChannel, VideoEntry (Zero-Custody)
│       ├── playback.py         # resolve_playback_source cascade resolver
│       ├── tests.py             # Full test suite covering all test vectors
│       ├── urls.py
│       └── views.py
├── config/
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── scripts/
│   └── generate_brand_assets.py
├── static/
│   ├── css/
│   │   ├── input.css
│   │   └── output.css           # Rule 7: Pre-compiled static Tailwind CSS
│   ├── img/                     # Rose-themed brand stamps, icons, favicons
│   ├── js/
│   │   └── sw.js                # Offline PWA service worker
│   ├── manifest.json            # PWA manifest
│   └── vendor/
│       └── plyr/                # Locally vendored Plyr.js engine
├── templates/
│   ├── base.html
│   ├── core/
│   │   ├── channel_detail.html
│   │   ├── channel_list.html
│   │   ├── sync.html
│   │   └── video_detail.html
│   └── includes/
│       ├── _ecosystem_bar.html  # Layer 0: Ecosystem navigation
│       ├── _footer.html         # Layer 3: Mascot Polly Pattern footer
│       ├── _interstitial_guard_modal.html
│       ├── _nav.html            # Layer 2: Ribbon ([ Channels ], [ + Sync ])
│       ├── _persona_enclave.html
│       └── _standard_header.html# Layer 1: SHOW badge + rose accent
├── package.json
├── pyproject.toml
└── tailwind.config.js
```

---

## 3. Development Commands

```bash
# Install dependencies
uv sync
npm install

# Build static Tailwind CSS (Rule 7: No runtime compilers)
npm run build:css

# Run migrations
.venv/bin/python manage.py migrate

# Run Conformance Test Suite (100% Passing)
.venv/bin/python manage.py test

# Check code formatting and linting
.venv/bin/ruff check .

# Start development server on port 8029
.venv/bin/python manage.py runserver 8029
```
