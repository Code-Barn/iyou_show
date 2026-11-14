import json
import logging
import uuid

from django.conf import settings
from django.contrib import messages
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from apps.core.clar_sync import sync_creator_channel_by_handle
from apps.core.guard import filter_videos_for_bracket, get_user_dep_bracket
from apps.core.models import CreatorChannel, VideoEntry
from apps.core.playback import resolve_playback_source

logger = logging.getLogger(__name__)


class ChannelListView(View):
    """Index view listing all registered creator channels and latest sovereign videos."""

    def get(self, request: HttpRequest) -> HttpResponse:
        dep_bracket = get_user_dep_bracket(request)

        # Filter channels based on U14 invariants (OMNI-CREATOR-SPEC-V1 §4.1)
        channels_qs = CreatorChannel.objects.all().prefetch_related("videos")
        if dep_bracket == "U14":
            channels_qs = channels_qs.filter(safety_tier="all_ages")

        videos_qs = VideoEntry.objects.select_related("channel").order_by("-published_at")
        videos_qs = filter_videos_for_bracket(videos_qs, request)

        context = {
            "channels": channels_qs[:24],
            "videos": videos_qs[:36],
            "total_channels": channels_qs.count(),
            "total_videos": videos_qs.count(),
            "dep_bracket": dep_bracket,
        }
        return render(request, "core/channel_list.html", context)


class ChannelDetailView(View):
    """Channel detail view displaying a creator's indexed videos."""

    def get(self, request: HttpRequest, handle: str) -> HttpResponse:
        clean_handle = handle.lstrip("@").strip()
        channel = CreatorChannel.objects.filter(handle__iexact=clean_handle).first()

        dep_bracket = get_user_dep_bracket(request)
        if channel and dep_bracket == "U14" and channel.safety_tier != "all_ages":
            raise Http404("Channel not accessible under active U14 ring-fence.")

        # Auto-sync on first visit if channel is not found
        if not channel:
            try:
                channel, _ = sync_creator_channel_by_handle(clean_handle)
            except Exception as exc:
                logger.warning("Auto-sync failed for @%s: %s", clean_handle, exc)
                raise Http404(f"Creator channel @{clean_handle} not found.")

        videos_qs = channel.videos.all().order_by("-published_at")
        videos_qs = filter_videos_for_bracket(videos_qs, request)

        context = {
            "channel": channel,
            "videos": videos_qs,
            "dep_bracket": dep_bracket,
        }
        return render(request, "core/channel_detail.html", context)


class VideoDetailView(View):
    """
    Distraction-free video playback view.
    Zero algorithmic 'up next' autoplay, zero behavioral ad overlays.
    Multi-source Plyr.js engine with Blossom BUD-01 probe and embed failover cascade.
    """

    def get(self, request: HttpRequest, video_id: uuid.UUID) -> HttpResponse:
        video = get_object_or_404(
            VideoEntry.objects.select_related("channel"),
            pk=video_id,
        )

        dep_bracket = get_user_dep_bracket(request)
        if dep_bracket == "U14" and video.safety_tier != "all_ages":
            raise Http404("Video not accessible under active U14 ring-fence.")
        if dep_bracket == "U14_U18" and video.safety_tier == "general":
            # Teen safe excludes general explicit warnings
            raise Http404("Video not accessible under active U14_U18 ring-fence.")

        # Server-side initial resolution (defaulting to blossom if present, or external)
        probe_ok = bool(video.blossom_url)
        initial_source = resolve_playback_source(video, blossom_probe_success=probe_ok)

        # Related channel videos (strictly chronological, non-algorithmic)
        channel_videos = video.channel.videos.exclude(pk=video.pk).order_by("-published_at")
        channel_videos = filter_videos_for_bracket(channel_videos, request)[:12]

        context = {
            "video": video,
            "channel": video.channel,
            "initial_source": initial_source,
            "channel_videos": channel_videos,
            "dep_bracket": dep_bracket,
        }
        return render(request, "core/video_detail.html", context)


