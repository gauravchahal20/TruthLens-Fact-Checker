"""Offline tests: no network, no API key. Gemini and retrieval are replaced by fakes.

Run from the project root:   python -m unittest discover -s tests -v
"""
import os
import sys
import time
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from truthlens import Config, Pipeline
from truthlens.cache import DiskCache
from truthlens.graph import to_dot
from truthlens.llm import LLM, QuotaExhausted, parse_json
from truthlens.metrics import (Calibrator, choose_threshold, classification_report, ece, fit_platt,
                               risk_coverage)
from truthlens.models import Evidence, SubResult
from truthlens.retrieve import Retriever, credibility_of
from truthlens.verify import aggregate, needs_debate, parse_verification


class FakeLLM:
    def __init__(self, handlers):
        self.handlers, self.calls, self.log = handlers, 0, []

    def json(self, prompt, kind="generic", image=None):
        self.calls += 1
        self.log.append(kind)
        return self.handlers[kind](prompt)


class FakeRetriever:
    def search(self, claim, lang="en", queries_en=None, queries_orig=None):
        return [Evidence("Paris is the capital of France.", "https://en.wikipedia.org/wiki/Paris", "Paris",
                         "wikipedia", "en", credibility=0.8),
                Evidence("Some blog says otherwise.", "https://random.blog/x", "Blog", "web", credibility=0.5)]


def plan(_):
    return {"lang": "en", "claims": [{"claim": "Paris is in France", "subclaims": ["Paris is in France"],
                                      "queries_en": ["Paris France"], "queries_orig": []}]}


def verdict(label, conf, stance="supports"):
    return lambda _: {"subclaims": [{"id": 0, "label": label, "confidence": conf,
                                     "stances": {"0": stance}, "reason": "r"}],
                      "explanation": "Because.", "share_text": "Verified."}


def make(handlers, **cfg):
    cfg.setdefault("use_calibration", False)
    return Pipeline(Config(**cfg), llm=FakeLLM(handlers), retriever=FakeRetriever(), cache=DiskCache(":memory:"))


class PipelineTests(unittest.TestCase):
    def test_fast_path_has_no_debate(self):
        p = make({"plan": plan, "verify": verdict("SUPPORTED", 0.95)})
        r = p.check_claim("Paris is in France")
        self.assertEqual((r.label, r.debated, r.api_calls), ("SUPPORTED", False, 2))
        self.assertEqual(p.llm.log, ["plan", "verify"])

    def test_debate_triggers_on_low_confidence(self):
        h = {"plan": plan, "verify": verdict("SUPPORTED", 0.5), "judge": verdict("SUPPORTED", 0.9),
             "advocate": lambda _: {"argument": "arg", "cited": [0], "strength": 0.7}}
        p = make(h)
        r = p.check_claim("Paris is in France")
        self.assertTrue(r.debated)
        self.assertEqual(p.llm.log, ["plan", "verify", "advocate", "advocate", "judge"])
        self.assertAlmostEqual(r.raw_confidence, 0.9)

    def test_debate_can_be_disabled(self):
        p = make({"plan": plan, "verify": verdict("SUPPORTED", 0.5)}, use_debate=False)
        self.assertFalse(p.check_claim("Paris is in France").debated)

    def test_grounding_guard_downgrades_ungrounded_verdict(self):
        p = make({"plan": plan, "verify": verdict("SUPPORTED", 0.95, stance="refutes")}, use_debate=False)
        self.assertEqual(p.check_claim("Paris is in France").label, "NOT_ENOUGH_INFO")
        p2 = make({"plan": plan, "verify": verdict("SUPPORTED", 0.95, stance="refutes")},
                  use_debate=False, grounding_guard=False)
        self.assertEqual(p2.check_claim("Paris is in France").label, "SUPPORTED")

    def test_abstention(self):
        p = make({"plan": plan, "verify": verdict("SUPPORTED", 0.6)}, use_debate=False, abstain_below=0.8)
        r = p.check_claim("Paris is in France")
        self.assertTrue(r.abstained)
        self.assertEqual(r.effective_label, "NOT_ENOUGH_INFO")

    def test_analyze_extracts_claims_and_builds_graph(self):
        p = make({"plan": plan, "verify": verdict("SUPPORTED", 0.95)})
        results = p.analyze("Paris is in France. Great city!", max_claims=3)
        self.assertEqual(len(results), 1)
        dot = to_dot(results[0])
        self.assertTrue(dot.startswith("digraph") and "supports" in dot and "ev0" in dot)

    def test_malformed_model_output_is_survivable(self):
        p = make({"plan": lambda _: "garbage", "verify": lambda _: ["not", "a", "dict"]}, use_debate=False)
        r = p.check_claim("Some claim")
        self.assertEqual(r.label, "NOT_ENOUGH_INFO")

    def test_no_evidence_means_no_verification_call(self):
        class Empty:
            def search(self, *a, **k):
                return []
        p = Pipeline(Config(use_calibration=False), llm=FakeLLM({"plan": plan}), retriever=Empty(),
                     cache=DiskCache(":memory:"))
        r = p.check_claim("Paris is in France")
        self.assertEqual((r.label, p.llm.log), ("NOT_ENOUGH_INFO", ["plan"]))


