import unittest
from unittest.mock import patch

from tts_engine import DisabledTTSEngine, create_tts_engine


class TTSEngineFactoryTests(unittest.TestCase):
    def test_tts_disabled_avoids_initializing_configured_engine(self) -> None:
        with (
            patch.dict(
                "os.environ",
                {"ALFRED_TTS_DISABLED": "1", "ALFRED_TTS_ENGINE": "piper"},
                clear=True,
            ),
            patch("tts_engine.PiperTTSEngine") as piper_engine,
        ):
            engine = create_tts_engine()

        self.assertIsInstance(engine, DisabledTTSEngine)
        self.assertFalse(engine.status()["enabled"])
        self.assertEqual(engine.status()["engine"], "disabled")
        self.assertEqual(engine.list_voices(), [])
        piper_engine.assert_not_called()

    def test_tts_remains_enabled_by_default(self) -> None:
        with (
            patch.dict("os.environ", {}, clear=True),
            patch("tts_engine.LocalTTSEngine") as kokoro_engine,
        ):
            create_tts_engine()

        kokoro_engine.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