class PlaybackResolveApiView(View):
    """API endpoint providing the resolve_playback_source contract (OMNI-CREATOR-SPEC-V1 §6.2)."""

    def get(self, request: HttpRequest, video_id: uuid.UUID) -> JsonResponse:
        video = get_object_or_404(VideoEntry, pk=video_id)
        reachable_param = request.GET.get("blossom_reachable", "0")
        blossom_reachable = reachable_param in ("1", "true", "True")

        resolution = resolve_playback_source(video, blossom_probe_success=blossom_reachable)
        return JsonResponse({
            "video_id": str(video.id),
            "blossom_probe_success": blossom_reachable,
            "resolution": resolution,
        })


class SyncView(View):
    """UI form and processor for syncing creator channels from iyou_clar."""

    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, "core/sync.html", {
            "default_clar_url": getattr(settings, "CLAR_BASE_URL", "https://clar.iyou.me"),
        })

    def post(self, request: HttpRequest) -> HttpResponse:
        handle = request.POST.get("handle", "").strip()
        clar_url = request.POST.get("clar_base_url", "").strip() or None

        if not handle:
            messages.error(request, "Please enter a valid creator handle.")
            return redirect("sync_channel")

        clean_h = handle.lstrip("@").strip()
        try:
            channel, videos = sync_creator_channel_by_handle(clean_h, clar_base_url=clar_url)
            msg = (
                f"Successfully synced @{channel.handle} ({channel.display_name}) "
                f"with {len(videos)} video entries."
            )
            messages.success(request, msg)
            return redirect("channel_detail", handle=channel.handle)
        except Exception as exc:
            logger.error("Manual sync failed for @%s: %s", clean_h, exc)
            err_msg = (
                f"Failed to sync manifest for @{clean_h}. Verify the handle is "
                f"indexed in iyou_clar. ({exc})"
            )
            messages.error(request, err_msg)
            return redirect("sync_channel")


@method_decorator(csrf_exempt, name="dispatch")
class SyncApiView(View):
    """JSON API endpoint to trigger channel manifest ingestion."""

    def post(self, request: HttpRequest) -> JsonResponse:
        try:
            body = json.loads(request.body) if request.body else {}
        except Exception:
            return JsonResponse({"error": "Invalid JSON"}, status=400)

        handle = body.get("handle", "").strip()
        clar_url = body.get("clar_base_url", "").strip() or None

        if not handle:
            return JsonResponse({"error": "Missing 'handle' in payload"}, status=400)

        clean_h = handle.lstrip("@").strip()
        try:
            channel, videos = sync_creator_channel_by_handle(clean_h, clar_base_url=clar_url)
            return JsonResponse({
                "success": True,
                "channel": {
                    "id": str(channel.id),
                    "clar_creator_id": str(channel.clar_creator_id),
                    "handle": channel.handle,
                    "display_name": channel.display_name,
                    "safety_tier": channel.safety_tier,
                },
                "videos_count": len(videos),
            })
        except Exception as exc:
            return JsonResponse({"success": False, "error": str(exc)}, status=502)


def pwa_manifest_view(request: HttpRequest) -> HttpResponse:
    """Serve PWA manifest with application/manifest+json content type."""
    manifest_path = settings.BASE_DIR / "static" / "manifest.json"
    if manifest_path.exists():
        content = manifest_path.read_text(encoding="utf-8")
        return HttpResponse(content, content_type="application/manifest+json")
    raise Http404("PWA Manifest not found")


def pwa_service_worker_view(request: HttpRequest) -> HttpResponse:
    """Serve PWA service worker with root scope permissions."""
    sw_path = settings.BASE_DIR / "static" / "js" / "sw.js"
    if sw_path.exists():
        content = sw_path.read_text(encoding="utf-8")
        response = HttpResponse(content, content_type="application/javascript")
        response["Service-Worker-Allowed"] = "/"
        response["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response
    raise Http404("Service Worker script not found")
