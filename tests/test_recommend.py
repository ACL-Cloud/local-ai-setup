import json
import os
import re
import unittest

from local_ai_setup import catalog, recommend as r

from .machines import CPU_64GB, LAPTOP_8GB, M3PRO_18GB, RTX3060_16GB, RTX4090_32GB, machine


LANGS = {"en", "fr", "de", "es", "it", "pt", "ru"}


def by_tag(result):
    return {x["tag"]: x for x in result["results"]}


class CatalogTest(unittest.TestCase):
    def test_catalog_is_valid(self):
        data = catalog.load()
        self.assertEqual(data["last_updated"], "2026-12-08")
        self.assertGreaterEqual(len(data["models"]), 25)
        for m in data["models"]:
            self.assertEqual(set(m["note"]), LANGS, m["tag"])
            for lang, text in m["note"].items():
                self.assertTrue(text.strip(), "%s: empty %s note" % (m["tag"], lang))

    def test_ui_strings_match_english(self):
        path = os.path.join(os.path.dirname(catalog.CATALOG_PATH), "static", "i18n.js")
        with open(path, encoding="utf-8") as fh:
            src = fh.read()
        tables = {}
        for lang in LANGS:
            start = src.index("\n    %s: {\n" % lang)
            body = src[start:src.index("\n    }", start)]
            tables[lang] = dict(re.findall(r'^ {6}"([^"]+)": "((?:[^"\\]|\\.)*)",?$', body, re.M))
        self.assertGreater(len(tables["en"]), 100)
        for lang, table in tables.items():
            self.assertEqual(set(table), set(tables["en"]), lang)
            for key, text in table.items():
                self.assertEqual(sorted(re.findall(r"\{\w+\}", text)),
                                 sorted(re.findall(r"\{\w+\}", tables["en"][key])), "%s %s" % (lang, key))

    def test_moe_flags(self):
        moe = {m["tag"] for m in catalog.models() if m["moe"]}
        for tag in ("qwen3.6:35b-a3b", "gemma4:26b-a4b", "gpt-oss:latest", "qwen3.5:122b-a10b"):
            self.assertIn(tag, moe)
        self.assertNotIn("qwen3.5:27b", moe)

    def test_validate_rejects_bad_entries(self):
        good = catalog.load()
        bad = json.loads(json.dumps(good))
        bad["models"][0]["uses"] = ["dancing"]
        with self.assertRaises(ValueError):
            catalog.validate(bad)
        dup = json.loads(json.dumps(good))
        dup["models"].append(dict(dup["models"][0]))
        with self.assertRaises(ValueError):
            catalog.validate(dup)

    def test_normalize(self):
        self.assertEqual(catalog.normalize_tag("gemma4"), "gemma4:latest")
        self.assertIsNotNone(catalog.get("gpt-oss"))
        self.assertIsNone(catalog.get("nope:1b"))


class BudgetTest(unittest.TestCase):
    def test_apple_unified(self):
        b = r.machine_budget(M3PRO_18GB)
        self.assertTrue(b["unified"])
        self.assertAlmostEqual(b["gpu_gb"], 12.6)
        self.assertEqual(b["gpu_bw"], 150)

    def test_cpu_only(self):
        b = r.machine_budget(LAPTOP_8GB)
        self.assertEqual(b["gpu_gb"], 0)
        self.assertEqual(b["ram_gb"], 6.0)

    def test_multi_gpu_sums_vram(self):
        hw = machine(64, [("nvidia", "NVIDIA GeForce RTX 3090", 24), ("nvidia", "NVIDIA GeForce RTX 3090", 24)])
        b = r.machine_budget(hw)
        self.assertEqual(b["gpu_count"], 2)
        self.assertGreater(b["gpu_gb"], 43)

    def test_integrated_gpu_ignored(self):
        hw = machine(16)
        hw["gpus"] = [{"vendor": "intel", "name": "Intel UHD 770", "vram_gb": 2, "discrete": False}]
        self.assertEqual(r.machine_budget(hw)["gpu_gb"], 0)

    def test_unknown_ram_still_answers(self):
        hw = machine(None)
        res = r.recommend(hw)
        self.assertIn("ram_unknown", res["budget"]["notes"])
        self.assertIsNotNone(res["best"])

    def test_hybrid_models_slower_without_avx2(self):
        tags = by_tag(r.recommend(machine(16, avx2=False)))
        # qwen3.5:0.8b measured at 8 tok/s where qwen3:0.6b does 27 (Xeon E5, no AVX2).
        self.assertLess(tags["qwen3.5:0.8b"]["tokens_per_s"], tags["qwen3:0.6b"]["tokens_per_s"] / 2)

    def test_no_avx2_slows_cpu(self):
        self.assertLess(r.machine_budget(machine(16, avx2=False))["cpu_bw"], r.machine_budget(machine(16))["cpu_bw"])


