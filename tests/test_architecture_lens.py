import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


def load_skill():
    path = Path(__file__).resolve().parents[1] / "skill" / "run.py"
    spec = importlib.util.spec_from_file_location("simulacrum_local_arch_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ArchitectureLensTests(unittest.TestCase):
    def test_explicit_mode_preserves_normal_prompt_and_sources_order(self):
        skill = load_skill()
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "examples.json"
            data.write_text("[]")
            before = skill._build_specialist_prompt(data)
            review = skill._build_specialist_prompt(data, architecture=True)
        self.assertTrue(review.startswith(before + "\n\n"))
        self.assertNotIn("ARCHITECTURE MODE", before)
        override = review[len(before):]
        for s in ("observable invariant", "only then inspect", "counterexample",
                  "local transaction", "missing effect", "way back"):
            self.assertIn(s, " ".join(override.lower().split()))
        self.assertLess(override.index("Jeremy is the default"), override.index("Helland is the primary"))
        self.assertLess(override.index("Helland is the primary"), override.index("Fowler is the secondary"))

    def test_review_uses_specialist_without_openai_or_autobiographical_router(self):
        skill = load_skill()
        fake_anthropic = SimpleNamespace(Anthropic=lambda **kw: object())
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "examples.json"
            data.write_text("[]")
            with patch.dict(sys.modules, {"anthropic": fake_anthropic, "openai": None}), \
                 patch.object(skill, "_find_anthropic_key", return_value="test-key"), \
                 patch.object(skill, "_find_data", return_value=data), \
                 patch.object(skill, "_classify_phase", side_effect=AssertionError("unexpected routing")), \
                 patch.object(skill, "_classify_mode_a", return_value=("DEFAULT", "test")), \
                 patch.object(skill, "_call_specialist", return_value="review") as call:
                result = skill.call_simulacrum(
                    "Review the proposal", [["Interlocutor", "The requirement"]], architecture=True)
        self.assertEqual(result["lens"], "architecture")
        self.assertEqual(result["phase"], "SPECIALIST")
        self.assertIn(skill.ARCHITECTURE_LENS, call.call_args.args[3])
        self.assertEqual(call.call_args.args[1][0], ["Interlocutor", "The requirement"])

    def test_anthropic_legacy_and_current_sampling_signatures(self):
        skill = load_skill()
        def current(*, model):
            return ("current", model)
        def legacy(*, model, temperature):
            return ("legacy", model, temperature)
        for create, expected in ((current, ("current", "fake")),
                                 (legacy, ("legacy", "fake", 0.2))):
            client = SimpleNamespace(messages=SimpleNamespace(create=create))
            self.assertEqual(skill._anthropic_message(client, model="fake", temperature=0.2),
                             expected)

    def test_normal_recall_does_not_load_architecture_prompt(self):
        skill = load_skill()
        anth = SimpleNamespace(Anthropic=lambda **kw: object())
        oai = SimpleNamespace(OpenAI=lambda **kw: object())
        with patch.dict(sys.modules, {"anthropic": anth, "openai": oai}), \
             patch.object(skill, "_find_anthropic_key", return_value="test-key"), \
             patch.object(skill, "_find_openai_key", return_value="test-key"), \
             patch.object(skill, "_classify_phase", return_value=("GENERALIST", "recall")), \
             patch.object(skill, "_call_generalist", return_value="recall"), \
             patch.object(skill, "_build_specialist_prompt", side_effect=AssertionError("unexpected prompt")):
            self.assertEqual(skill.call_simulacrum("Where did I work?", None)["text"], "recall")


if __name__ == "__main__":
    unittest.main()