class VerifyTests(unittest.TestCase):
    def test_aggregate_rules(self):
        S = lambda lab, c: SubResult("x", lab, c)
        self.assertEqual(aggregate([S("SUPPORTED", .9), S("REFUTED", .7)]), ("REFUTED", .7))
        self.assertEqual(aggregate([S("SUPPORTED", .9), S("SUPPORTED", .6)]), ("SUPPORTED", .6))
        self.assertEqual(aggregate([S("SUPPORTED", .9), S("NOT_ENOUGH_INFO", .3)])[0], "NOT_ENOUGH_INFO")
        self.assertEqual(aggregate([]), ("NOT_ENOUGH_INFO", 0.0))

    def test_needs_debate(self):
        sup = SubResult("x", "SUPPORTED", .9, {0: "supports"})
        self.assertFalse(needs_debate([sup], "SUPPORTED", .9, .75))
        self.assertTrue(needs_debate([sup], "SUPPORTED", .6, .75))
        mixed = [SubResult("a", "SUPPORTED", .9, {0: "supports"}), SubResult("b", "REFUTED", .9, {1: "refutes"})]
        self.assertTrue(needs_debate(mixed, "REFUTED", .9, .75))
        self.assertFalse(needs_debate([SubResult("x")], "NOT_ENOUGH_INFO", .1, .75))

    def test_parse_ignores_bad_stances(self):
        data = {"subclaims": [{"id": 0, "label": "refuted", "confidence": 7, "stances": {"1": "refutes", "9": "supports", "x": "y"}}]}
        subs, _, _ = parse_verification(data, ["c"], n_evidence=3)
        self.assertEqual((subs[0].label, subs[0].confidence, subs[0].stances), ("REFUTED", 1.0, {1: "refutes"}))


class RetrievalTests(unittest.TestCase):
    def test_credibility_is_strict_about_domains(self):
        self.assertEqual(credibility_of("https://www.pib.gov.in/x"), 1.0)
        self.assertEqual(credibility_of("https://en.wikipedia.org/wiki/X"), 0.8)
        self.assertEqual(credibility_of("https://www.notwho.int/x"), 0.5)  # must not match who.int
        self.assertEqual(credibility_of("https://dept.gov.in/y"), 1.0)

    def test_rerank_uses_credibility_and_domain_cap(self):
        mk = lambda t, u: Evidence(t, u, t, "web")
        pool = [mk("paris france capital city", "https://random.blog/1"),
                mk("paris france capital city", "https://www.who.int/1"),
                mk("paris france capital", "https://random.blog/2"),
                mk("paris france", "https://random.blog/3"),
                mk("paris", "https://random.blog/4")]
        cfg = Config(use_embeddings=False, max_per_domain=2, top_k=10)
        out = Retriever(cfg, DiskCache(":memory:")).rerank("paris france capital city", pool)
        self.assertEqual(out[0].url, "https://www.who.int/1")  # same text, higher credibility wins
        self.assertLessEqual(sum("random.blog" in e.url for e in out), 2)
        cfg2 = Config(use_embeddings=False, use_credibility=False, max_per_domain=9, top_k=10)
        out2 = Retriever(cfg2, DiskCache(":memory:")).rerank("paris france capital city", pool)
        self.assertEqual(out2[0].url, "https://random.blog/1")  # ablation: credibility off, first wins the tie


class MetricsTests(unittest.TestCase):
    def test_ece_and_report(self):
        self.assertAlmostEqual(ece([1.0, 1.0], [1, 1]), 0.0)
        self.assertGreater(ece([0.9, 0.9, 0.9, 0.9], [1, 0, 0, 0]), 0.5)
        rep = classification_report(["SUPPORTED", "REFUTED"], ["SUPPORTED", "SUPPORTED"])
        self.assertEqual(rep["accuracy"], 0.5)

    def test_platt_is_monotonic_and_threshold_found(self):
        confs = [0.9] * 8 + [0.3] * 8
        correct = [1] * 8 + [0] * 7 + [1]
        a, b = fit_platt(confs, correct)
        cal = Calibrator(a, b)
        self.assertGreater(cal(0.9), cal(0.3))
        self.assertEqual(choose_threshold(confs, correct, target_acc=0.95, min_answers=5), 0.9)
        curve = risk_coverage(confs, correct)
        # Only points at the END of each tie block of equal confidence are reported
        self.assertEqual(len(curve), 2)
        self.assertEqual(curve[0], (0.9, 8 / 16, 1.0))
        self.assertEqual(curve[1], (0.3, 1.0, 9 / 16))

    def test_new_metrics(self):
        from truthlens.metrics import auroc, binary_gold_accuracy, brier_score, mcnemar_counts

        # Brier score
        self.assertAlmostEqual(brier_score([1.0, 0.0], [1, 0]), 0.0)
        self.assertAlmostEqual(brier_score([0.5, 0.5], [1, 0]), 0.25)

        # AUROC
        # Perfect discrimination
        self.assertAlmostEqual(auroc([0.9, 0.8, 0.2, 0.1], [1, 1, 0, 0]), 1.0)
        # Inverted discrimination
        self.assertAlmostEqual(auroc([0.1, 0.2, 0.8, 0.9], [1, 1, 0, 0]), 0.0)
        # Ties
        self.assertAlmostEqual(auroc([0.5, 0.5], [1, 0]), 0.5)

        # Binary gold accuracy (ignores NOT_ENOUGH_INFO in gold)
        gold = ["SUPPORTED", "REFUTED", "NOT_ENOUGH_INFO"]
        pred = ["SUPPORTED", "SUPPORTED", "NOT_ENOUGH_INFO"]
        self.assertAlmostEqual(binary_gold_accuracy(gold, pred), 0.5)

        # McNemar discordant counts
        gold = ["SUPPORTED", "REFUTED", "NOT_ENOUGH_INFO"]
        pred_a = ["SUPPORTED", "REFUTED", "SUPPORTED"]  # correct: 0, 1 (wrong: 2)
        pred_b = ["REFUTED", "REFUTED", "NOT_ENOUGH_INFO"]  # correct: 1, 2 (wrong: 0)
        b, c = mcnemar_counts(gold, pred_a, pred_b)
        self.assertEqual((b, c), (1, 1))

    def test_calibrator_roundtrip(self):
        import tempfile
        path = os.path.join(tempfile.mkdtemp(), "c.json")
        Calibrator(2.0, -1.0, 0.7).save(path)
        c = Calibrator.load(path)
        self.assertEqual((c.a, c.b, c.abstain_below), (2.0, -1.0, 0.7))
        self.assertEqual(Calibrator.load(path + ".missing")(0.42), 0.42)  # identity when absent


