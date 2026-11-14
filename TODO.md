# iyou_show Milestone & Roadmap Tracker

**Repository:** `iyou_show` (`show.iyou.me`)  
**Specification Reference:** `OMNI-CREATOR-SPEC-V1`  

---

## Completed Milestones

- [x] **Phase 1: Greenfield Scaffolding, Zero-Custody Models, Plyr.js Failover & dep.bracket Guards**
  - [x] Configure `pyproject.toml` dependencies (`django`, `whitenoise[brotli]`, `pillow`, `ruff`, `requests`, `mozilla-django-oidc`).
  - [x] Wire secretless PKCE (`S256`) OIDC authentication targeting `https://iyou.me` (`iyou-show-satellite-client`).
  - [x] Isolate satellite session and CSRF cookies (`show_sessionid`, `show_csrftoken`).
  - [x] Create zero-custody data models (`CreatorChannel`, `VideoEntry`) storing only cryptographic hashes, descriptors, and embed URLs per `OMNI-CREATOR-SPEC-V1` §4.2.
  - [x] Implement multi-source Plyr.js player with client-side Blossom `BUD-01` `HEAD` probe failover cascade (`apps/core/playback.py`, `resolve_playback_source`).
  - [x] Enforce inherited `dep.bracket` youth ring-fencing (`U14`, `U14_U18`, `ADULT`) and `.dep-interstitial-guard` modal.
  - [x] Implement 4-layer UI with pre-compiled static Tailwind CSS (Rule 7) and offline PWA service worker.

- [x] **Phase 2: Interactive iyou_clar Manifest Sync Modal, Video Attachment & Demo Seeder**
  - [x] Configure environment-aware `CLAR_BASE_URL` defaulting to `http://127.0.0.1:8004` when `DEBUG=True` and `https://clar.iyou.me` when `DEBUG=False`.
  - [x] Build `/sync/` view and Layer 2 `_sync_modal.html` for instant channel manifest ingestion and video curation.
  - [x] Implement `attach_video_to_channel()` supporting YouTube, Odysee, Rumble, PeerTube, and Blossom direct `.mp4` URLs.
  - [x] Create idempotent `seed_demo_channels` management command provisioning `@dev-lemons`, `@oopsyseason`, and `@elena_dance` with dual Blossom mirror + YouTube/Odysee fallbacks.
  - [x] Expand conformance test suite to 24 tests with 100% pass rate.

- [x] **Phase 3: Dual Light/Dark Cancer Crab Brand Assets, Polly Footer & PWA Suite**
  - [x] Archive 2048×2048 light and dark Cancer crab source images into `docs/assets/show_logo_light_source.jpeg` and `docs/assets/show_logo_dark_source.jpeg`.
  - [x] Generate standardized asset suite via Pillow (`logo_square_light.png`, `logo_square_dark.png`, `logo_square.png`, `logo_square_sm.png`, `icon-192.png`, `icon-512.png`, `favicon.ico`).
  - [x] Wire pure-CSS theme-reactive logos (`block dark:hidden` / `hidden dark:block`) into Layer 1 standard header (`_standard_header.html`).
  - [x] Wire centered dual theme-reactive Cancer crab crest into Layer 3 Polly Pattern footer (`_footer.html`).
  - [x] Recompile static Tailwind CSS and verify all PWA manifest endpoints.

---

## Upcoming Roadmap

- [ ] **Phase 4: Automated YouTube/Odysee/PeerTube RSS & Atom Channel Feed Poller**
  - [ ] Implement asynchronous or cron-scheduled RSS/Atom feed parser for registered external channels.
  - [ ] Auto-discover newly published episodes without requiring manual re-syncing from `iyou_clar`.
  - [ ] Support WebSub (PubSubHubbub) real-time webhook subscriptions for instant video indexing.

- [ ] **Phase 5: Nostr Kind 1063 Video Relay Ingestion & NIP-50 Search**
  - [ ] Connect to sovereign Nostr relays (`ws://127.0.0.1:9003`, `wss://relay.damus.io`, `wss://nos.lol`) to subscribe to Kind 1063 (File Header / Blossom Video) events.
  - [ ] Implement NIP-50 full-text search across video descriptions, consensus tags, and creator handles.
  - [ ] Enable NIP-57 Zap split payments directly from the video player stage to creator `nostr_pubkey` addresses.

- [ ] **Phase 6: Series/Playlist Grouping & k3s_vm Helm Deployment**
  - [ ] Implement `VideoSeries` / `Playlist` model groupings for multi-part sovereign courses and episodic shows.
  - [ ] Author Kubernetes Helm chart (`charts/iyou-show`) for sovereign cluster deployment onto `k3s_vm`.
  - [ ] Configure zero-downtime rolling upgrades with WhiteNoise brotli pre-compression.
