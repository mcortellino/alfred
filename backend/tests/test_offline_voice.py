import unittest
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from offline_voice import OfflineVoiceSession, _create_openwakeword_model


class OpenWakeWordModelApiTests(unittest.TestCase):
    def test_selects_onnx_for_api_accepting_extra_keyword_arguments(self) -> None:
        class CurrentModel:
            def __init__(self, wakeword_model_paths: list[str], **kwargs) -> None:
                self.paths = wakeword_model_paths
                self.kwargs = kwargs

        model, framework = _create_openwakeword_model(CurrentModel, "wakewords/alfred.onnx")

        self.assertEqual(model.paths, ["wakewords/alfred.onnx"])
        self.assertEqual(model.kwargs, {"inference_framework": "onnx"})
        self.assertEqual(framework, "onnx")

    def test_uses_current_model_path_name_for_wrapped_api(self) -> None:
        class WrappedModel:
            def __init__(self, **kwargs) -> None:
                self.kwargs = kwargs

        model, framework = _create_openwakeword_model(WrappedModel, "wakewords/alfred.onnx")

        self.assertEqual(
            model.kwargs,
            {
                "wakeword_model_paths": ["wakewords/alfred.onnx"],
                "inference_framework": "onnx",
            },
        )
        self.assertEqual(framework, "onnx")

    def test_retries_without_framework_when_legacy_audio_features_reject_it(self) -> None:
        class LegacyModel:
            def __init__(self, wakeword_model_paths: list[str], **kwargs) -> None:
                if "inference_framework" in kwargs:
                    raise TypeError(
                        "AudioFeatures.__init__() got an unexpected keyword argument "
                        "'inference_framework'"
                    )
                self.paths = wakeword_model_paths
                self.kwargs = kwargs

        model, framework = _create_openwakeword_model(LegacyModel, "wakewords/alfred.onnx")

        self.assertEqual(model.paths, ["wakewords/alfred.onnx"])
        self.assertEqual(model.kwargs, {})
        self.assertEqual(framework, "onnx")

    def test_uses_legacy_api_for_tflite_models(self) -> None:
        class LegacyModel:
            def __init__(
                self,
                wakeword_models: list[str],
                inference_framework: str,
            ) -> None:
                self.paths = wakeword_models
                self.framework = inference_framework

        model, framework = _create_openwakeword_model(LegacyModel, "wakewords/alfred.tflite")

        self.assertEqual(model.paths, ["wakewords/alfred.tflite"])
        self.assertEqual(model.framework, "tflite")
        self.assertEqual(framework, "tflite")

    def test_explains_tflite_is_unsupported_by_current_api(self) -> None:
        class CurrentModel:
            def __init__(self, wakeword_model_paths: list[str]) -> None:
                pass

        with self.assertRaisesRegex(TypeError, "does not support TFLite"):
            _create_openwakeword_model(CurrentModel, "wakewords/alfred.tflite")


class OpenWakeWordPredictionTests(unittest.TestCase):
    def test_wake_score_only_passes_supported_predict_arguments(self) -> None:
        class Model:
            def __init__(self) -> None:
                self.kwargs = None

            def predict(self, data, patience=None, threshold=None, timing=False):
                self.data = data
                self.kwargs = {
                    "patience": patience,
                    "threshold": threshold,
                    "timing": timing,
                }
                return {"alfred": 0.8}

        model = Model()
        session = OfflineVoiceSession.__new__(OfflineVoiceSession)
        session.engine = SimpleNamespace(
            _oww_model=model,
            wakeword_name="alfred",
            wakeword_threshold=0.45,
        )

        score = session._wake_score(np.zeros(1280, dtype=np.int16))

        self.assertEqual(score, 0.8)
        self.assertEqual(model.data.dtype, np.int16)
        np.testing.assert_array_equal(model.data, np.zeros(1280, dtype=np.int16))
        self.assertEqual(
            model.kwargs,
            {"patience": None, "threshold": {"alfred": 0.45}, "timing": False},
        )


class CommandTimeoutTests(unittest.TestCase):
    def test_repeated_partial_does_not_extend_command_timeout(self) -> None:
        session = OfflineVoiceSession.__new__(OfflineVoiceSession)
        session._command_deadline = 20.0
        session._recognizer = SimpleNamespace(
            AcceptWaveform=lambda _audio: False,
            PartialResult=lambda: '{"partial": "play radio"}',
        )
        session._last_cmd_partial = "play radio"
        session.engine = SimpleNamespace(command_timeout_s=8.0)

        with patch("offline_voice.time.monotonic", return_value=15.0):
            events = session._decode_command(b"audio")

        self.assertEqual(events, [])
        self.assertEqual(session._command_deadline, 20.0)

    def test_changed_partial_extends_command_timeout(self) -> None:
        session = OfflineVoiceSession.__new__(OfflineVoiceSession)
        session._command_deadline = 20.0
        session._recognizer = SimpleNamespace(
            AcceptWaveform=lambda _audio: False,
            PartialResult=lambda: '{"partial": "play radio"}',
        )
        session._last_cmd_partial = "play"
        session.engine = SimpleNamespace(command_timeout_s=8.0)

        with patch("offline_voice.time.monotonic", return_value=15.0):
            events = session._decode_command(b"audio")

        self.assertEqual(events, [])
        self.assertEqual(session._command_deadline, 23.0)

    def test_logs_each_new_partial_word_once(self) -> None:
        session = OfflineVoiceSession.__new__(OfflineVoiceSession)
        session._command_deadline = 20.0
        session._recognizer = SimpleNamespace(
            AcceptWaveform=lambda _audio: False,
            PartialResult=lambda: '{"partial": "play radio"}',
        )
        session._last_cmd_partial = ""
        session.engine = SimpleNamespace(command_timeout_s=8.0)
        output = StringIO()

        with patch("offline_voice.time.monotonic", return_value=15.0):
            with redirect_stdout(output):
                session._decode_command(b"audio")
                session._decode_command(b"audio")

        lines = output.getvalue().splitlines()
        self.assertEqual(
            [line for line in lines if line.startswith("[CMD WORD]")],
            ["[CMD WORD] play", "[CMD WORD] radio"],
        )


if __name__ == "__main__":
    unittest.main()
