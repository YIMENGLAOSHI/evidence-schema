# -*- coding: utf-8 -*-
"""model_claims_check 回归：锚点必须触发、正面控制必须零误报（判据即资产）。"""
import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import model_claims_check as M


class AnchorRegression(unittest.TestCase):
    def test_sage_med_fires_all_three(self):
        got = sorted({f["judgment"] for f in M.audit(M.ANCHOR_SAGE_MED)})
        self.assertEqual(got, ["RIA-J-BENCHLEAK", "RIA-J-HEADLINE",
                               "RIA-J-LICENSE"])

    def test_radar_clean(self):
        self.assertEqual(M.audit(M.ANCHOR_RADAR), [])

    def test_vcc_decomposition_not_flagged(self):
        self.assertEqual(M.audit(M.ANCHOR_VCC), [])

    def test_non_headline_no_trigger(self):
        rec = {"id": "t", "product": "x", "release": {"claims_open": False},
               "claims": [{"text": "内部", "headline": False,
                           "public_benchmark_avg": {"n_benchmarks": 1,
                                                    "score": 1}}]}
        self.assertEqual(M.audit(rec), [])

    def test_license_only_fires_license(self):
        rec = {"id": "t2", "product": "y",
               "release": {"claims_open": True,
                           "weights_url": "http://x", "license": None},
               "evaluation": {"leakage_screening": {"declared": True}},
               "claims": [{"text": "开源", "headline": False}]}
        got = [f["judgment"] for f in M.audit(rec)]
        self.assertEqual(got, ["RIA-J-LICENSE"])

    # ---------------- RIA-J-JUDGECONFLICT ----------------
    def test_medgpt_fires_judge_and_endpoint(self):
        got = sorted({f["judgment"] for f in M.audit(M.ANCHOR_MEDGPT)})
        self.assertEqual(got, ["RIA-J-ENDPOINT", "RIA-J-JUDGECONFLICT"])

    def test_clean_control_no_new_flags(self):
        self.assertEqual(M.audit(M.ANCHOR_CLEAN), [])

    def test_family_helper(self):
        self.assertEqual(M._model_family("Claude Opus 4.7"), "claude")
        self.assertEqual(M._model_family("GPT-5.5"), "gpt")
        self.assertEqual(M._model_family("Gemini 3.1 Pro"), "gemini")
        self.assertIsNone(M._model_family("totally-unknown-model"))

    def test_declared_independence_suppresses(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False},
               "evaluation": {"judges": ["GPT-5.5"],
                              "compared_models": ["GPT-5.4"],
                              "judge_independence_declared": True},
               "claims": [{"text": "t", "headline": True}]}
        self.assertNotIn("RIA-J-JUDGECONFLICT",
                         [f["judgment"] for f in M.audit(rec)])

    def test_disjoint_families_no_flag(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False},
               "evaluation": {"judges": ["Qwen2.5-72B"],
                              "compared_models": ["Llama-3-70B", "GPT-4o"]},
               "claims": [{"text": "t", "headline": True}]}
        self.assertNotIn("RIA-J-JUDGECONFLICT",
                         [f["judgment"] for f in M.audit(rec)])

    # ---------------- RIA-J-ENDPOINT ----------------
    def _endpoint_rec(self, etype, declared):
        return {"id": "e", "product": "p", "release": {"claims_open": False},
                "evaluation": {"leakage_screening": {"declared": True}},
                "claims": [{"text": "胜过医生", "headline": True,
                            "superior_to_humans": True,
                            "endpoint": {"type": etype,
                                         "surrogate_declared": declared}}]}

    def test_surrogate_undeclared_fires(self):
        self.assertIn("RIA-J-ENDPOINT",
                      [f["judgment"] for f in M.audit(self._endpoint_rec("surrogate", False))])

    def test_surrogate_declared_passes(self):
        self.assertNotIn("RIA-J-ENDPOINT",
                         [f["judgment"] for f in M.audit(self._endpoint_rec("surrogate", True))])

    def test_patient_outcome_passes(self):
        self.assertNotIn("RIA-J-ENDPOINT",
                         [f["judgment"] for f in M.audit(self._endpoint_rec("patient_outcome", False))])

    def test_unknown_endpoint_no_flag(self):
        # 终点类型未登记 → 不猜测、不误报
        self.assertNotIn("RIA-J-ENDPOINT",
                         [f["judgment"] for f in M.audit(self._endpoint_rec(None, False))])


    def test_headline_threshold_boundary(self):
        # 衰减 50%（=阈值，非超过）不触发；51% 触发
        base = {"id": "t3", "product": "z",
                "release": {"claims_open": False},
                "evaluation": {"leakage_screening": {"declared": True}},
                "claims": [{"text": "均值领先", "headline": True,
                            "margin_ablation": {
                                "avg_margin": 4.0,
                                "ablations": [{"remove": "taskA",
                                               "margin": 4.0 * 0.5}],
                                "decomposition_declared_in_headline": False}}]}
        self.assertEqual([f["judgment"] for f in M.audit(base)], [])
        c = base["claims"][0]["margin_ablation"]["ablations"][0]["margin"]
        base["claims"][0]["margin_ablation"]["ablations"][0]["margin"] = c - 0.01
        self.assertIn("RIA-J-HEADLINE",
                      [f["judgment"] for f in M.audit(base)])


    # ---------------- RIA-J-TRUSTCHAIN ----------------
    def test_hxjk_fires_trustchain(self):
        got = [f["judgment"] for f in M.audit(M.ANCHOR_HXJK)]
        self.assertEqual(got, ["RIA-J-TRUSTCHAIN"])

    def test_trustchain_clean(self):
        self.assertEqual(M.audit(M.ANCHOR_TRUSTCLEAN), [])

    def test_trustchain_no_chain_key_no_fire(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False},
               "claims": [{"text": "有效性", "headline": True}]}
        self.assertNotIn("RIA-J-TRUSTCHAIN",
                         [f["judgment"] for f in M.audit(rec)])

    def test_trustchain_reconciled_suppresses(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False},
               "claims": [{"text": "有效性", "headline": True}],
               "data_trust_chain": {"mismatches": ["时间不一致"], "reconciled": True}}
        self.assertNotIn("RIA-J-TRUSTCHAIN",
                         [f["judgment"] for f in M.audit(rec)])

    # ---------------- 数字孪生/合成对照 三判据 ----------------
    def test_procva_fires_three_new(self):
        got = sorted({f["judgment"] for f in M.audit(M.ANCHOR_PROCVA)})
        self.assertEqual(got, ["RIA-J-COUNTERFACTUAL", "RIA-J-MODELTRANSPARENCY",
                               "RIA-J-REGSTATUS"])

    def test_twinclean_passes(self):
        self.assertEqual(M.audit(M.ANCHOR_TWINCLEAN), [])

    def test_counterfactual_declared_suppresses(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False},
               "claims": [{"text": "twin", "headline": True,
                           "synthetic_or_twin_control": True,
                           "control_design_declared": True}]}
        self.assertNotIn("RIA-J-COUNTERFACTUAL",
                         [f["judgment"] for f in M.audit(rec)])

    def test_regstatus_declared_suppresses(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False},
               "claims": [],
               "regulatory": {"claims_qualified": True, "status_declared": True}}
        self.assertNotIn("RIA-J-REGSTATUS",
                         [f["judgment"] for f in M.audit(rec)])

    def test_model_transparency_reproducible_passes(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False},
               "claims": [],
               "model_transparency": {"model_drives_claim": True,
                                      "spec_reproducible": True, "third_party_check": False}}
        self.assertNotIn("RIA-J-MODELTRANSPARENCY",
                         [f["judgment"] for f in M.audit(rec)])

    # ---------------- RIA-J-SHADOWDEF / RIA-J-METRICFLIP ----------------
    def test_shadowdef_fires(self):
        got = [f["judgment"] for f in M.audit(M.ANCHOR_SHADOW)]
        self.assertEqual(got, ["RIA-J-SHADOWDEF"])

    def test_shadowdef_declared_suppresses(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": [],
               "shadow_definition": {"present": True, "declared": True}}
        self.assertNotIn("RIA-J-SHADOWDEF", [f["judgment"] for f in M.audit(rec)])

    def test_metricflip_undeclared_fires(self):
        got = [f["judgment"] for f in M.audit(M.ANCHOR_METRICFLIP)]
        self.assertEqual(got, ["RIA-J-METRICFLIP"])

    def test_metricflip_disclosed_passes(self):
        self.assertEqual(M.audit(M.ANCHOR_METRICFLIP_DISCLOSED), [])

    # ---------------- RIA-J-ANCHOR 图谱回查（单一事实源） ----------------
    def test_anchor_reader_mirror_has_lk99(self):
        import anchor_lookup as AL
        node = AL.resolve(url="https://arxiv.org/abs/2307.12008")
        self.assertIsNotNone(node)
        self.assertTrue(node["verified"])

    def test_anchor_reader_mirror_resolve_miss(self):
        import anchor_lookup as AL
        self.assertIsNone(AL.resolve(url="https://nonexistent.example/zzz"))

    def test_anchor_null_verified_graph_confirms_ok(self):
        # verified 缺省 -> 回查镜像; matbench 在图谱 verified=true -> 不报 ANCHOR
        rec = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": [],
               "anchors": [{"kind": "url", "value": "matbench",
                            "url": "https://github.com/materialsproject/matbench",
                            "verified": None}]}
        self.assertNotIn("RIA-J-ANCHOR", [f["judgment"] for f in M.audit(rec)])

    def test_anchor_null_verified_graph_dead_fires(self):
        # 图谱回查为 False -> 触发 ANCHOR, 且标注"据 L0 图谱"
        orig = M._graph_status
        try:
            M._graph_status = lambda a: False
            rec = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": [],
                   "anchors": [{"kind": "url", "value": "ghost", "url": "http://x", "verified": None}]}
            flags = [f for f in M.audit(rec) if f["judgment"] == "RIA-J-ANCHOR"]
            self.assertEqual(len(flags), 1)
            self.assertIn("据 L0 图谱", flags[0]["detail"])
        finally:
            M._graph_status = orig

    def test_anchor_explicit_false_fires_without_graph(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": [],
               "anchors": [{"kind": "url", "value": "bad", "url": "http://x", "verified": False}]}
        flags = [f for f in M.audit(rec) if f["judgment"] == "RIA-J-ANCHOR"]
        self.assertEqual(len(flags), 1)
        self.assertNotIn("据 L0 图谱", flags[0]["detail"])


if __name__ == "__main__":
    unittest.main()
