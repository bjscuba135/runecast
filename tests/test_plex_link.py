"""Unit tests for links that open a title's page in Plex."""

from pathlib import Path
import sys
import unittest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "custom_components" / "runecast")
)

from plex_link import plex_page_link, same_film  # noqa: E402


class PlexPageLinkTests(unittest.TestCase):
    def test_film(self) -> None:
        self.assertEqual(
            plex_page_link("plex://abc123/42", is_show=False),
            "plex://libraries/abc123/unmatched/%2Flibrary%2Fmetadata%2F42",
        )

    def test_show(self) -> None:
        self.assertEqual(
            plex_page_link("plex://abc123/42", is_show=True),
            "plex://libraries/abc123/unmatched/tv/%2Flibrary%2Fmetadata%2F42",
        )

    def test_same_film_ignores_only_the_year(self) -> None:
        self.assertTrue(same_film("Cars (2006)", "Cars"))
        self.assertTrue(same_film("cars", "Cars (2006)"))
        self.assertFalse(same_film("Cars 2 (2011)", "Cars"))
        self.assertFalse(same_film("", ""))


if __name__ == "__main__":
    unittest.main()
