# iyou_show Developer Guide

**Document Identifier:** `SHOW-DEV-GUIDE-V1`  
**Application Slug:** `show` | **Domain:** `show.iyou.me` | **Dev Port:** `8029`  
**Palette:** `rose` (`#F43F5E`) | **Cookie Space:** `show_sessionid`, `show_csrftoken`  
**Normative Specifications:** `OMNI-CREATOR-SPEC-V1` (§2.3, §3, §4, §5.2, §6) & `STANDARD_UI_SPECIFICATION.md` (v2.2.0)  

---

## 1. System Architecture & Ecosystem Role

### 1.1 The Anti-Silo Paradigm & Creator Ecosystem Topology

In the traditional Web2 creator ecosystem, content platforms force creators into siloed custody: raw video payloads are trapped behind proprietary ingestion pipelines, metadata is held hostage, and algorithmic recommendation loops dictate creator discoverability.

`iyou_show` implements the sovereign video indexer tier of `OMNI-CREATOR-SPEC-V1`, operating in tight orchestration with sibling creator satellites:

```
                                  ┌─────────────────────────────┐
                                  │           iyou_idp          │
                                  │ (Root Sovereign Auth & DIDs)│
                                  └──────────────┬──────────────┘
                                                 │ PKCE OIDC (S256)
                                                 ▼
┌────────────────────────┐        ┌─────────────────────────────┐        ┌────────────────────────┐
│       iyou_clar        │        │          iyou_show          │        │       iyou_muse        │
│ (Attestation Authority)│ ─────► │   (Video Channel Indexer)   │ ◄────► │  (Visual Art Museum)   │
│ CreatorPlatformLink    │  HTTP  │   Zero-Custody Plyr Cascade │  Mesh  │  Kind 1063 Exhibitions │
└────────────────────────┘  JSON  └──────────────┬──────────────┘        └────────────────────────┘
                                                 │
                                                 ▼
                                  ┌─────────────────────────────┐
                                  │      Blossom BUD-01 CDNs    │
                                  │  (Content-Addressed Blobs)  │
                                  └─────────────────────────────┘
```

- **`iyou_clar` (`clar.iyou.me`, Port 8004):** The authority ledger for creator identities, platform link attestations, and consensus taxonomies. It publishes canonical `CreatorPlatformLink` JSON manifests (`/api/v1/creators/by-handle/@<handle>/manifest.json`).
- **`iyou_show` (`show.iyou.me`, Port 8029):** The distraction-free, zero-custody video channel indexer. It parses creator manifests, organizes chronological video catalogs, and provides a multi-source `Plyr.js` player stage with Blossom mirror failover.
- **`iyou_muse` (`muse.iyou.me`, Port 8028):** Visual and multimedia artifact exhibition tier for finished visual art, photography, animation, and choreographic showcases.
- **`iyou_hear` (`hear.iyou.me`):** Sovereign audio and V4V podcast streaming tier.

### 1.2 Secretless PKCE (`S256`) OIDC Ingress (`apps/core/auth_pkce.py`)

`iyou_show` implements confidential client-free, zero-shared-secret OIDC ingress targeting `https://iyou.me` (or `IDP_BASE_PUBLIC_URL`):

1. **Authorization Request (`PKCEOIDCAuthenticationRequestView`):**
   - Generates a high-entropy cryptographically secure random `code_verifier` (43–128 characters from `[A-Z, a-z, 0-9, -, ., _, ~]`).
   - Computes `code_challenge = BASE64URL-ENCODE(SHA256(ASCII(code_verifier)))` (`code_challenge_method = "S256"`).
   - Generates a cryptographically random `state` and stores both in signed session cookies (`show_sessionid`).
   - Redirects to `https://iyou.me/openid/authorize/?response_type=code&client_id=iyou-show-satellite-client&scope=openid+profile+email&code_challenge=<challenge>&code_challenge_method=S256&state=<state>`.

2. **Authorization Callback (`PKCEOIDCAuthenticationCallbackView`):**
   - Validates the callback `state` against session storage to defeat CSRF.
   - Exchanges `code` and the saved `code_verifier` at `https://iyou.me/openid/token/`.
   - Validates the cryptographic RS256 signature of the ID token against `https://iyou.me/openid/jwks/`.
   - Extracts the `sub` claim (canonical decentralized identifier, e.g. `did:key:z6M...`).
   - Maps the DID to a local Django `User` model using `username = sub[:150]`.
   - Extracts and persists claims (such as `dep.bracket`) into the local user session.

---

## 2. Zero-Custody Relational Schema (`apps/core/models.py`)

`iyou_show` never stores binary video payloads in SQLite or PostgreSQL. The database schema stores strictly cryptographic metadata, handles, and URLs.