class RankingTest(unittest.TestCase):
    def test_8gb_no_gpu(self):
        res = r.recommend(LAPTOP_8GB)
        best = res["best"]
        self.assertEqual(best["fit"], r.FIT_CPU)
        self.assertLessEqual(best["download_gb"], 2)
        self.assertGreaterEqual(best["tokens_per_s"], r.TARGET_TOKS)
        tags = by_tag(res)
        self.assertEqual(tags["qwen3.5:27b"]["fit"], r.FIT_TOO_BIG)
        self.assertEqual(tags["gpt-oss:latest"]["fit"], r.FIT_TOO_BIG)
        for x in res["results"]:
            self.assertNotEqual(x["fit"], r.FIT_GPU)

    def test_16gb_rtx3060(self):
        res = r.recommend(RTX3060_16GB)
        tags = by_tag(res)
        self.assertEqual(tags["qwen3.5:latest"]["fit"], r.FIT_GPU)
        self.assertEqual(tags["gemma4:12b"]["fit"], r.FIT_GPU)
        self.assertEqual(tags["gpt-oss:latest"]["fit"], r.FIT_SPLIT)
        self.assertEqual(tags["qwen3.6:35b-a3b"]["fit"], r.FIT_TOO_BIG)
        # A MoE that is split between GPU and RAM still reads fast enough to win on quality.
        self.assertEqual(res["best"]["tag"], "gemma4:26b-a4b")
        self.assertEqual(res["best"]["fit"], r.FIT_SPLIT)
        self.assertIsNotNone(res["best"]["num_gpu"])
        # A dense model split the same way is slow and ranks below the full-GPU ones.
        order = [x["tag"] for x in res["results"]]
        self.assertEqual(tags["qwen3.5:27b"]["speed"], "slow")
        self.assertLess(order.index("gemma4:12b"), order.index("qwen3.5:27b"))

    def test_32gb_rtx4090(self):
        res = r.recommend(RTX4090_32GB)
        tags = by_tag(res)
        self.assertEqual(res["best"]["tag"], "qwen3.8:latest")
        self.assertEqual(res["best"]["fit"], r.FIT_GPU)
        self.assertIsNone(res["best"]["num_gpu"])
        self.assertEqual(tags["qwen3.6:27b"]["fit"], r.FIT_GPU)
        self.assertEqual(tags["gpt-oss:120b"]["fit"], r.FIT_TOO_BIG)
        self.assertIn(res["best"]["speed"], ("fast", "good"))

    def test_m3_pro_18gb(self):
        res = r.recommend(M3PRO_18GB)
        tags = by_tag(res)
        self.assertEqual(res["best"]["fit"], r.FIT_GPU)
        self.assertEqual(res["best"]["tag"], "gemma4:latest")
        self.assertGreaterEqual(res["best"]["tokens_per_s"], r.TARGET_TOKS)
        self.assertEqual(tags["qwen3.5:latest"]["fit"], r.FIT_GPU)
        self.assertEqual(tags["qwen3.6:27b"]["fit"], r.FIT_TOO_BIG)
        self.assertIsNone(tags["qwen3.5:latest"]["num_gpu"])

    def test_64gb_cpu_only_meets_speed_target(self):
        res = r.recommend(CPU_64GB)
        self.assertGreaterEqual(res["best"]["tokens_per_s"], r.TARGET_TOKS)
        self.assertEqual(res["best"]["fit"], r.FIT_CPU)

    def test_64gb_cpu_only_lower_target_prefers_moe(self):
        res = r.recommend(CPU_64GB, min_tps=8)
        self.assertTrue(res["best"]["moe"])
        self.assertEqual(res["best"]["fit"], r.FIT_CPU)
        self.assertEqual(res["best"]["tag"], "qwen3.6:35b-a3b")
        tags = by_tag(res)
        # Dense 27B fits in RAM but is slow on CPU, so it ranks below the MoE models.
        self.assertEqual(tags["qwen3.6:27b"]["fit"], r.FIT_CPU)
        self.assertEqual(tags["qwen3.6:27b"]["speed"], "slow")
        order = [x["tag"] for x in res["results"]]
        self.assertLess(order.index("gpt-oss:latest"), order.index("qwen3.6:27b"))

    def test_use_filters(self):
        coding = r.recommend(RTX4090_32GB, use="coding")
        self.assertTrue(all("coding" in x["uses"] for x in coding["results"]))
        emb = r.recommend(LAPTOP_8GB, use="embeddings")
        self.assertEqual({x["tag"] for x in emb["results"]}, {"qwen3-embedding:0.6b", "nomic-embed-text:latest"})
        default = r.recommend(LAPTOP_8GB)
        self.assertFalse(any("embeddings" in x["uses"] for x in default["results"]))
        vision = r.recommend(M3PRO_18GB, use="vision")
        self.assertTrue(all("vision" in x["uses"] for x in vision["results"]))

    def test_all_filter_best_is_a_chat_model(self):
        res = r.recommend(CPU_64GB, use="all")
        self.assertIn("chat", res["best"]["uses"])

    def test_nothing_fits(self):
        tiny = machine(2)
        res = r.recommend(tiny, use="coding")
        self.assertIsNone(res["best"])

    def test_disk_space_matters(self):
        res = r.recommend(machine(64, disk=5))
        self.assertTrue(res["best"]["disk_ok"])
        self.assertLessEqual(res["best"]["download_gb"], 4)

    def test_too_big_sorted_smallest_first(self):
        res = r.recommend(LAPTOP_8GB)
        big = [x["memory_gb"] for x in res["results"] if x["fit"] == r.FIT_TOO_BIG]
        self.assertEqual(big, sorted(big))


