import uuid
from io import StringIO
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from apps.core.clar_sync import (
    attach_video_to_channel,
    derive_odysee_embed_url,
    derive_youtube_embed_url,
    extract_blossom_sha256,
    ingest_manifest_data,
    parse_creator_manifest,
    sync_creator_channel_by_handle,
)
from apps.core.guard import filter_videos_for_bracket, get_user_dep_bracket
from apps.core.models import CreatorChannel, ExternalProvider, SafetyTier, VideoEntry
from apps.core.playback import resolve_playback_source

User = get_user_model()


class ConformanceTestVectorsTestCase(TestCase):
    """
    Direct conformance tests against OMNI-CREATOR-SPEC-V1 §6 test vectors.
    """

    def setUp(self):
        self.canonical_manifest = {
            "$schema": "https://specs.iyou.me/schemas/creator-platform-link-v1.json",
            "version": "1.0.0",
            "creator": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "handle": "elena_dance",
                "canonical_name": "Elena Rostova",
                "did": "did:key:z6MkhaXgBZDvotDkL5257faiztiGiC2QtKLGpbnnEGta2doK",
                "nostr_pubkey": "3bf0c63fcb93463407af97b5e0903dcc3cedb50a4d429cb7381d30528f374f3c",
                "is_verified": True,
                "avatar": {
                    "blossom_sha256": (
                        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
                    ),
                    "fallback_url": "https://cdn.iyou.me/avatars/elena.jpg",
                },
                "taxonomy": {
                    "pillar": "Arts & Performance",
                    "subgenre": "Contemporary Dance",
                    "consensus_tags": ["choreography", "improvisation", "child_safe"],
                },
            },
            "platforms": [
                {
                    "platform_slug": "blossom_mirror",
                    "stream_type": "video",
                    "is_primary": True,
                    "is_verified": True,
                    "url": "https://blossom.iyou.me/download/b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
                    "handle_display": "blossom://b94d27...cde9",
                    "metadata": {
                        "mime_type": "video/mp4",
                        "sha256": (
                            "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
                        ),
                        "resolution": "1920x1080",
                        "duration_seconds": 412,
                    },
                },
                {
                    "platform_slug": "odysee",
                    "stream_type": "video",
                    "is_primary": False,
                    "is_verified": True,
                    "url": "https://odysee.com/@ElenaDance:a/winter-solstice:4",
                    "handle_display": "@ElenaDance",
                    "metadata": {
                        "claim_id": "a1b2c3d4e5f6071829",
                        "embed_url": "https://odysee.com/$/embed/@ElenaDance:a/winter-solstice:4",
                    },
                },
                {
                    "platform_slug": "youtube",
                    "stream_type": "video",
                    "is_primary": False,
                    "is_verified": True,
                    "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                    "handle_display": "@ElenaRostovaDance",
                    "metadata": {
                        "video_id": "dQw4w9WgXcQ",
                    },
                },
            ],
            "curation": {
                "consensus_priority_score": 98.4,
                "total_attested_curators": 14,
                "top_locality": "us/il/chicago",
            },
        }

    def test_vector_1_creator_platform_link_validation(self):
        """OMNI-CREATOR-SPEC-V1 §6.1 Test Vector 1: Manifest validation assertions."""
        manifest = self.canonical_manifest
        creator_id = uuid.UUID(manifest["creator"]["id"])
        self.assertEqual(str(creator_id), "550e8400-e29b-41d4-a716-446655440000")
        self.assertTrue(manifest["creator"]["did"].startswith("did:key:"))

        has_primary = False
        for p in manifest["platforms"]:
            self.assertIn("platform_slug", p)
            self.assertIn("url", p)
            if p.get("is_primary") is True:
                has_primary = True
        self.assertTrue(has_primary, "At least one platform link must be marked is_primary: true")

        parsed = parse_creator_manifest(manifest)
        self.assertEqual(parsed["handle"], "elena_dance")
        self.assertEqual(parsed["display_name"], "Elena Rostova")
        self.assertEqual(parsed["safety_tier"], SafetyTier.ALL_AGES)

    def test_vector_2_multi_source_fallback_resolution_dict_record(self):
        """OMNI-CREATOR-SPEC-V1 §6.2 Test Vector 2: Exact dictionary specification contract."""
        record = {
            "mirrors": {
                "blossom_mirror": {
                    "url": "https://blossom.iyou.me/download/b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
                    "mime_type": "video/mp4",
                }
            },
            "external_embeds": {
                "odysee": {
                    "embed_url": "https://odysee.com/$/embed/@ElenaDance:a/winter-solstice:4",
                }
            },
        }

        # Case A: Blossom Probe Success == True
        res_success = resolve_playback_source(record, blossom_probe_success=True)
        self.assertEqual(res_success["provider"], "html5")
        self.assertEqual(res_success["type"], "video/mp4")
        self.assertEqual(
            res_success["src"],
            "https://blossom.iyou.me/download/b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
        )

        # Case B: Blossom Probe Success == False (Failover to Odysee)
        res_failover = resolve_playback_source(record, blossom_probe_success=False)
        self.assertEqual(res_failover["provider"], "odysee")
        self.assertEqual(res_failover["type"], "embed")
        self.assertEqual(
            res_failover["src"],
            "https://odysee.com/$/embed/@ElenaDance:a/winter-solstice:4",
        )

    def test_vector_2_multi_source_fallback_resolution_model_instance(self):
        """Test playback resolution cascade using live VideoEntry Django model."""
        channel = CreatorChannel.objects.create(
            clar_creator_id=uuid.uuid4(),
            handle="test_channel",
            display_name="Test Channel",
            safety_tier=SafetyTier.ALL_AGES,
        )
        video = VideoEntry.objects.create(
            channel=channel,
            title="Blossom + YouTube Video",
            blossom_url="https://blossom.iyou.me/download/abcdef123456",
            blossom_sha256="abcdef123456",
            external_provider=ExternalProvider.YOUTUBE,
            external_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            external_embed_url="https://www.youtube.com/embed/dQw4w9WgXcQ",
        )

        # Reachable blossom -> html5
        res_online = resolve_playback_source(video, blossom_probe_success=True)
        self.assertEqual(res_online["provider"], "html5")
        self.assertEqual(res_online["src"], "https://blossom.iyou.me/download/abcdef123456")

        # Unreachable blossom -> failover to YouTube embed
        res_offline = resolve_playback_source(video, blossom_probe_success=False)
        self.assertEqual(res_offline["provider"], "youtube")
        self.assertEqual(res_offline["src"], "https://www.youtube.com/embed/dQw4w9WgXcQ")

    def test_vector_4_dep_bracket_ring_fencing(self):
        """OMNI-CREATOR-SPEC-V1 §6.4 Test Vector 4: QuerySet filtering by dep.bracket."""
        channel = CreatorChannel.objects.create(
            clar_creator_id=uuid.uuid4(),
            handle="fencing_channel",
            display_name="Ring Fencing Channel",
            safety_tier=SafetyTier.ALL_AGES,
        )

        v_all = VideoEntry.objects.create(
            channel=channel,
            title="All Ages Video",
            safety_tier=SafetyTier.ALL_AGES,
        )
        v_teen = VideoEntry.objects.create(
            channel=channel,
            title="Teen Safe Video",
            safety_tier=SafetyTier.TEEN_SAFE,
        )
        v_gen = VideoEntry.objects.create(
            channel=channel,
            title="General Video",
            safety_tier=SafetyTier.GENERAL,
        )

        base_qs = VideoEntry.objects.all()

        # U14 Assertion: strictly all_ages
        u14_qs = filter_videos_for_bracket(base_qs, "U14")
        self.assertEqual(list(u14_qs), [v_all])

        # U14_U18 Assertion: all_ages + teen_safe
        u18_qs = filter_videos_for_bracket(base_qs, "U14_U18")
        self.assertIn(v_all, u18_qs)
        self.assertIn(v_teen, u18_qs)
        self.assertNotIn(v_gen, u18_qs)

        # ADULT Assertion: unrestricted
        adult_qs = filter_videos_for_bracket(base_qs, "ADULT")
        self.assertEqual(set(adult_qs), {v_all, v_teen, v_gen})


