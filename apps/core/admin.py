from django.contrib import admin

from apps.core.models import CreatorChannel, VideoEntry


@admin.register(CreatorChannel)
class CreatorChannelAdmin(admin.ModelAdmin):
    list_display = ("handle", "display_name", "safety_tier", "clar_creator_id", "last_synced_at")
    search_fields = ("handle", "display_name", "did", "nostr_pubkey")
    list_filter = ("safety_tier", "last_synced_at")
    readonly_fields = ("id", "created_at")


@admin.register(VideoEntry)
class VideoEntryAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "channel",
        "external_provider",
        "safety_tier",
        "duration_seconds",
        "published_at",
    )
    search_fields = ("title", "channel__handle", "blossom_sha256", "external_url")
    list_filter = ("external_provider", "safety_tier", "published_at")
    readonly_fields = ("id", "published_at")
