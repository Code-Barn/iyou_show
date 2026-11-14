import logging
import re
import uuid
from typing import Any
from urllib.parse import parse_qs, urlparse

import requests
from django.conf import settings
from django.utils import timezone

from apps.core.models import CreatorChannel, ExternalProvider, SafetyTier, VideoEntry

logger = logging.getLogger(__name__)


def derive_youtube_embed_url(url: str) -> str:
    """Extract YouTube video id and return standard embed URL."""
    try:
        parsed = urlparse(url)
        video_id = None
        if "youtube.com" in parsed.netloc:
            if parsed.path == "/watch":
                video_id = parse_qs(parsed.query).get("v", [None])[0]
            elif parsed.path.startswith("/embed/"):
                return url
            elif parsed.path.startswith("/v/"):
                parts = parsed.path.split("/")
                if len(parts) > 2:
                    video_id = parts[2]
        elif "youtu.be" in parsed.netloc:
            video_id = parsed.path.lstrip("/").split("?")[0]

        if video_id:
            return f"https://www.youtube.com/embed/{video_id}"
    except Exception as exc:
        logger.debug("Failed to derive YouTube embed for %s: %s", url, exc)
    return url


def derive_odysee_embed_url(url: str, metadata: dict[str, Any] | None = None) -> str:
    """Return Odysee iframe embed URL."""
    if metadata and metadata.get("embed_url"):
        return metadata["embed_url"]
    try:
        parsed = urlparse(url)
        if "odysee.com" in parsed.netloc:
            if "/$/embed/" in parsed.path:
                return url
            clean_path = parsed.path.lstrip("/")
            return f"https://odysee.com/$/embed/{clean_path}"
    except Exception as exc:
        logger.debug("Failed to derive Odysee embed for %s: %s", url, exc)
    return url


def derive_rumble_embed_url(url: str, metadata: dict[str, Any] | None = None) -> str:
    """Return Rumble embed URL."""
    if metadata and metadata.get("embed_url"):
        return metadata["embed_url"]
    return url


def extract_blossom_sha256(url: str, metadata: dict[str, Any] | None = None) -> str:
    """Extract 64-char SHA256 hex string from Blossom URL or metadata."""
    if metadata and metadata.get("sha256"):
        return metadata["sha256"]
    match = re.search(r"([0-9a-fA-F]{64})", url)
    if match:
        return match.group(1).lower()
    return ""


def parse_creator_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """Validate and parse CreatorPlatformLink JSON manifest per OMNI-CREATOR-SPEC-V1 §3.2."""
    creator_info = manifest.get("creator") or {}
    creator_id_raw = creator_info.get("id")
    if not creator_id_raw:
        raise ValueError("Manifest missing required creator.id")

    creator_id = uuid.UUID(str(creator_id_raw))
    raw_handle = str(creator_info.get("handle", "")).lstrip("@").strip()
    if not raw_handle:
        raw_handle = f"creator_{creator_id.hex[:8]}"

    display_name = (
        creator_info.get("canonical_name")
        or creator_info.get("name")
        or raw_handle
    )

    avatar_info = creator_info.get("avatar") or {}
    avatar_url = (
        avatar_info.get("fallback_url")
        or creator_info.get("avatar_url")
        or ""
    )

    safety_tier = creator_info.get("safety_tier")
    if safety_tier not in (SafetyTier.ALL_AGES, SafetyTier.TEEN_SAFE, SafetyTier.GENERAL):
        # Infer from tags if present
        taxonomy = creator_info.get("taxonomy") or {}
        consensus_tags = taxonomy.get("consensus_tags") or []
        if "all_ages" in consensus_tags or "child_safe" in consensus_tags:
            safety_tier = SafetyTier.ALL_AGES
        elif "teen_safe" in consensus_tags:
            safety_tier = SafetyTier.TEEN_SAFE
        else:
            safety_tier = SafetyTier.GENERAL

    return {
        "clar_creator_id": creator_id,
        "handle": raw_handle,
        "display_name": display_name,
        "did": creator_info.get("did") or "",
        "nostr_pubkey": creator_info.get("nostr_pubkey") or "",
        "avatar_url": avatar_url,
        "safety_tier": safety_tier,
        "platforms": manifest.get("platforms") or [],
        "curation": manifest.get("curation") or {},
    }


