import unittest
from unittest.mock import Mock

from app.obs.engine import ObsController


class ObsControllerTests(unittest.TestCase):
    def test_add_input_uses_supported_four_argument_call(self):
        controller = ObsController()
        controller.client = Mock()

        controller.add_input(
            "Main",
            "REDBOX News Ticker",
            "browser_source",
            {"url": "http://127.0.0.1:8765/overlay", "width": 1920, "height": 1080},
        )

        controller.client.create_input.assert_called_once_with(
            "Main",
            "REDBOX News Ticker",
            "browser_source",
            {"url": "http://127.0.0.1:8765/overlay", "width": 1920, "height": 1080},
        )


if __name__ == "__main__":
    unittest.main()