class CacheTests(unittest.TestCase):
    def test_roundtrip_unicode(self):
        c = DiskCache(":memory:")
        k = DiskCache.key("m", "kind", "ताजमहल", b"img")
        self.assertIsNone(c.get(k))
        c.set(k, {"x": "ताजमहल"})
        self.assertEqual(c.get(k), {"x": "ताजमहल"})


class BugFixTests(unittest.TestCase):
    def test_parse_json_control_chars_and_markdown(self):
        # Handles unescaped control chars (newlines) in strings
        res1 = parse_json('{"explanation": "Line 1\nLine 2", "subclaims": []}')
        self.assertEqual(res1["explanation"], "Line 1\nLine 2")
        # Handles markdown code blocks with surrounding text
        res2 = parse_json('Here is output:\n```json\n{"status": "ok"}\n```\nHope that helps!')
        self.assertEqual(res2["status"], "ok")
        # Handles trailing commas
        res3 = parse_json('{"items": [1, 2, ], "val": true, }')
        self.assertEqual(res3["items"], [1, 2])

    def test_retriever_web_fallback_fields(self):
        # Tests that _web correctly handles snippet/link fallback
        r = Retriever(Config(sources="web"), DiskCache(":memory:"))
        class FakeDDGS:
            def text(self, q, max_results=6):
                return [{"title": "T1", "link": "https://example.com/1", "snippet": "Body text"}]
        import sys
        sys.modules["ddgs"] = type("mod", (), {"DDGS": FakeDDGS})()
        ev = r._web("query")
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0].url, "https://example.com/1")
        self.assertEqual(ev[0].text, "Body text")


class RobustnessTests(unittest.TestCase):
    def test_pipeline_trims_long_input(self):
        recorded_prompt = []
        def capture_plan(prompt):
            recorded_prompt.append(prompt)
            return {"lang": "en", "claims": [{"claim": "trimmed", "subclaims": ["trimmed"], "queries_en": [], "queries_orig": []}]}

        p = make({"plan": capture_plan, "verify": verdict("SUPPORTED", 0.9)})
        long_input = "a" * 2500
        p.check_claim(long_input)
        self.assertTrue(len(recorded_prompt) > 0)
        self.assertIn("a" * 2000, recorded_prompt[0])
        self.assertNotIn("a" * 2001, recorded_prompt[0])

    def test_empty_image_extraction_returns_empty_string(self):
        p = make({"image": lambda _: {}})
        res = p.extract_from_image(b"fake_image_bytes")
        self.assertEqual(res, "")