```
┌──────────────────────────────────────────┐
│              CreatorChannel              │
├──────────────────────────────────────────┤
│ id: UUID (PK)                            │
│ clar_creator_id: UUID (Unique, Indexed)  │
│ handle: SlugField(64) (Unique, Indexed)  │
│ display_name: CharField(128)             │
│ did: CharField(255)                      │
│ nostr_pubkey: CharField(64)              │
│ avatar_url: URLField(1024)               │
│ safety_tier: CharField(32) (Indexed)     │
│ last_synced_at: DateTimeField (Null)     │
│ created_at: DateTimeField                │
└────────────────────┬─────────────────────┘
                     │ 1
                     │
                     │ N
┌────────────────────▼─────────────────────┐
│                VideoEntry                │
├──────────────────────────────────────────┤
│ id: UUID (PK)                            │
│ channel_id: FK(CreatorChannel, CASCADE)  │
│ title: CharField(255)                    │
│ description: TextField                   │
│ blossom_sha256: CharField(64) (Indexed)  │
│ blossom_url: URLField(1024) (Null)       │
│ external_provider: CharField(32)(Indexed)│
│ external_url: URLField(1024)             │
│ external_embed_url: URLField(1024)       │
│ thumbnail_url: URLField(1024)            │
│ duration_seconds: PositiveIntegerField   │
│ safety_tier: CharField(32) (Indexed)     │
│ published_at: DateTimeField (Indexed)    │
└──────────────────────────────────────────┘
```

### 2.1 Model Specification

#### `CreatorChannel`
- `id`: Internal UUID primary key.
- `clar_creator_id`: The canonical UUID issued by `iyou_clar`.
- `handle`: Unique URL-safe handle (e.g. `dev-lemons`, `elena_dance`).
- `display_name`: Human-readable creator name.
- `did`: Cryptographic Decentralized Identifier (`did:key:...` or `did:web:...`).
- `nostr_pubkey`: Hexadecimal 32-byte Nostr public key (`npub...` underlying pubkey).
- `avatar_url`: Remote avatar image URL or Blossom content-addressed avatar URL.
- `safety_tier`: Content safety classification: `all_ages` (child safe), `teen_safe`, or `general` (adult/general).
- `last_synced_at`: Timestamp of the most recent manifest ingestion from `iyou_clar`.

#### `VideoEntry`
- `id`: UUID primary key.
- `channel`: Foreign key link to `CreatorChannel`.
- `title`: Video episode title.
- `description`: Show notes, synopsis, or attribution text.
- `blossom_sha256`: Cryptographic 64-character SHA-256 hash identifying the video blob on Blossom `BUD-01` servers.
- `blossom_url`: Direct download or streaming URL on a Blossom server (e.g. `https://blossom.iyou.me/download/<sha256>`).
- `external_provider`: Provider choice: `youtube`, `odysee`, `rumble`, `peertube`, or `none`.
- `external_url`: Original platform watch URL.
- `external_embed_url`: Normalized iframe/embed URL for `Plyr.js` or standard sandboxed iframes.
- `thumbnail_url`: Poster frame image URL.
- `duration_seconds`: Video duration in seconds.
- `safety_tier`: Safety classification matching or overriding the channel's tier.
- `published_at`: Publication timestamp used for strict reverse-chronological ordering.

---

## 3. Multi-Source `Plyr.js` Player & Blossom Failover Cascade

### 3.1 The Failover Cascade Resolver (`apps/core/playback.py`)

`iyou_show` implements `resolve_playback_source(record, blossom_probe_success)` in strict compliance with `OMNI-CREATOR-SPEC-V1` §6.2 (Test Vector 2):

```python
def resolve_playback_source(record: Any, blossom_probe_success: bool) -> dict[str, Any]:
    # 1. VideoEntry model instance resolution
    blossom_url = getattr(record, "blossom_url", None)
    if blossom_probe_success and blossom_url:
        return {
            "type": "video/mp4",
            "src": blossom_url,
            "provider": "html5",
            "badge": "⚡ Sovereign Blossom Mirror",
        }

    provider = getattr(record, "external_provider", "none") or "none"
    embed_url = getattr(record, "external_embed_url", None) or getattr(record, "external_url", "")
    return {
        "type": "embed" if provider != "none" else "none",
        "src": embed_url,
        "provider": provider,
    }
```

### 3.2 Client-Side Probe Execution (`templates/core/video_detail.html`)

When a user loads a video detail page:

