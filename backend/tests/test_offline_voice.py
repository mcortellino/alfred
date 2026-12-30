import unittest

from offline_voice import _create_openwakeword_model


class OpenWakeWordModelApiTests(unittest.TestCase):
    def test_uses_current_api_without_forwarding_inference_framework(self) -> None:
        class CurrentModel:
            def __init__(self, wakeword_model_paths: list[str], **kwargs) -> None:
                self.paths = wakeword_model_paths
                self.kwargs = kwargs

        model, framework = _create_openwakeword_model(CurrentModel, "wakewords/alfred.onnx")

        self.assertEqual(model.paths, ["wakewords/alfred.onnx"])
        self.assertEqual(model.kwargs, {})
        self.assertEqual(framework, "onnx")

    def test_uses_current_model_path_name_for_wrapped_api(self) -> None:
        class WrappedModel:
            def __init__(self, **kwargs) -> None:
                self.kwargs = kwargs

        model, framework = _create_openwakeword_model(WrappedModel, "wakewords/alfred.onnx")

        self.assertEqual(model.kwargs, {"wakeword_model_paths": ["wakewords/alfred.onnx"]})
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
            def __init__(self, wakeword_model_paths: list[str], **kwargs) -> None:
                pass

        with self.assertRaisesRegex(TypeError, "does not support TFLite"):
            _create_openwakeword_model(CurrentModel, "wakewords/alfred.tflite")


if __name__ == "__main__":
    unittest.main()