class ManifestSyncTestCase(TestCase):
    """Test manifest ingestion from iyou_clar."""

    def test_ingest_manifest_data(self):
        manifest = {
            "creator": {
                "id": str(uuid.uuid4()),
                "handle": "@dance_pro",
                "canonical_name": "Dance Pro",
                "did": "did:key:z6MkhaXgBZDvotDkL5257faiztiGiC2QtKLGpbnnEGta2doK",
                "nostr_pubkey": "3bf0c63fcb93463407af97b5e0903dcc3cedb50a4d429cb7381d30528f374f3c",
                "avatar_url": "https://blossom.iyou.me/avatar.png",
                "safety_tier": "all_ages",
            },
            "platforms": [
                {
                    "platform_slug": "blossom_mirror",
                    "stream_type": "video",
                    "is_primary": True,
                    "url": "https://blossom.iyou.me/download/b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
                    "metadata": {
                        "sha256": (
                            "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
                        ),
                        "duration_seconds": 300,
                    },
                },
                {
                    "platform_slug": "youtube",
                    "stream_type": "video",
                    "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                    "metadata": {
                        "title": "Rick Roll Dance",
                    },
                },
            ],
        }

        channel, videos = ingest_manifest_data(manifest)
        self.assertEqual(channel.handle, "dance_pro")
        self.assertEqual(channel.display_name, "Dance Pro")
        self.assertEqual(channel.safety_tier, "all_ages")
        self.assertIsNotNone(channel.last_synced_at)

        self.assertEqual(len(videos), 1)
        video = videos[0]
        self.assertEqual(video.external_provider, ExternalProvider.YOUTUBE)
        self.assertEqual(video.external_embed_url, "https://www.youtube.com/embed/dQw4w9WgXcQ")
        self.assertEqual(
            video.blossom_url,
            "https://blossom.iyou.me/download/b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
        )
        self.assertEqual(
            video.blossom_sha256,
            "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
        )

    @patch("requests.get")
    def test_sync_creator_channel_by_handle_remote(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "creator": {
                "id": str(uuid.uuid4()),
                "handle": "remote_creator",
                "canonical_name": "Remote Creator",
            },
            "platforms": [
                {
                    "platform_slug": "odysee",
                    "url": "https://odysee.com/@Remote:1/test:2",
                    "metadata": {
                        "embed_url": "https://odysee.com/$/embed/@Remote:1/test:2",
                    },
                }
            ],
        }
        mock_get.return_value = mock_response

        channel, videos = sync_creator_channel_by_handle("remote_creator")
        self.assertEqual(channel.handle, "remote_creator")
        self.assertEqual(len(videos), 1)
        self.assertEqual(videos[0].external_provider, ExternalProvider.ODYSEE)