1. **Non-Blocking Probe:** If `video.blossom_url` is present, the client browser initiates a lightweight `HEAD` request with a 2500ms timeout:
   ```javascript
   const probeController = new AbortController();
   const probeTimeout = setTimeout(() => probeController.abort(), 2500);

   fetch(blossomUrl, { method: 'HEAD', mode: 'no-cors', signal: probeController.signal })
     .then(() => {
       clearTimeout(probeTimeout);
       renderBlossomBadge(true); // "⚡ Sovereign Blossom Mirror" (pulsing rose dot)
       activePlayer = new Plyr('#show-plyr-player', plyrOptions);
     })
     .catch(err => {
       clearTimeout(probeTimeout);
       console.warn('Blossom mirror probe failed, triggering cascade failover:', err);
       failoverToExternalEmbed(); // "⚠️ Blossom Mirror Offline — Playing YOUTUBE Fallback"
     });
   ```

2. **Zero CDN Dependencies:** `plyr.min.js`, `plyr.min.css`, and `plyr.svg` are vendored locally in `static/vendor/plyr/`. No scripts are loaded from third-party CDNs.

---

## 4. `iyou_clar` Manifest Ingestion & Video Curation (`apps/core/clar_sync.py`)

### 4.1 Ingestion Pipeline

`iyou_show` consumes canonical `CreatorPlatformLink` manifests conforming to `OMNI-CREATOR-SPEC-V1` §3.2:

```bash
GET <CLAR_BASE_URL>/api/v1/creators/by-handle/@<handle>/manifest.json
```

1. **Extraction & Validation (`parse_creator_manifest`):**
   - Validates `creator.id`, `creator.handle`, `creator.canonical_name`, `creator.did`, `creator.nostr_pubkey`, and avatar URLs.
   - Extracts platform records (`blossom_mirror`, `youtube`, `odysee`, `rumble`, `peertube`).
   - Normalizes embed URLs via `derive_youtube_embed_url()`, `derive_odysee_embed_url()`, and `derive_rumble_embed_url()`.
   - Extracts 64-character Blossom SHA-256 hashes via `extract_blossom_sha256()`.

2. **Upsert Operations (`ingest_manifest_data`):**
   - Calls `CreatorChannel.objects.update_or_create()` on `clar_creator_id`.
   - Iterates through video platforms and creates/updates `VideoEntry` items.
   - Associates the primary Blossom mirror with external video embeds to enable instant multi-source failover cascades.

### 4.2 Interactive Video Attachment (`attach_video_to_channel`)

Curators can paste arbitrary video links onto any synced channel via `/sync/`, the Layer 2 modal (`_sync_modal.html`), or the JSON API:

```python
video = attach_video_to_channel(
    channel=channel,
    video_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    blossom_url="https://blossom.iyou.me/download/<sha256>",
    title="Sovereign Episode 1",
    safety_tier="all_ages",
)
```

### 4.3 Idempotent Demo Seeder (`seed_demo_channels`)

To instantly populate a local development instance with playable content:

```bash
uv run python manage.py seed_demo_channels
```

This command idempotently provisions three channels with playable video entries (both Blossom mirror + YouTube/Odysee fallbacks):
- `@dev-lemons` (Dev Lemons)
- `@oopsyseason` (Oopsy Season)
- `@elena_dance` (Elena Rostova — canonical `OMNI-CREATOR-SPEC-V1` §6 test vector)

---

## 5. Inherited `dep.bracket` Youth Ring-Fencing (`apps/core/guard.py`)

`iyou_show` implements strict youth ring-fencing based on cryptographic claims issued during authentication (`OMNI-CREATOR-SPEC-V1` §4.1 & §6.4).

### 5.1 Bracket Enforcement Matrix

| Bracket | Description | QuerySet Filtering | External Platform Interstitial |
|:---|:---|:---|:---|
| **`U14`** | Under 14 (Walled Garden) | Strictly `safety_tier = "all_ages"`. Non-compliant raises `Http404`. | Blocked / Stripped |
| **`U14_U18`** | Teens (14 to 18) | `safety_tier__in = ["all_ages", "teen_safe"]`. | Requires `.dep-interstitial-guard` modal |
| **`ADULT`** | Full Adult Access | No safety tier filter applied. | Direct navigation |

### 5.2 Interstitial Guard Modal (`_interstitial_guard_modal.html`)

For `U14_U18` sessions, any link pointing to an external third-party domain (e.g. YouTube or Odysee) receives the `.dep-interstitial-guard` CSS class. When clicked, client-side JavaScript intercepts navigation and displays a warning dialog detailing external identity tracking and uncurated algorithms, requiring explicit confirmation before navigating away from the mesh.

---

## 6. HTTP Endpoint Inventory, Environment Variables & Brand Assets

### 6.1 Route Inventory

