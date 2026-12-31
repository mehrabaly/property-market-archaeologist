from unittest import TestCase, main
from unittest.mock import Mock
from playwright.sync_api import TimeoutError as BrowserTimeout
from tracker import rendered_listing, url


class RenderTest(TestCase):
    def setUp(self):
        self.tab = Mock(url=url(1))
        self.tab.title.return_value = "Houses in Lahore"
        self.tab.locator.return_value.count.return_value = 0
        self.tab.content.return_value = "rendered"
        self.wait = self.tab.locator.return_value.first.wait_for

    def test_initial_status_is_not_the_rendered_document(self):
        self.assertEqual(
            rendered_listing(self.tab, url(1), Mock(status=503)), "rendered"
        )
        self.wait.assert_called_once()

    def test_denial(self):
        for status in [401, 403, 429]:
            with self.assertRaises(ValueError):
                rendered_listing(self.tab, url(1), Mock(status=status))
        self.wait.assert_not_called()

    def test_challenge(self):
        self.wait.side_effect = BrowserTimeout("no results")
        self.tab.title.return_value = "Security check"
        with self.assertRaisesRegex(ValueError, "verification required"):
            rendered_listing(self.tab, url(1), Mock(status=503))
        self.tab.content.assert_not_called()

    def test_wrong_page(self):
        with self.assertRaises(ValueError):
            rendered_listing(self.tab, url(2), Mock(status=200))


if __name__ == "__main__":
    main()