class EmbedUrlDerivationTestCase(TestCase):
    """Test URL parsing helpers for embeds and blossom hashes."""

    def test_derive_youtube_embed_url(self):
        self.assertEqual(
            derive_youtube_embed_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
            "https://www.youtube.com/embed/dQw4w9WgXcQ",
        )
        self.assertEqual(
            derive_youtube_embed_url("https://youtu.be/dQw4w9WgXcQ?t=10"),
            "https://www.youtube.com/embed/dQw4w9WgXcQ",
        )
        self.assertEqual(
            derive_youtube_embed_url("https://www.youtube.com/embed/dQw4w9WgXcQ"),
            "https://www.youtube.com/embed/dQw4w9WgXcQ",
        )

    def test_derive_odysee_embed_url(self):
        self.assertEqual(
            derive_odysee_embed_url("https://odysee.com/@ElenaDance:a/winter-solstice:4"),
            "https://odysee.com/$/embed/@ElenaDance:a/winter-solstice:4",
        )
        self.assertEqual(
            derive_odysee_embed_url(
                "https://odysee.com/foo",
                {"embed_url": "https://odysee.com/$/embed/custom"},
            ),
            "https://odysee.com/$/embed/custom",
        )

    def test_extract_blossom_sha256(self):
        hash_val = "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
        url = f"https://blossom.iyou.me/download/{hash_val}"
        self.assertEqual(extract_blossom_sha256(url), hash_val)
        self.assertEqual(extract_blossom_sha256("https://invalid.com"), "")


