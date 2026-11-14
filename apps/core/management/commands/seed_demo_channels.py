import uuid

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.core.models import CreatorChannel, ExternalProvider, SafetyTier, VideoEntry


class Command(BaseCommand):
    help = (
        "Seed demo creator channels and playable video entries "
        "(Blossom mirror + fallback) for instant UI verification."
    )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.NOTICE("Seeding sovereign demo channels and playable video entries...")
        )

        b94_hash = "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
        b94_url = f"https://blossom.iyou.me/download/{b94_hash}"
        e3b_hash = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        e3b_url = f"https://blossom.iyou.me/download/{e3b_hash}"

        demo_channels = [
            {
                "clar_creator_id": uuid.UUID("770e8400-e29b-41d4-a716-446655440001"),
                "handle": "dev-lemons",
                "display_name": "Dev Lemons",
                "avatar_url": "https://cdn.iyou.me/avatars/dev-lemons.png",
                "did": "did:key:z6MkjTBCn9Yqj4B4M4a9vXw1z8r1d5k4p3q2m1n0",
                "nostr_pubkey": "4bf0c63fcb93463407af97b5e0903dcc3cedb50a4d429cb7381d30528f374f3d",
                "safety_tier": SafetyTier.ALL_AGES,
                "videos": [
                    {
                        "title": "Building Sovereign Web Applications & Anti-Silo Architecture",
                        "description": (
                            "An introduction to zero-custody mesh architecture, Blossom BUD-01 "
                            "content-addressed blobs, and Plyr.js multi-source fallback cascades."
                        ),
                        "blossom_url": b94_url,
                        "blossom_sha256": b94_hash,
                        "external_provider": ExternalProvider.YOUTUBE,
                        "external_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                        "external_embed_url": "https://www.youtube.com/embed/dQw4w9WgXcQ",
                        "duration_seconds": 360,
                        "safety_tier": SafetyTier.ALL_AGES,
                    },
                    {
                        "title": "Sovereign Creator Economy & Attested Reputation",
                        "description": (
                            "Exploring decentralized creator attestation via iyou_clar "
                            "and peer-to-peer sovereign media distribution."
                        ),
                        "blossom_url": e3b_url,
                        "blossom_sha256": e3b_hash,
                        "external_provider": ExternalProvider.ODYSEE,
                        "external_url": "https://odysee.com/@DevLemons:1/sovereign-creator:2",
                        "external_embed_url": "https://odysee.com/$/embed/@DevLemons:1/sovereign-creator:2",
                        "duration_seconds": 480,
                        "safety_tier": SafetyTier.ALL_AGES,
                    },
                ],
            },
            {
                "clar_creator_id": uuid.UUID("880e8400-e29b-41d4-a716-446655440002"),
                "handle": "oopsyseason",
                "display_name": "Oopsy Season",
                "avatar_url": "https://cdn.iyou.me/avatars/oopsyseason.png",
                "did": "did:key:z6MkqB1Z3fL7m8N9p0Q1r2S3t4U5v6W7x8Y9z0A1b2C",
                "nostr_pubkey": "5cf0c63fcb93463407af97b5e0903dcc3cedb50a4d429cb7381d30528f374f3e",
                "safety_tier": SafetyTier.ALL_AGES,
                "videos": [
                    {
                        "title": "The Art of Accidental Mastery",
                        "description": (
                            "Curated motion exhibition exploring improv comedy, accidents, "
                            "and sovereign broadcast."
                        ),
                        "blossom_url": b94_url,
                        "blossom_sha256": b94_hash,
                        "external_provider": ExternalProvider.YOUTUBE,
                        "external_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                        "external_embed_url": "https://www.youtube.com/embed/dQw4w9WgXcQ",
                        "duration_seconds": 512,
                        "safety_tier": SafetyTier.ALL_AGES,
                    },
                ],
            },
            {
                "clar_creator_id": uuid.UUID("550e8400-e29b-41d4-a716-446655440000"),
                "handle": "elena_dance",
                "display_name": "Elena Rostova",
                "avatar_url": "https://cdn.iyou.me/avatars/elena.jpg",
                "did": "did:key:z6MkhaXgBZDvotDkL5257faiztiGiC2QtKLGpbnnEGta2doK",
                "nostr_pubkey": "3bf0c63fcb93463407af97b5e0903dcc3cedb50a4d429cb7381d30528f374f3c",
                "safety_tier": SafetyTier.ALL_AGES,
                "videos": [
                    {
                        "title": "Winter Solstice Contemporary Performance",
                        "description": (
                            "Attested choreographic piece exhibited across the Sovereign Mesh. "
                            "Canonical OMNI-CREATOR-SPEC-V1 §6 test vector."
                        ),
                        "blossom_url": b94_url,
                        "blossom_sha256": b94_hash,
                        "external_provider": ExternalProvider.YOUTUBE,
                        "external_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                        "external_embed_url": "https://www.youtube.com/embed/dQw4w9WgXcQ",
                        "duration_seconds": 412,
                        "safety_tier": SafetyTier.ALL_AGES,
                    },
                ],
            },
        ]

        total_channels = 0
        total_videos = 0

        for ch_data in demo_channels:
            videos_data = ch_data.pop("videos")
            channel, created = CreatorChannel.objects.update_or_create(
                clar_creator_id=ch_data["clar_creator_id"],
                defaults={
                    "handle": ch_data["handle"],
                    "display_name": ch_data["display_name"],
                    "avatar_url": ch_data["avatar_url"],
                    "did": ch_data["did"],
                    "nostr_pubkey": ch_data["nostr_pubkey"],
                    "safety_tier": ch_data["safety_tier"],
                    "last_synced_at": timezone.now(),
                },
            )
            total_channels += 1
            action_verb = "Created" if created else "Updated"
            self.stdout.write(f"  {action_verb} channel @{channel.handle} ({channel.display_name})")

            for v_data in videos_data:
                video, v_created = VideoEntry.objects.update_or_create(
                    channel=channel,
                    external_url=v_data["external_url"],
                    defaults={
                        "title": v_data["title"],
                        "description": v_data["description"],
                        "blossom_url": v_data["blossom_url"],
                        "blossom_sha256": v_data["blossom_sha256"],
                        "external_provider": v_data["external_provider"],
                        "external_embed_url": v_data["external_embed_url"],
                        "duration_seconds": v_data["duration_seconds"],
                        "safety_tier": v_data["safety_tier"],
                    },
                )
                total_videos += 1
                v_verb = "Created" if v_created else "Updated"
                self.stdout.write(f"    - {v_verb} video '{video.title}'")

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully seeded {total_channels} channels and {total_videos} playable videos."
            )
        )