class FallbackLLMTests(unittest.TestCase):
    def test_fallback_triggered_on_quota_exhausted(self):
        from unittest.mock import MagicMock, patch
        from truthlens.llm import LLM, QuotaExhausted

        cfg = Config(allow_fallback=True)
        cache = DiskCache(":memory:")
        llm = LLM(cfg, cache)

        fake_response = MagicMock()
        fake_response.status_code = 200
        fake_response.json.return_value = {
            "choices": [{"message": {"content": '{"verdict": "FALLBACK_SUCCESS"}'}}]
        }

        env = {"OPENAI_BASE_URL": "https://api.fake.com/v1", "OPENAI_MODEL": "fake-model"}
        with patch.dict(os.environ, env):
            with patch.object(llm, "_call_gemini", side_effect=QuotaExhausted("daily quota")):
                with patch("requests.post", return_value=fake_response) as mock_post:
                    res = llm.json("test prompt 1")
                    self.assertEqual(res, {"verdict": "FALLBACK_SUCCESS"})
                    self.assertTrue(llm.fallback_used)
                    self.assertEqual(llm.provider, "openai")
                    mock_post.assert_called_once()

            # Subsequent call goes directly to fallback provider
            with patch.object(llm, "_call_gemini") as mock_gemini:
                with patch("requests.post", return_value=fake_response) as mock_post:
                    res2 = llm.json("test prompt 2")
                    self.assertEqual(res2, {"verdict": "FALLBACK_SUCCESS"})
                    mock_gemini.assert_not_called()
                    mock_post.assert_called_once()

    def test_fallback_missing_env_vars_raises_error_and_does_not_call_provider(self):
        from unittest.mock import patch
        from truthlens.llm import LLM, QuotaExhausted

        cfg = Config(allow_fallback=True)
        cache = DiskCache(":memory:")
        llm = LLM(cfg, cache)

        # Case 1: Both OPENAI_BASE_URL and OPENAI_MODEL missing
        with patch.dict(os.environ, {"OPENAI_BASE_URL": "", "OPENAI_MODEL": ""}):
            with patch.object(llm, "_call_gemini", side_effect=QuotaExhausted("daily quota")):
                with patch("requests.post") as mock_post:
                    with self.assertRaises(RuntimeError) as ctx:
                        llm.json("test prompt")
                    self.assertIn("OPENAI_BASE_URL and OPENAI_MODEL must both be set", str(ctx.exception))
                    mock_post.assert_not_called()

        # Case 2: Only OPENAI_BASE_URL missing
        with patch.dict(os.environ, {"OPENAI_BASE_URL": "", "OPENAI_MODEL": "some-model"}):
            with patch.object(llm, "_call_gemini", side_effect=QuotaExhausted("daily quota")):
                with patch("requests.post") as mock_post:
                    with self.assertRaises(RuntimeError):
                        llm.json("test prompt")
                    mock_post.assert_not_called()

        # Case 3: Only OPENAI_MODEL missing
        with patch.dict(os.environ, {"OPENAI_BASE_URL": "https://api.groq.com/openai/v1", "OPENAI_MODEL": ""}):
            with patch.object(llm, "_call_gemini", side_effect=QuotaExhausted("daily quota")):
                with patch("requests.post") as mock_post:
                    with self.assertRaises(RuntimeError):
                        llm.json("test prompt")
                    mock_post.assert_not_called()

    def test_fallback_disabled_raises_quota_exhausted(self):
        from unittest.mock import patch
        from truthlens.llm import LLM, QuotaExhausted

        cfg = Config(allow_fallback=False)
        cache = DiskCache(":memory:")
        llm = LLM(cfg, cache)

        with patch.object(llm, "_call_gemini", side_effect=QuotaExhausted("daily quota")):
            with patch("requests.post") as mock_post:
                with self.assertRaises(QuotaExhausted):
                    llm.json("test prompt")
                mock_post.assert_not_called()
                self.assertFalse(llm.fallback_used)
                self.assertEqual(llm.provider, "gemini")

    def test_fallback_result_skips_calibration_and_abstention(self):
        # When fallback was used, result should have provider='openai', calibrated=False,
        # confidence == raw_confidence, and abstained == False
        class FakeFallbackLLM:
            def __init__(self):
                self.calls = 0
                self.provider = "openai"
                self.current_model = "test-fallback-model"

            def json(self, prompt, kind="generic", image=None):
                self.calls += 1
                return {"subclaims": [{"id": 0, "label": "SUPPORTED", "confidence": 0.8,
                                       "stances": {"0": "supports"}, "reason": "ok"}],
                        "explanation": "Verified.", "share_text": "Verified."}

        cfg = Config(use_calibration=True, abstain_below=0.9)  # threshold higher than 0.8
        calibrator = Calibrator(a=3.0, b=-1.0, abstain_below=0.9)
        pipe = Pipeline(cfg, llm=FakeFallbackLLM(), retriever=FakeRetriever(), cache=DiskCache(":memory:"))
        pipe.calibrator = calibrator

        res = pipe.check_claim("Paris is in France")
        self.assertEqual(res.provider, "openai")
        self.assertFalse(res.calibrated)
        self.assertEqual(res.confidence, 0.8)  # NOT calibrated by Platt scaling
        self.assertEqual(res.raw_confidence, 0.8)
        self.assertFalse(res.abstained)  # NOT abstained despite 0.8 < 0.9

    def test_legacy_cache_key_only_for_gemini(self):
        cache = DiskCache(":memory:")
        # Seed cache with legacy key format (no provider prefix)
        legacy_key = DiskCache.key("model-x", "generic", "prompt-abc", "")
        cache.set(legacy_key, {"result": "LEGACY_HIT"})

        # 1. When provider == 'gemini', legacy lookup succeeds
        cfg = Config(model="model-x")
        llm_gemini = LLM(cfg, cache)
        llm_gemini.provider = "gemini"
        with patch.object(llm_gemini, "_call") as mock_call:
            data = llm_gemini.json("prompt-abc")
            self.assertEqual(data, {"result": "LEGACY_HIT"})
            mock_call.assert_not_called()

        # 2. When provider == 'openai', legacy lookup is skipped and calls provider
        llm_openai = LLM(cfg, cache)
        llm_openai.provider = "openai"
        with patch.dict(os.environ, {"OPENAI_MODEL": "model-x"}):
            with patch.object(llm_openai, "_call", return_value={"result": "NEW_CALL"}) as mock_call:
                data2 = llm_openai.json("prompt-abc")
                self.assertEqual(data2, {"result": "NEW_CALL"})
                mock_call.assert_called_once()

    def test_fallback_retries_gemini_after_30_minutes(self):
        from truthlens.llm import LLM
        import time

        cfg = Config(allow_fallback=True)
        cache = DiskCache(":memory:")
        llm = LLM(cfg, cache)
        llm.provider = "openai"
        llm.fallback_cooldown = 1800

        # Less than 30 minutes: stays on openai
        llm._fallback_time = time.time() - 1000
        with patch.dict(os.environ, {"OPENAI_BASE_URL": "http://fake/v1", "OPENAI_MODEL": "m"}):
            with patch.object(llm, "_call_openai_compatible", return_value={"ok": True}):
                llm.json("prompt 1")
                self.assertEqual(llm.provider, "openai")

        # More than 30 minutes: resets to gemini
        llm._fallback_time = time.time() - 1801
        with patch.object(llm, "_call_gemini", return_value={"ok": True}) as mock_gemini:
            llm.json("prompt 2")
            self.assertEqual(llm.provider, "gemini")
            mock_gemini.assert_called_once()

    def test_image_input_does_not_fallback(self):
        from unittest.mock import patch
        from truthlens.llm import LLM, QuotaExhausted

        cfg = Config(allow_fallback=True)
        cache = DiskCache(":memory:")
        llm = LLM(cfg, cache)

        with patch.object(llm, "_call_gemini", side_effect=QuotaExhausted("daily quota")):
            with patch("requests.post") as mock_post:
                with self.assertRaises(RuntimeError) as ctx:
                    llm.json("read image", kind="image", image=(b"fake_image", "image/png"))
                self.assertIn("Gemini only", str(ctx.exception))
                mock_post.assert_not_called()

    def test_cache_keys_isolated_between_providers(self):
        k_gemini = DiskCache.key("gemini", "gemini-3.1-flash-lite", "plan", "prompt", "")
        k_openai = DiskCache.key("openai", "llama-3.1-8b", "plan", "prompt", "")
        self.assertNotEqual(k_gemini, k_openai)