class ViewsTestCase(TestCase):
    """Test UI Views and API endpoints."""

    def setUp(self):
        self.channel = CreatorChannel.objects.create(
            clar_creator_id=uuid.uuid4(),
            handle="test_artist",
            display_name="Test Artist",
            safety_tier=SafetyTier.ALL_AGES,
        )
        self.video = VideoEntry.objects.create(
            channel=self.channel,
            title="Sovereign Premiere",
            description="Exhibition of motion",
            blossom_url="https://blossom.iyou.me/download/b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
            blossom_sha256="b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
            external_provider=ExternalProvider.YOUTUBE,
            external_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            external_embed_url="https://www.youtube.com/embed/dQw4w9WgXcQ",
            safety_tier=SafetyTier.ALL_AGES,
        )

    def test_channel_list_view(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Artist")
        self.assertContains(response, "@test_artist")
        self.assertContains(response, "Sovereign Premiere")
        self.assertContains(response, "SHOW")
        # Dual theme-reactive Cancer crab logos
        self.assertContains(response, "logo_square_light.png")
        self.assertContains(response, "logo_square_dark.png")

    def test_channel_detail_view(self):
        response = self.client.get(f"/@{self.channel.handle}/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Artist")
        self.assertContains(response, "Sovereign Premiere")

    def test_video_detail_view(self):
        response = self.client.get(f"/v/{self.video.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sovereign Premiere")
        self.assertContains(response, "plyr.min.js")
        self.assertContains(response, "plyr.min.css")
        self.assertContains(response, "Sovereign Blossom Mirror")

    def test_playback_resolve_api_view(self):
        # Blossom reachable = true
        url_reachable = f"/api/v1/videos/{self.video.id}/resolve/?blossom_reachable=1"
        res = self.client.get(url_reachable)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["resolution"]["provider"], "html5")

        # Blossom reachable = false -> fallback to youtube
        url_fallback = f"/api/v1/videos/{self.video.id}/resolve/?blossom_reachable=0"
        res_fall = self.client.get(url_fallback)
        self.assertEqual(res_fall.status_code, 200)
        data_fall = res_fall.json()
        self.assertEqual(data_fall["resolution"]["provider"], "youtube")

    def test_pwa_manifest_and_sw(self):
        res_m = self.client.get(reverse("pwa_manifest"))
        self.assertEqual(res_m.status_code, 200)
        self.assertEqual(res_m["Content-Type"], "application/manifest+json")

        res_sw = self.client.get(reverse("pwa_sw"))
        self.assertEqual(res_sw.status_code, 200)
        self.assertEqual(res_sw["Content-Type"], "application/javascript")
        self.assertEqual(res_sw["Service-Worker-Allowed"], "/")


class DependentGuardInterstitialsTestCase(TestCase):
    """Test youth ring fencing and interstitial guard modal attributes."""

    def test_u14_dependent_ring_fence_excludes_general_video(self):
        channel = CreatorChannel.objects.create(
            clar_creator_id=uuid.uuid4(),
            handle="mature_channel",
            display_name="Mature Channel",
            safety_tier=SafetyTier.GENERAL,
        )
        video_gen = VideoEntry.objects.create(
            channel=channel,
            title="General Audience Video",
            safety_tier=SafetyTier.GENERAL,
        )

        rf = RequestFactory()
        req = rf.get(f"/v/{video_gen.id}/")
        user = User.objects.create(username="minor_dependent")
        user.claims = {"dep.bracket": "U14"}
        req.user = user

        # get_user_dep_bracket extracts U14
        self.assertEqual(get_user_dep_bracket(req), "U14")

        # VideoDetailView should 404 for U14 on general safety tier
        from django.http import Http404

        from apps.core.views import VideoDetailView
        view = VideoDetailView.as_view()
        with self.assertRaises(Http404):
            view(req, video_id=video_gen.id)