def sync_creator_channel_by_handle(
    handle: str,
    clar_base_url: str | None = None,
    timeout: float = 10.0,
) -> tuple[CreatorChannel, list[VideoEntry]]:
    """
    Fetch canonical manifest from iyou_clar and upsert channel and video entries.
    OMNI-CREATOR-SPEC-V1 §3, §4.2.
    """
    clean_handle = handle.lstrip("@").strip()
    base_url = (clar_base_url or getattr(settings, "CLAR_BASE_URL", "https://clar.iyou.me")).rstrip("/")

    url = f"{base_url}/api/v1/creators/by-handle/@{clean_handle}/manifest.json"
    headers = {
        "Accept": "application/json",
        "User-Agent": "iyou-show-satellite/1.0",
    }

    try:
        response = requests.get(url, headers=headers, timeout=timeout)
        if response.status_code == 404:
            alt_url = f"{base_url}/api/v1/creators/by-handle/{clean_handle}/manifest.json"
            response = requests.get(alt_url, headers=headers, timeout=timeout)
        response.raise_for_status()
        manifest_data = response.json()
    except Exception as exc:
        logger.error("Failed to fetch manifest from %s for @%s: %s", base_url, clean_handle, exc)
        raise

    return ingest_manifest_data(manifest_data)


def ingest_manifest_data(manifest: dict[str, Any]) -> tuple[CreatorChannel, list[VideoEntry]]:
    """Ingest a parsed manifest dictionary into the database."""
    parsed = parse_creator_manifest(manifest)

    channel, _ = CreatorChannel.objects.update_or_create(
        clar_creator_id=parsed["clar_creator_id"],
        defaults={
            "handle": parsed["handle"],
            "display_name": parsed["display_name"],
            "did": parsed["did"],
            "nostr_pubkey": parsed["nostr_pubkey"],
            "avatar_url": parsed["avatar_url"],
            "safety_tier": parsed["safety_tier"],
            "last_synced_at": timezone.now(),
        },
    )

    created_or_updated_videos: list[VideoEntry] = []

    # Check platforms for video entries
    platforms = parsed["platforms"]

    # Gather Blossom mirrors and external embeds
    blossom_platforms = [p for p in platforms if p.get("platform_slug") == "blossom_mirror"]
    video_platforms = [
        p
        for p in platforms
        if p.get("platform_slug") in ("youtube", "odysee", "rumble", "peertube")
        or (p.get("stream_type") == "video" and p.get("platform_slug") != "blossom_mirror")
    ]

    # If there is a combined entry or standalone entries
    primary_blossom = blossom_platforms[0] if blossom_platforms else None

    # Ingest individual video platforms
    for plat in video_platforms:
        slug = plat.get("platform_slug", "none")
        plat_url = plat.get("url", "")
        if not plat_url:
            continue

        meta = plat.get("metadata") or {}
        embed_url = ""
        provider = ExternalProvider.NONE

        if slug == "youtube":
            provider = ExternalProvider.YOUTUBE
            embed_url = derive_youtube_embed_url(plat_url)
        elif slug == "odysee":
            provider = ExternalProvider.ODYSEE
            embed_url = derive_odysee_embed_url(plat_url, meta)
        elif slug == "rumble":
            provider = ExternalProvider.RUMBLE
            embed_url = derive_rumble_embed_url(plat_url, meta)
        elif slug == "peertube":
            provider = ExternalProvider.PEERTUBE
            embed_url = meta.get("embed_url", plat_url)

        title = meta.get("title") or f"{channel.display_name} on {slug.capitalize()}"
        description = meta.get("description", "")
        thumbnail_url = meta.get("thumbnail_url", "")
        duration = int(meta.get("duration_seconds", 0) or 0)

        blossom_url = None
        blossom_sha256 = None
        if primary_blossom:
            blossom_url = primary_blossom.get("url")
            b_meta = primary_blossom.get("metadata") or {}
            blossom_sha256 = extract_blossom_sha256(blossom_url or "", b_meta)

        video_entry, _ = VideoEntry.objects.update_or_create(
            channel=channel,
            external_url=plat_url,
            defaults={
                "title": title,
                "description": description,
                "thumbnail_url": thumbnail_url,
                "duration_seconds": duration,
                "external_provider": provider,
                "external_embed_url": embed_url,
                "blossom_url": blossom_url,
                "blossom_sha256": blossom_sha256,
                "safety_tier": channel.safety_tier,
            },
        )
        created_or_updated_videos.append(video_entry)

    # If we have blossom mirrors with no external mirror matching
    if blossom_platforms and not created_or_updated_videos:
        for b in blossom_platforms:
            b_url = b.get("url", "")
            if not b_url:
                continue
            b_meta = b.get("metadata") or {}
            sha = extract_blossom_sha256(b_url, b_meta)
            duration = int(b_meta.get("duration_seconds", 0) or 0)
            title = b_meta.get("title") or f"{channel.display_name} Sovereign Stream"

            video_entry, _ = VideoEntry.objects.update_or_create(
                channel=channel,
                blossom_url=b_url,
                defaults={
                    "title": title,
                    "description": b_meta.get("description", ""),
                    "blossom_sha256": sha,
                    "duration_seconds": duration,
                    "external_provider": ExternalProvider.NONE,
                    "safety_tier": channel.safety_tier,
                },
            )
            created_or_updated_videos.append(video_entry)

    return channel, created_or_updated_videos