class ParameterTest(unittest.TestCase):
    def test_num_ctx_full_gpu_is_capped(self):
        m = catalog.get("qwen3.5:4b")
        rec = r.evaluate(m, RTX4090_32GB)
        self.assertEqual(rec["fit"], r.FIT_GPU)
        self.assertEqual(rec["num_ctx"], 32768)

    def test_num_ctx_shrinks_when_memory_is_tight(self):
        m = catalog.get("deepseek-r1:14b")  # heavy KV cache
        rec = r.evaluate(m, RTX3060_16GB)
        self.assertEqual(rec["fit"], r.FIT_GPU)
        self.assertEqual(rec["num_ctx"], 4096)
        self.assertLessEqual(rec["memory_gb"], r.machine_budget(RTX3060_16GB)["gpu_gb"])

    def test_num_ctx_respects_model_max(self):
        m = catalog.get("nomic-embed-text")
        self.assertEqual(r.evaluate(m, RTX4090_32GB)["num_ctx"], 2048)

    def test_num_ctx_cpu_cap_and_user_cap(self):
        m = catalog.get("qwen3.5:2b")
        self.assertEqual(r.evaluate(m, CPU_64GB)["num_ctx"], 8192)
        self.assertEqual(r.evaluate(m, RTX4090_32GB, max_ctx=16384)["num_ctx"], 16384)

    def test_num_ctx_steps(self):
        self.assertEqual(r._step_down(70000), 65536)
        self.assertEqual(r._step_down(100), r.MIN_CTX)

    def test_num_gpu_partial(self):
        m = catalog.get("gpt-oss:latest")
        budget = r.machine_budget(RTX3060_16GB)
        rec = r.evaluate(m, RTX3060_16GB)
        self.assertEqual(rec["fit"], r.FIT_SPLIT)
        layers = m["layers"] + 1
        self.assertGreater(rec["num_gpu"], 0)
        self.assertLess(rec["num_gpu"], layers)
        weights = m["download_gb"] * r.OVERHEAD
        self.assertLessEqual(rec["num_gpu"] * weights / layers, budget["gpu_gb"])

    def test_num_gpu_zero_on_cpu_and_none_on_full_gpu(self):
        self.assertEqual(r.evaluate(catalog.get("qwen3.5:4b"), LAPTOP_8GB)["num_gpu"], 0)
        self.assertIsNone(r.evaluate(catalog.get("qwen3.5:4b"), RTX3060_16GB)["num_gpu"])

    def test_model_parameters(self):
        rec = r.evaluate(catalog.get("gpt-oss:latest"), RTX3060_16GB)
        params = r.model_parameters(rec)
        self.assertEqual(set(params), {"num_ctx", "num_gpu"})
        rec = r.evaluate(catalog.get("qwen3.5:4b"), RTX3060_16GB)
        self.assertEqual(set(r.model_parameters(rec)), {"num_ctx"})

    def test_memory_grows_with_context(self):
        m = catalog.get("qwen3:4b")
        self.assertGreater(r.memory_needed_gb(m, 32768), r.memory_needed_gb(m, 4096) + 3)

    def test_custom_name(self):
        self.assertEqual(r.custom_model_name("qwen3.5:latest"), "qwen3.5-local:latest")
        self.assertEqual(r.custom_model_name("gemma4"), "gemma4-local:latest")
        self.assertEqual(r.custom_model_name("gpt-oss:120b"), "gpt-oss-local:120b")

    def test_speed_classes(self):
        self.assertEqual(r.speed_class(50), "fast")
        self.assertEqual(r.speed_class(15), "good")
        self.assertEqual(r.speed_class(6), "usable")
        self.assertEqual(r.speed_class(2), "slow")

    def test_gpu_bandwidth_lookup(self):
        self.assertEqual(r.gpu_bandwidth({"name": "NVIDIA GeForce RTX 4060 Ti", "vendor": "nvidia"}), 288)
        self.assertEqual(r.gpu_bandwidth({"name": "NVIDIA GeForce RTX 4060", "vendor": "nvidia"}), 272)
        self.assertEqual(r.gpu_bandwidth({"name": "Some Future GPU", "vendor": "amd"}), 400)


if __name__ == "__main__":
    unittest.main()
