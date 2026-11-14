import uuid

from django.db import models
from django.utils import timezone


class SafetyTier(models.TextChoices):
    ALL_AGES = "all_ages", "All Ages"
    TEEN_SAFE = "teen_safe", "Teen Safe"
    GENERAL = "general", "General Audience"


class ExternalProvider(models.TextChoices):
    YOUTUBE = "youtube", "YouTube"
    ODYSEE = "odysee", "Odysee"
    RUMBLE = "rumble", "Rumble"
    PEERTUBE = "peertube", "PeerTube"
    NONE = "none", "None / Sovereign Blossom Only"


class CreatorChannel(models.Model):
    """
    Sovereign channel index for a creator, attested via iyou_clar.
    Enforces the Zero-Custody Invariant (OMNI-CREATOR-SPEC-V1 §4.2):
    stores only cryptographic metadata, handles, and hashes.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clar_creator_id = models.UUIDField(
        unique=True,
        db_index=True,
        help_text="Canonical UUID from iyou_clar",
    )
    handle = models.SlugField(max_length=64, unique=True, db_index=True)
    display_name = models.CharField(max_length=128)
    did = models.CharField(max_length=255, blank=True, default="")
    nostr_pubkey = models.CharField(max_length=64, blank=True, default="")
    avatar_url = models.URLField(max_length=1024, blank=True, default="")
    safety_tier = models.CharField(
        max_length=32,
        choices=SafetyTier.choices,
        default=SafetyTier.GENERAL,
        db_index=True,
    )
    last_synced_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["handle"]
        verbose_name = "Creator Channel"
        verbose_name_plural = "Creator Channels"

    def __str__(self):
        return f"@{self.handle} ({self.display_name})"

    @property
    def handle_display(self):
        return f"@{self.handle}"


class VideoEntry(models.Model):
    """
    Zero-custody video catalog item.
    Never stores binary media payloads; references only sovereign Blossom BUD-01 hashes
    and/or external embeds (YouTube, Odysee, Rumble, PeerTube).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    channel = models.ForeignKey(
        CreatorChannel,
        on_delete=models.CASCADE,
        related_name="videos",
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    blossom_sha256 = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        db_index=True,
        help_text="Cryptographic BUD-01 SHA-256 blob hash",
    )
    blossom_url = models.URLField(
        max_length=1024,
        null=True,
        blank=True,
        help_text="Direct content-addressed Blossom download/stream URL",
    )
    external_provider = models.CharField(
        max_length=32,
        choices=ExternalProvider.choices,
        default=ExternalProvider.NONE,
        db_index=True,
    )
    external_url = models.URLField(max_length=1024, blank=True, default="")
    external_embed_url = models.URLField(max_length=1024, blank=True, default="")
    thumbnail_url = models.URLField(max_length=1024, blank=True, default="")
    duration_seconds = models.PositiveIntegerField(default=0)
    safety_tier = models.CharField(
        max_length=32,
        choices=SafetyTier.choices,
        default=SafetyTier.GENERAL,
        db_index=True,
    )
    published_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-published_at"]
        verbose_name = "Video Entry"
        verbose_name_plural = "Video Entries"

    def __str__(self):
        return f"{self.title} (@{self.channel.handle})"

    @property
    def has_blossom(self):
        return bool(self.blossom_url or self.blossom_sha256)

    @property
    def formatted_duration(self):
        if not self.duration_seconds:
            return ""
        mins, secs = divmod(self.duration_seconds, 60)
        hours, mins = divmod(mins, 60)
        if hours:
            return f"{hours}:{mins:02d}:{secs:02d}"
        return f"{mins}:{secs:02d}"