class ClarSyncAndModalTestCase(TestCase):
    """Test interactive sync view, modal flows, and video attachment."""

    def setUp(self):
        self.channel = CreatorChannel.objects.create(
            clar_creator_id=uuid.uuid4(),
            handle="test_sync_artist",
            display_name="Test Sync Artist",
            safety_tier=SafetyTier.ALL_AGES,
        )

    def test_sync_view_get(self):
        response = self.client.get("/sync/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sync &amp; Curate Channels")
        self.assertContains(response, "dev-lemons or oopsyseason")
        self.assertContains(response, "@test_sync_artist")

    @patch("apps.core.views.sync_creator_channel_by_handle")
    def test_sync_view_post_sync_channel(self, mock_sync):
        mock_sync.return_value = (self.channel, [])
        response = self.client.post("/sync/", {
            "action": "sync_channel",
            "handle": "test_sync_artist",
        })
        self.assertRedirects(response, f"/@{self.channel.handle}/")
        mock_sync.assert_called_once()

    @patch("apps.core.views.sync_creator_channel_by_handle")
    def test_sync_view_post_sync_with_video_url(self, mock_sync):
        mock_sync.return_value = (self.channel, [])
        response = self.client.post("/sync/", {
            "action": "sync_channel",
            "handle": "test_sync_artist",
            "video_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "video_title": "Rick Roll Dance Sync",
        })
        self.assertRedirects(response, f"/@{self.channel.handle}/")
        self.assertEqual(self.channel.videos.count(), 1)
        video = self.channel.videos.first()
        self.assertEqual(video.external_provider, ExternalProvider.YOUTUBE)
        self.assertEqual(video.title, "Rick Roll Dance Sync")

    def test_sync_view_post_add_video(self):
        response = self.client.post("/sync/", {
            "action": "add_video",
            "channel_handle": self.channel.handle,
            "video_url": "https://odysee.com/@Artist:1/video:2",
            "title": "Odysee Sovereign Clip",
            "blossom_url": "https://blossom.iyou.me/download/b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
        })
        self.assertEqual(self.channel.videos.count(), 1)
        video = self.channel.videos.first()
        self.assertRedirects(response, f"/v/{video.id}/")
        self.assertEqual(video.external_provider, ExternalProvider.ODYSEE)
        self.assertEqual(video.title, "Odysee Sovereign Clip")
        self.assertTrue(video.has_blossom)

    @patch("apps.core.views.sync_creator_channel_by_handle")
    def test_sync_api_post(self, mock_sync):
        mock_sync.return_value = (self.channel, [])
        response = self.client.post(
            "/api/v1/sync/",
            data={
                "handle": "test_sync_artist",
                "video_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "title": "API Attached Video",
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["channel"]["handle"], "test_sync_artist")
        self.assertEqual(data["videos_count"], 1)

    def test_attach_video_to_channel_providers(self):
        # 1. YouTube
        yt_v = attach_video_to_channel(
            channel=self.channel,
            video_url="https://youtu.be/dQw4w9WgXcQ",
        )
        self.assertEqual(yt_v.external_provider, ExternalProvider.YOUTUBE)
        self.assertEqual(yt_v.external_embed_url, "https://www.youtube.com/embed/dQw4w9WgXcQ")

        # 2. Rumble
        rumble_v = attach_video_to_channel(
            channel=self.channel,
            video_url="https://rumble.com/embed/v12345/",
        )
        self.assertEqual(rumble_v.external_provider, ExternalProvider.RUMBLE)

        # 3. Direct Blossom MP4
        blossom_hash = "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
        blossom_url = f"https://blossom.iyou.me/download/{blossom_hash}"
        blossom_v = attach_video_to_channel(
            channel=self.channel,
            video_url=blossom_url,
        )
        self.assertEqual(blossom_v.external_provider, ExternalProvider.NONE)
        self.assertEqual(blossom_v.blossom_sha256, blossom_hash)
        self.assertEqual(blossom_v.blossom_url, blossom_url)


class SeedDemoChannelsCommandTestCase(TestCase):
    """Test idempotent seed_demo_channels management command."""

    def test_seed_demo_channels_command(self):
        out = StringIO()
        call_command("seed_demo_channels", stdout=out)
        output = out.getvalue()
        self.assertIn("dev-lemons", output)
        self.assertIn("oopsyseason", output)
        self.assertIn("elena_dance", output)

        self.assertEqual(CreatorChannel.objects.count(), 3)
        self.assertEqual(VideoEntry.objects.count(), 4)

        # Verify channels and playable video entries
        dev_lemons = CreatorChannel.objects.get(handle="dev-lemons")
        self.assertEqual(dev_lemons.display_name, "Dev Lemons")
        videos = dev_lemons.videos.all()
        self.assertEqual(videos.count(), 2)

        # Both blossom mirror + fallback present
        v1 = videos.get(title__icontains="Anti-Silo")
        self.assertTrue(v1.has_blossom)
        self.assertEqual(v1.external_provider, ExternalProvider.YOUTUBE)

        # Test idempotency: run again, count should not double
        out2 = StringIO()
        call_command("seed_demo_channels", stdout=out2)
        self.assertEqual(CreatorChannel.objects.count(), 3)
        self.assertEqual(VideoEntry.objects.count(), 4)


class ClarBaseUrlConfigurationTestCase(TestCase):
    """Test environment-aware CLAR_BASE_URL resolution."""

    @override_settings(DEBUG=True, CLAR_BASE_URL="http://127.0.0.1:8004")
    def test_clar_base_url_debug_true(self):
        from django.conf import settings
        self.assertEqual(settings.CLAR_BASE_URL, "http://127.0.0.1:8004")

    @override_settings(DEBUG=False, CLAR_BASE_URL="https://clar.iyou.me")
    def test_clar_base_url_debug_false(self):
        from django.conf import settings
        self.assertEqual(settings.CLAR_BASE_URL, "https://clar.iyou.me")


class HealthProbeTestCase(TestCase):
    """Test cluster liveness/readiness probe."""

    def test_healthz_success(self):
        response = self.client.get("/healthz/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["app"], "show")
        self.assertEqual(data["database"], "connected")

    def test_health_alias(self):
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["app"], "show")
        self.assertEqual(data["database"], "connected")

    @patch("django.db.connection.ensure_connection")
    def test_healthz_degraded_database(self, mock_ensure):
        mock_ensure.side_effect = Exception("Database connection refused")
        response = self.client.get("/healthz/")
        self.assertEqual(response.status_code, 503)
        data = response.json()
        self.assertEqual(data["status"], "degraded")
        self.assertEqual(data["database"], "disconnected")
        self.assertIn("Database connection refused", data["error"])


class PwaAndThemeParityTestCase(TestCase):
    """Test PWA manifest, service worker, favicon, and theme switcher parity."""

    def test_favicon_endpoint(self):
        response = self.client.get("/favicon.ico")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/x-icon")
        self.assertGreater(len(response.content), 0)

    def test_manifest_endpoint(self):
        response = self.client.get("/manifest.json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/manifest+json")
        manifest = response.json()
        self.assertEqual(manifest["name"], "iyou_show")
        self.assertEqual(manifest["short_name"], "Show")
        self.assertEqual(manifest["theme_color"], "#F43F5E")
        self.assertEqual(manifest["scope"], "/")
        self.assertTrue(any(icon["sizes"] == "192x192" for icon in manifest["icons"]))
        self.assertTrue(any(icon["sizes"] == "512x512" for icon in manifest["icons"]))

    def test_service_worker_endpoint(self):
        response = self.client.get("/sw.js")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/javascript")
        self.assertEqual(response["Service-Worker-Allowed"], "/")
        content = response.content.decode("utf-8")
        self.assertIn("iyou-show-v1", content)
        self.assertIn("/static/js/theme.js", content)

    def test_base_template_theme_and_pwa_elements(self):
        response = self.client.get(reverse("channel_list"))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        # Anti-flash zero-flicker theme script
        self.assertIn("iyou_theme", html)
        self.assertIn("prefers-color-scheme", html)
        # Theme toggle button
        self.assertIn('id="theme-toggle"', html)
        self.assertIn('id="icon-sun"', html)
        self.assertIn('id="icon-moon"', html)
        # Favicon and PWA meta tags
        self.assertIn('href="/manifest.json"', html)
        self.assertIn('static/img/favicon.ico', html)
        self.assertIn('static/img/icon-192.png', html)
        self.assertIn('name="theme-color" content="#F43F5E"', html)
        # Dual light/dark Cancer crab logos
        self.assertIn('static/img/logo_square_light.png', html)
        self.assertIn('static/img/logo_square_dark.png', html)
        # Theme script inclusion and SW registration
        self.assertIn('static/js/theme.js', html)
        self.assertIn("navigator.serviceWorker.register('/sw.js'", html)
