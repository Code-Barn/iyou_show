# iyou_show (show.iyou.me)

**Zero-Custody Video Channel Indexer & Multi-Source Plyr.js Satellite**  
**Specification Identifier:** `OMNI-CREATOR-SPEC-V1` (§2.3, §3, §4, §5.2, §6)  
**Standard UI Specification:** `STANDARD_UI_SPECIFICATION.md` (v2.2.0)  
**Domain:** `show.iyou.me` | **Dev Port:** `8029` | **Accent Palette:** `rose` (`#F43F5E`)  
**Cookie Isolation:** `SESSION_COOKIE_NAME = "show_sessionid"`, `CSRF_COOKIE_NAME = "show_csrftoken"`  
**Developer Manual:** [`docs/SHOW_DEVELOPER_GUIDE.md`](docs/SHOW_DEVELOPER_GUIDE.md) | **Agent Contract:** [`AGENT.md`](AGENT.md)  

---

## 1. System Vision & Architecture

`iyou_show` is a distraction-free, zero-custody video channel indexer and multi-source web player in the Omni-Social sovereign mesh. Operating in strict compliance with the **Anti-Silo Paradigm** and the **Zero-Custody Storage Invariant**, `iyou_show` indexes creator channels across decentralized Blossom mirrors and external video platforms without storing raw video binaries or introducing transcoding overhead:

- **Zero-Custody Storage:** Never stores raw video files or binary media payloads in SQLite or PostgreSQL. Indexes only cryptographic Blossom `BUD-01` SHA-256 hashes, handles, content descriptors, and external embed URLs.
- **Canonical `iyou_clar` Manifest Sync:** Ingests creator channels directly from `iyou_clar` (`GET <CLAR_BASE_URL>/api/v1/creators/by-handle/@<handle>/manifest.json`) via `/sync/`, the interactive `[ ⚡ + Sync from clar ]` modal, or the REST API.
- **Direct Video Curation:** Curators can paste arbitrary video URLs (YouTube, Odysee, Rumble, PeerTube, or Blossom direct `.mp4` URLs) directly onto any synced channel.
- **Plyr.js Multi-Source Engine:** Locally vendored `plyr.min.js`, `plyr.min.css`, and `plyr.svg` (zero runtime CDN dependencies).
- **Blossom Failover Cascade:** Probes sovereign Blossom `BUD-01` mirrors first via client-side `HEAD` request. Streams direct HTML5 MP4 with `[ ⚡ Sovereign Blossom Mirror ]` badge if available; automatically fails over to external embeds (YouTube, Odysee, Rumble, PeerTube) if unavailable.
- **Youth Ring-Fencing (`dep.bracket`):**
  - `U14`: Walled garden discovery strictly filtering `safety_tier="all_ages"`.
  - `U14_U18`: Safe discovery excluding explicit content + triggering `.dep-interstitial-guard` modal before navigating out to external platforms.
  - `ADULT`: Full unrestricted playback.
- **Dual Theme-Reactive Brand Assets:** Pure-CSS theme-reactive Cancer crab logos in Layer 1 header and Layer 3 Polly Pattern footer (`logo_square_light.png` on light surfaces, `logo_square_dark.png` on dark surfaces).

---

## 2. Quickstart & Local Development

```bash
# 1. Install dependencies
uv sync
npm install

# 2. Build static Tailwind CSS (Rule 7: Pre-compiled static CSS)
npm run build:css

# 3. Apply migrations
uv run python manage.py migrate

# 4. Seed demo channels & playable video entries (idempotent)
uv run python manage.py seed_demo_channels

# 5. Run Conformance Test Suite (24/24 passing)
uv run python manage.py test

# 6. Start development server on port 8029
uv run python manage.py runserver 127.0.0.1:8029
```

Open [http://127.0.0.1:8029](http://127.0.0.1:8029) in your browser.

---

## 3. Directory Layout

```
iyou_show/
├── AGENT.md                             # AI & engineer operational contract
├── README.md                            # Overview & quickstart
├── TODO.md                              # Milestone & feature roadmap
├── apps/
│   └── core/
│       ├── admin.py                     # Django admin interface
│       ├── auth_pkce.py                 # Secretless PKCE (S256) OIDC auth
│       ├── clar_sync.py                 # Canonical manifest sync & embed derivation
│       ├── context_processors.py        # Ecosystem context processor (show_context)
│       ├── guard.py                     # dep.bracket youth ring-fencing
│       ├── management/commands/
│       │   └── seed_demo_channels.py    # Idempotent demo seeder
│       ├── models.py                    # CreatorChannel & VideoEntry (Zero-Custody)
│       ├── playback.py                  # resolve_playback_source cascade resolver
│       ├── tests.py                     # 24 conformance & integration unit tests
│       ├── urls.py                      # Core route declarations
│       └── views.py                     # Channel, video, sync, and API views
├── config/
│   ├── settings.py                      # Django configuration & ecosystem invariants
│   └── urls.py                          # Root URL configuration
├── docs/
│   ├── SHOW_DEVELOPER_GUIDE.md          # Comprehensive developer documentation
│   └── assets/                          # Canonical source masters (Cancer crab light/dark)
├── scripts/
│   └── generate_brand_assets.py         # Pillow brand asset generator
├── static/
│   ├── css/output.css                   # Pre-compiled static Tailwind CSS (Rule 7)
│   ├── img/                             # Dual Cancer crab logos, favicons, PWA icons
│   └── vendor/plyr/                     # Locally vendored Plyr.js engine
└── templates/                           # 4-layer UI templates & modal partials
```

For complete technical documentation, architectural specifications, database schemas, and API contracts, see [`docs/SHOW_DEVELOPER_GUIDE.md`](docs/SHOW_DEVELOPER_GUIDE.md).