| Route | HTTP Method | View Class / Handler | Purpose |
|:---|:---|:---|:---|
| `/` | `GET` | `ChannelListView` | Catalog of sovereign creator channels and videos |
| `/channels/` | `GET` | `ChannelListView` | Alias to index view |
| `/@<slug:handle>/` | `GET` | `ChannelDetailView` | Creator channel catalog and video list |
| `/channel/@<slug:handle>/` | `GET` | `ChannelDetailView` | Handle alias |
| `/channel/<slug:handle>/` | `GET` | `ChannelDetailView` | Handle alias |
| `/v/<uuid:video_id>/` | `GET` | `VideoDetailView` | Video player stage with Plyr.js cascade |
| `/sync/` | `GET`, `POST` | `SyncView` | Web UI for manifest sync & video curation |
| `/api/v1/sync/` | `POST` | `SyncApiView` | JSON API endpoint to sync manifests and attach videos |
| `/api/v1/videos/<uuid:video_id>/resolve/` | `GET` | `PlaybackResolveApiView` | JSON contract for cascade resolution (§6.2) |
| `/oidc/authenticate/` | `GET` | `PKCEOIDCAuthenticationRequestView` | OIDC PKCE authorization initialization |
| `/oidc/callback/` | `GET` | `PKCEOIDCAuthenticationCallbackView` | OIDC authorization code and token exchange |
| `/oidc/logout/` | `GET`, `POST` | `PKCEOIDCLogoutView` | Satellite session cleanup |
| `/manifest.json` | `GET` | `pwa_manifest_view` | PWA manifest served as `application/manifest+json` |
| `/sw.js` | `GET` | `pwa_service_worker_view` | Service worker served with `Service-Worker-Allowed: /` |
| `/admin/` | `GET`, `POST` | `admin.site.urls` | Django administrative interface |

### 6.2 Environment Variables

| Variable | Type | Default | Description |
|:---|:---|:---|:---|
| `DJANGO_DEBUG` | bool | `True` in local dev | Django debug mode flag |
| `DJANGO_SECRET_KEY` | str | *(Insecure dev key)* | Cryptographic signing secret |
| `DJANGO_ALLOWED_HOSTS` | list | `127.0.0.1,localhost,show.iyou.me,...` | Allowed host headers |
| `SHOW_BASE_DOMAIN` | str | `show.iyou.me` | Production canonical domain |
| `SHOW_DEV_PORT` | int | `8029` | Local mesh loopback port |
| `SESSION_COOKIE_NAME` | str | `show_sessionid` | Satellite-isolated session cookie |
| `CSRF_COOKIE_NAME` | str | `show_csrftoken` | Satellite-isolated CSRF cookie |
| `CLAR_BASE_URL` | str | `http://127.0.0.1:8004` (Debug) / `https://clar.iyou.me` | Canonical `iyou_clar` authority endpoint |
| `IDP_BASE_PUBLIC_URL` | str | `https://iyou.me` | Root identity provider public base URL |
| `OIDC_RP_CLIENT_ID` | str | `iyou-show-satellite-client` | PKCE OIDC relying party client identifier |
| `DATABASE_URL` | str | `sqlite:///db.sqlite3` | Database connection URL |

### 6.3 Dual Theme-Reactive Brand Assets

In compliance with `BRAND_ASSET_STANDARDIZATION_SPEC.md`, `iyou_show` implements pure-CSS theme-reactive Cancer crab logos across Layer 1 and Layer 3:

```html
<!-- Layer 1 Header Brand Lockup -->
<img src="{% static 'img/logo_square_light.png' %}" class="block dark:hidden ...">
<img src="{% static 'img/logo_square_dark.png' %}"  class="hidden dark:block ...">

<!-- Layer 3 Mascot Footer (Polly Pattern) -->
<img src="{% static 'img/logo_square_light.png' %}" class="block dark:hidden ...">
<img src="{% static 'img/logo_square_dark.png' %}"  class="hidden dark:block ...">
```

#### Asset Inventory
- `docs/assets/show_logo_light_source.jpeg`: 2048×2048 master light-mode Cancer crab on pure white.
- `docs/assets/show_logo_dark_source.jpeg`: 2048×2048 master dark-mode Cancer crab on cosmic dark.
- `static/img/logo_square_light.png`: 512×512 PNG light-mode mark.
- `static/img/logo_square_dark.png`: 512×512 PNG dark-mode mark.
- `static/img/logo_square.png`: 512×512 PNG master fallback.
- `static/img/logo_square_sm.png`: 128×128 PNG compact mark.
- `static/img/icon-192.png` & `static/img/icon-512.png`: PWA launcher and maskable icons.
- `static/img/favicon.ico`: Multi-resolution favicon containing `16×16`, `32×32`, and `48×48` frames.