class CLITests(unittest.TestCase):
    def test_cli_runs_and_prints_verdict(self):
        import contextlib
        import io
        from truthlens.__main__ import main

        fake_pipe = make({"plan": plan, "verify": verdict("SUPPORTED", 0.95)})
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(["Paris is in France"], pipeline=fake_pipe)

        output = buf.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("Claim: Paris is in France", output)
        self.assertIn("Verdict: SUPPORTED", output)
        self.assertIn("Confidence", output)
        self.assertIn("Forward-ready text:", output)
        self.assertIn("Verified.", output)

    def test_cli_uncalibrated_provider(self):
        import contextlib
        import io
        from truthlens.__main__ import main
        from truthlens.models import Result

        fake_pipe = MagicMock()
        fake_res = Result(
            claim="Fake claim",
            lang="en",
            label="REFUTED",
            confidence=0.85,
            raw_confidence=0.85,
            abstained=False,
            explanation="Fake explanation",
            share_text="Fake share text",
            subclaims=[],
            evidence=[],
            provider="openai",
            calibrated=False,
            model="llama-3.1-8b"
        )
        fake_pipe.check_claim.return_value = fake_res

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(["Fake claim"], pipeline=fake_pipe)

        output = buf.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("Verdict: REFUTED", output)
        self.assertIn("(Uncalibrated)", output)
        self.assertIn("Provider: openai (llama-3.1-8b)", output)

    def test_cli_empty_args_or_whitespace(self):
        import contextlib
        import io
        from truthlens.__main__ import main

        err_buf = io.StringIO()
        with contextlib.redirect_stderr(err_buf):
            code = main(["   "])
        self.assertEqual(code, 1)
        self.assertIn("Error: Empty claim provided", err_buf.getvalue())

    def test_cli_module_help(self):
        import subprocess
        res = subprocess.run(
            [sys.executable, "-m", "truthlens", "--help"],
            capture_output=True,
            text=True
        )
        self.assertEqual(res.returncode, 0)
        self.assertIn("TruthLens: Multilingual Fact-Checking CLI", res.stdout)


