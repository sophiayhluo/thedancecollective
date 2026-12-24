from unittest.mock import Mock, patch

from django.test import SimpleTestCase
from pytubefix.exceptions import VideoUnavailable

from .views import extract_youtube_id, fetch_youtube_metadata


class YouTubeMetadataTests(SimpleTestCase):
    @patch("core.views.YouTube")
    def test_extracts_metadata_without_an_api_key(self, youtube_class):
        youtube_class.return_value = Mock(
            title="Beginner dance tutorial",
            author="Dance Teacher",
            thumbnail_url="https://i.ytimg.com/vi/abcdefghijk/hqdefault.jpg",
        )

        metadata, error = fetch_youtube_metadata("abcdefghijk")

        self.assertIsNone(error)
        self.assertEqual(
            metadata,
            {
                "youtube_id": "abcdefghijk",
                "title": "Beginner dance tutorial",
                "channel_name": "Dance Teacher",
                "thumbnail_url": "https://i.ytimg.com/vi/abcdefghijk/hqdefault.jpg",
            },
        )
        youtube_class.assert_called_once_with(
            "https://www.youtube.com/watch?v=abcdefghijk"
        )

    @patch("core.views.YouTube", side_effect=VideoUnavailable("abcdefghijk"))
    def test_reports_unavailable_videos(self, _youtube_class):
        metadata, error = fetch_youtube_metadata("abcdefghijk")

        self.assertIsNone(metadata)
        self.assertIn("could not be retrieved", error)

    def test_extracts_ids_from_supported_youtube_urls(self):
        self.assertEqual(
            extract_youtube_id("https://youtu.be/abcdefghijk"),
            "abcdefghijk",
        )
        self.assertEqual(
            extract_youtube_id("https://www.youtube.com/watch?v=abcdefghijk"),
            "abcdefghijk",
        )
