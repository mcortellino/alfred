import unittest

from offline_voice import _create_openwakeword_model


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


if __name__ == "__main__":
    unittest.main()