class FrontendTests(unittest.TestCase):
    def test_frontend_theme_exports_and_assets(self):
        from frontend import theme
        from truthlens.models import Result

        # Test branding and assets
        self.assertTrue(hasattr(theme, "brand"))
        self.assertTrue(hasattr(theme, "live_clock"))
        self.assertTrue(callable(theme.apply))
        self.assertIn("TruthLens", theme.brand())
        self.assertGreater(len(theme.LOGO_URI), 0)

        # Test verdict card with calibrated result
        res_cal = Result(
            claim="The sky is blue.",
            lang="en",
            label="SUPPORTED",
            confidence=0.92,
            raw_confidence=0.95,
            abstained=False,
            explanation="Atmospheric scattering.",
            share_text="Blue sky confirmed.",
            subclaims=[],
            evidence=[],
            api_calls=2,
            provider="gemini",
            calibrated=True,
        )
        card_html = theme.verdict_card(res_cal)
        self.assertIn("Supported", card_html)
        self.assertIn("The sky is blue.", card_html)
        self.assertIn("calibrated", card_html)

        # Test verdict card with uncalibrated fallback result (tests os.getenv safety)
        res_fallback = Result(
            claim="Earth is flat.",
            lang="en",
            label="REFUTED",
            confidence=0.95,
            raw_confidence=0.95,
            abstained=False,
            explanation="Earth is an oblate spheroid.",
            share_text="Refuted.",
            subclaims=[],
            evidence=[],
            api_calls=2,
            provider="groq",
            calibrated=False,
            model="",  # tests fallback to os.getenv without crashing
        )
        card_fb_html = theme.verdict_card(res_fallback)
        self.assertIn("Refuted", card_fb_html)
        self.assertIn("Answered by fallback model", card_fb_html)
        self.assertIn("uncalibrated", card_fb_html)

    def test_frontend_app_structure(self):
        frontend_app = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "app.py")
        self.assertTrue(os.path.exists(frontend_app))
        with open(frontend_app, encoding="utf-8") as f:
            content = f.read()
        self.assertIn("theme", content)
        self.assertIn("Pipeline", content)
        self.assertIn("set_page_config", content)

    def test_scripts_convert_fever_execution(self):
        import subprocess
        import tempfile
        import json
        import csv

        root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        script = os.path.join(root_dir, "scripts", "convert_fever.py")
        self.assertTrue(os.path.exists(script))

        with tempfile.TemporaryDirectory() as tmpdir:
            src_jsonl = os.path.join(tmpdir, "sample.jsonl")
            dst_csv = os.path.join(tmpdir, "out.csv")
            with open(src_jsonl, "w", encoding="utf-8") as f:
                f.write(json.dumps({"claim": "Sample test claim 1", "label": "SUPPORTS"}) + "\n")
                f.write(json.dumps({"claim": "Sample test claim 2", "label": "REFUTES"}) + "\n")

            res = subprocess.run(
                [sys.executable, script, src_jsonl, dst_csv, "--per-label", "1"],
                capture_output=True,
                text=True
            )
            self.assertEqual(res.returncode, 0)
            self.assertTrue(os.path.exists(dst_csv))
            with open(dst_csv, encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 2)

    def test_clean_project_structure_no_root_duplicates(self):
        root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        # Root must not contain duplicate app.py or assets folder
        self.assertFalse(os.path.exists(os.path.join(root_dir, "app.py")))
        self.assertFalse(os.path.exists(os.path.join(root_dir, "theme.py")))
        self.assertFalse(os.path.exists(os.path.join(root_dir, "assets")))

        # Dedicated directories must exist
        self.assertTrue(os.path.exists(os.path.join(root_dir, "frontend", "assets", "logo.svg")))
        self.assertTrue(os.path.exists(os.path.join(root_dir, "frontend", "assets", "favicon.png")))
        self.assertTrue(os.path.exists(os.path.join(root_dir, "docs", "REPORT.md")))
        self.assertTrue(os.path.exists(os.path.join(root_dir, "docs", "VIVA_QA.md")))
        self.assertTrue(os.path.exists(os.path.join(root_dir, "scripts", "convert_fever.py")))

    def test_frontend_uses_st_iframe_and_preserves_image_quota_message(self):
        root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root_dir, "frontend", "theme.py"), encoding="utf-8") as f:
            theme_src = f.read()
        self.assertNotIn("components.html", theme_src)
        self.assertIn("st.iframe", theme_src)

        with open(os.path.join(root_dir, "frontend", "app.py"), encoding="utf-8") as f:
            app_src = f.read()
        self.assertIn("allow_fallback_hint=False", app_src)
        self.assertIn("gemini only", app_src)

    def test_gemini_429_after_retries_raises_quota_exhausted(self):
        from unittest.mock import MagicMock, patch
        from truthlens.llm import LLM, QuotaExhausted

        cfg = Config(min_gap=0.0, allow_fallback=False)
        llm = LLM(cfg, DiskCache(":memory:"))
        fake_client = MagicMock()
        fake_client.models.generate_content.side_effect = RuntimeError("429 RESOURCE_EXHAUSTED")
        llm._client = fake_client

        with patch("time.sleep"):
            with self.assertRaises(QuotaExhausted):
                llm._call_gemini("prompt", image=None, retries=2)

    def test_ad_urls_filtered_in_web_retrieval(self):
        r = Retriever(Config(sources="web"), DiskCache(":memory:"))
        class FakeDDGSWithAds:
            def text(self, q, max_results=8):
                return [
                    {"title": "Ad spam", "href": "https://www.bing.com/aclick?ld=abc", "body": "Buy now"},
                    {"title": "Google ad", "href": "https://www.googleadservices.com/pagead/aclk", "body": "Ad"},
                    {"title": "Real page", "href": "https://en.wikipedia.org/wiki/Test", "body": "Real fact"},
                ]
        sys.modules["ddgs"] = type("mod", (), {"DDGS": FakeDDGSWithAds})()
        ev = r._web("test ad filter")
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0].url, "https://en.wikipedia.org/wiki/Test")

    def test_evidence_strength_and_gemini_raw_card(self):
        from frontend import theme
        from truthlens.models import Result

        # 1. Pipeline with use_calibration=False marks calibrated=False
        p = make({"plan": plan, "verify": verdict("SUPPORTED", 0.85)}, use_calibration=False)
        r = p.check_claim("Paris is in France")
        self.assertFalse(r.calibrated)
        self.assertEqual(r.provider, "gemini")

        # 2. Gemini raw result must NOT show fallback badge
        card = theme.verdict_card(r)
        self.assertNotIn("Answered by fallback model", card)
        self.assertIn("Evidence strength", card)
        self.assertIn("raw", card)

        # 3. Evidence strength distinguishes strong cited vs empty evidence
        empty_res = Result(claim="x", lang="en", label="NOT_ENOUGH_INFO", confidence=0.0,
                           raw_confidence=0.0, abstained=False, explanation="", share_text="",
                           subclaims=[], evidence=[])
        self.assertEqual(theme.evidence_strength(empty_res), 0.0)
        strong_ev = [
            Evidence("Fact 1", "https://who.int/1", "WHO", "web", score=0.85, credibility=1.0),
            Evidence("Fact 2", "https://reuters.com/1", "Reuters", "web", score=0.80, credibility=0.9),
        ]
        strong_res = Result(claim="x", lang="en", label="SUPPORTED", confidence=0.9,
                            raw_confidence=0.9, abstained=False, explanation="", share_text="",
                            subclaims=[SubResult("x", "SUPPORTED", 0.9, {0: "supports", 1: "supports"})],
                            evidence=strong_ev)
        self.assertGreater(theme.evidence_strength(strong_res), 0.85)

    def test_planner_polarity_guard_preserves_negation(self):
        def bad_plan(_):
            return {"lang": "en", "claims": [{
                "claim": "Pythagoras wasn't a philosopher.",
                "subclaims": ["Pythagoras was a philosopher."],
                "queries_en": ["Pythagoras philosopher"],
                "queries_orig": [],
            }]}
        p = make({"plan": bad_plan, "verify": verdict("REFUTED", 0.95, stance="refutes")}, use_debate=False)
        # In extract=False (check_claim)
        pc_single = p._plan("Pythagoras wasn't a philosopher.", False, 1)[0]
        self.assertEqual(pc_single.subclaims, ["Pythagoras wasn't a philosopher."])
        # In extract=True (analyze / web UI)
        pc_extract = p._plan("Pythagoras wasn't a philosopher.", True, 3)[0]
        self.assertEqual(pc_extract.subclaims, ["Pythagoras wasn't a philosopher."])

    def test_list_wrapped_json_responses_are_parsed(self):
        # Gemini occasionally wraps a valid JSON object inside a 1-element list
        p = make({
            "plan": lambda _: [{"lang": "en", "claims": [{"claim": "Sky is blue.", "subclaims": ["Sky is blue."], "queries_en": ["sky color"], "queries_orig": []}]}],
            "verify": lambda _: [{"subclaims": [{"id": 0, "label": "SUPPORTED", "confidence": 0.88, "stances": {"0": "supports"}, "reason": "Confirmed"}], "explanation": "Valid explanation.", "share_text": "Valid share."}],
            "image": lambda _: [{"text": "Extracted meme text", "lang": "en"}],
        }, use_debate=False)
        r = p.check_claim("Sky is blue.")
        self.assertEqual(r.label, "SUPPORTED")
        self.assertAlmostEqual(r.raw_confidence, 0.88)
        self.assertEqual(r.explanation, "Valid explanation.")
        self.assertEqual(p.extract_from_image(b"img"), "Extracted meme text")

    def test_verdict_card_renders_evidence_grounding_bar(self):
        from frontend import theme
        p = make({"plan": plan, "verify": verdict("SUPPORTED", 0.92)}, use_calibration=False)
        r = p.check_claim("Paris is in France")
        card = theme.verdict_card(r)
        self.assertIn("Evidence grounding", card)
        self.assertIn("Evidence strength", card)
        self.assertIn("92%", card)
        self.assertIn("raw", card)

    def test_frontend_defaults_platt_calibration_off(self):
        from streamlit.testing.v1 import AppTest
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        old_demo = os.environ.get("TRUTHLENS_DEMO")
        os.environ["TRUTHLENS_DEMO"] = "1"
        try:
            at = AppTest.from_file(os.path.join(root, "frontend", "app.py"), default_timeout=15)
            at.run()
            self.assertEqual(len(at.exception), 0)
            toggles = {t.label: t for t in at.sidebar.toggle}
            self.assertFalse(toggles["Conservative confidence score"].value)
            self.assertFalse(toggles["Say 'Not sure' when uncertain"].value)
            self.assertTrue(toggles["Say 'Not sure' when uncertain"].disabled)
            src_box = at.sidebar.selectbox[0]
            self.assertEqual(src_box.value, "both")
            self.assertIn("Both", src_box.options)
        finally:
            if old_demo is None:
                os.environ.pop("TRUTHLENS_DEMO", None)
            else:
                os.environ["TRUTHLENS_DEMO"] = old_demo

    def test_custom_openai_provider_as_primary_and_rate_limit_isolation(self):
        from unittest.mock import MagicMock, patch
        from truthlens.llm import LLM, _reserve_slot

        # Different user API keys never throttle each other
        w1 = _reserve_slot("gemini", "user-key-alpha", 5.0)
        w2 = _reserve_slot("gemini", "user-key-beta", 5.0)
        self.assertEqual(w1, 0.0)
        self.assertEqual(w2, 0.0)

        # User can pick any OpenAI-compatible provider directly (e.g. Groq / OpenRouter) without Gemini key
        cfg = Config(
            provider="openai",
            openai_api_key="gsk_test_user_key",
            openai_base_url="https://api.groq.com/openai/v1",
            openai_model="llama-3.3-70b-versatile",
            min_gap=0.0,
        )
        llm = LLM(cfg, DiskCache(":memory:"))
        fake_resp = MagicMock()
        fake_resp.status_code = 200
        fake_resp.json.return_value = {"choices": [{"message": {"content": '{"ok": true}'}}]}
        with patch("requests.post", return_value=fake_resp) as mock_post:
            out = llm.json("test custom provider")
        self.assertEqual(out, {"ok": True})
        self.assertEqual(llm.provider, "openai")
        self.assertEqual(llm.current_model, "llama-3.3-70b-versatile")
        self.assertIn("https://api.groq.com/openai/v1/chat/completions", mock_post.call_args[0][0])
        self.assertEqual(mock_post.call_args[1]["headers"]["Authorization"], "Bearer gsk_test_user_key")

    def test_concurrent_diskcache_wal_threads(self):
        import tempfile
        from concurrent.futures import ThreadPoolExecutor

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "concurrent.sqlite")
            cache = DiskCache(db_path)

            def worker(idx):
                k = DiskCache.key("worker", idx)
                cache.set(k, {"idx": idx})
                return cache.get(k)

            try:
                with ThreadPoolExecutor(max_workers=8) as ex:
                    results = list(ex.map(worker, range(40)))
                self.assertEqual([r["idx"] for r in results], list(range(40)))
            finally:
                cache.close()

    def test_frontend_top_line_missing_key_and_byok_flow(self):
        from streamlit.testing.v1 import AppTest

        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        old_pub = os.environ.get("TRUTHLENS_PUBLIC_BYOK")
        old_demo = os.environ.get("TRUTHLENS_DEMO")
        os.environ["TRUTHLENS_PUBLIC_BYOK"] = "1"
        os.environ.pop("TRUTHLENS_DEMO", None)
        try:
            at = AppTest.from_file(os.path.join(root, "frontend", "app.py"), default_timeout=15)
            at.run()
            self.assertEqual(len(at.exception), 0)
            rendered = "\n".join(m.value for m in at.markdown)
            self.assertIn("API key not added", rendered)
            # Key inputs remain hidden until user clicks Add API Key
            self.assertEqual(len(at.text_input), 0)

            add_btn = [b for b in at.button if b.label == "Add API Key"][0]
            add_btn.click().run()
            self.assertGreaterEqual(len(at.text_input), 1)

            # User adds a custom Groq key inside the opened drawer
            at.selectbox[0].select("Groq").run()
            at.text_input[0].input("gsk_user_1234567890abcd").run()
            save_btn = [b for b in at.button if b.label == "Apply"][0]
            save_btn.click().run()
            rendered_after = "\n".join(m.value for m in at.markdown)
            self.assertIn("API key active", rendered_after)
            self.assertIn("Groq", rendered_after)
            # Drawer collapses automatically after applying
            self.assertEqual(len(at.text_input), 0)
        finally:
            if old_pub is None:
                os.environ.pop("TRUTHLENS_PUBLIC_BYOK", None)
            else:
                os.environ["TRUTHLENS_PUBLIC_BYOK"] = old_pub
            if old_demo is not None:
                os.environ["TRUTHLENS_DEMO"] = old_demo

    def test_anthropic_native_provider_and_presets(self):
        from unittest.mock import MagicMock, patch
        from truthlens.llm import LLM
        from frontend.app import PROVIDER_PRESETS

        self.assertGreaterEqual(len(PROVIDER_PRESETS), 14)
        for name, cfg_preset in PROVIDER_PRESETS.items():
            self.assertIn(cfg_preset["backend"], ("gemini", "openai", "anthropic"), msg=name)
            self.assertTrue(cfg_preset["default_model"], msg=name)

        cfg = Config(
            provider="anthropic",
            api_key="sk-ant-test-key",
            openai_base_url="https://api.anthropic.com/v1",
            openai_model="claude-3-5-haiku-latest",
            min_gap=0.0,
        )
        llm = LLM(cfg, DiskCache(":memory:"))
        fake_resp = MagicMock()
        fake_resp.status_code = 200
        fake_resp.json.return_value = {"content": [{"type": "text", "text": '{"ok": true}'}]}
        with patch("requests.post", return_value=fake_resp) as mock_post:
            out = llm.json("test anthropic prompt")
        self.assertEqual(out, {"ok": True})
        self.assertEqual(mock_post.call_args[0][0], "https://api.anthropic.com/v1/messages")
        self.assertEqual(mock_post.call_args[1]["headers"]["x-api-key"], "sk-ant-test-key")
        with self.assertRaises(RuntimeError) as ctx:
            llm.json("ocr", kind="image", image=(b"img", "image/png"))
        self.assertIn("Gemini only", str(ctx.exception))

    def test_public_seo_site_has_zero_streamlit_branding(self):
        root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        pub = os.path.join(root_dir, "public")
        for fname in ("index.html", "robots.txt", "sitemap.xml", "manifest.webmanifest", "app.js", "styles.css"):
            self.assertTrue(os.path.exists(os.path.join(pub, fname)), msg=fname)
        with open(os.path.join(pub, "index.html"), encoding="utf-8") as f:
            html_src = f.read()
        self.assertNotIn("streamlit", html_src.lower())
        self.assertIn("application/ld+json", html_src)
        self.assertIn("FAQPage", html_src)
        self.assertIn("Add API Key", html_src)

    def test_server_serialize_result(self):
        import server
        p = make({"plan": plan, "verify": verdict("SUPPORTED", 0.91)}, use_calibration=False)
        res = p.check_claim("Paris is in France")
        payload = server._serialize_result(res)
        self.assertEqual(payload["label"], "SUPPORTED")
        self.assertGreater(payload["evidence_strength"], 0.7)


if __name__ == "__main__":
    unittest.main()
