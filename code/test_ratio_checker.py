import unittest
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ratio_checker import check_jats_xml_bytes


def wrap_xml(body_xml, title="Clinical study", abstract="Patients were analyzed.", pub_year="2023", refs_xml=""):
    return (
        f"<article><front><article-meta>"
        f"<title-group><article-title>{title}</article-title></title-group>"
        f"<pub-date><year>{pub_year}</year></pub-date>"
        f"<abstract><p>{abstract}</p></abstract>"
        f"</article-meta></front><body>{body_xml}</body>"
        f"<back><ref-list>{refs_xml}</ref-list></back></article>"
    ).encode("utf-8")


class TestRatioChecker(unittest.TestCase):
    def test_sci_notation_p_not_truncated(self):
        xml = wrap_xml(
            "<p>Association was strong (OR = 1.85, 95% CI 1.55–2.21, p = 0.66 × 10−36) and "
            "(HR = 2.10, 95% CI 1.70–2.60, p = 0.55 × 10−10). Also t(120) = 4.50, p = 0.12 × 10−4.</p>"
        )
        self.assertEqual(check_jats_xml_bytes(xml)["findings"], [])

    def test_meta_analysis_unlabeled_p_het_suppressed(self):
        xml = wrap_xml(
            "<p>Pooled HR = 1.69 (95% CI 1.24–2.31, P = 0.674) and null HR = 0.93 (95% CI 0.83–1.04, P = 0.0001).</p>"
            "<table-wrap><label>Table 2</label><caption><p>Meta-analysis results</p></caption>"
            "<table><thead><tr><th>Subgroup</th><th>HR (95% CI)</th><th>P</th><th>I2 (%)</th></tr></thead>"
            "<tbody><tr><td>All</td><td>1.99 (1.31–3.02)</td><td>0.519</td><td>0.00</td></tr></tbody></table></table-wrap>",
            title="Systematic review and meta-analysis of survival",
        )
        self.assertEqual(check_jats_xml_bytes(xml)["findings"], [])

    def test_parent_header_p_pairing_no_cross_steal(self):
        xml = wrap_xml(
            "<table-wrap><label>Table 4</label><caption><p>Models</p></caption>"
            "<table><thead>"
            "<tr><th rowspan='2'>Var</th><th colspan='2'>Model A</th><th colspan='2'>Model B</th></tr>"
            "<tr><th>P</th><th>OR (95% CI)</th><th>P</th><th>OR (95% CI)</th></tr></thead>"
            "<tbody><tr><td>X</td><td>0.007</td><td>2.94 (1.34–6.47)</td><td>0.92</td><td>0.85 (0.033–21.27)</td></tr></tbody></table></table-wrap>"
        )
        self.assertEqual(check_jats_xml_bytes(xml)["findings"], [])

    def test_p_greater_than_one_stacked_and_ragged_no_fp(self):
        xml_fp = wrap_xml(
            "<table-wrap><label>Table 4</label><caption><p>Stacked</p></caption>"
            "<table><thead><tr><th rowspan='2'>Var</th><th>PFS</th></tr><tr><th>HR (95% CI)</th></tr><tr><th>P value</th></tr></thead>"
            "<tbody><tr><td>A</td><td>0.02</td></tr><tr><td>B</td><td>0.15</td></tr><tr><td>C</td><td>0.40</td></tr><tr><td>D</td><td>1.682</td></tr></tbody></table></table-wrap>"
            "<table-wrap><label>Table 2</label><caption><p>Ragged</p></caption>"
            "<table><thead><tr><th>Var</th><th>HR</th><th>95% CI</th><th>P value</th></tr></thead>"
            "<tbody>"
            "<tr><td>A</td><td>1.10</td><td>0.90–1.34</td><td>0.30</td></tr>"
            "<tr><td>B</td><td>1.20</td><td>0.95–1.51</td><td>0.12</td></tr>"
            "<tr><td>C</td><td>1.30</td><td>1.01–1.67</td><td>0.04</td></tr>"
            "<tr><td>1.37</td><td>1.04–1.80</td><td>0.01</td></tr>"
            "</tbody></table></table-wrap>"
        )
        self.assertEqual(check_jats_xml_bytes(xml_fp)["findings"], [])

        xml_tp = wrap_xml(
            "<table-wrap><label>Table 1</label><caption><p>Clean P col</p></caption>"
            "<table><thead><tr><th>Var</th><th>P-value</th></tr></thead>"
            "<tbody>"
            "<tr><td>A</td><td>0.032</td></tr>"
            "<tr><td>B</td><td>0.415</td></tr>"
            "<tr><td>C</td><td>0.812</td></tr>"
            "<tr><td>D</td><td>4.21</td></tr>"
            "</tbody></table></table-wrap>"
        )
        self.assertEqual(check_jats_xml_bytes(xml_tp)["findings"][0]["flags"], ["P_GREATER_THAN_ONE"])

    def test_binary_pct_sum_row_pct_no_fp_vs_true_tp(self):
        xml_row_pct = wrap_xml(
            "<table-wrap><label>Table 1</label><caption><p>Demographics</p></caption>"
            "<table><thead><tr><th>Sex</th><th>Group A (N=5879)</th><th>Group B (N=5395)</th></tr></thead>"
            "<tbody>"
            "<tr><td>Male</td><td>2586 (54%)</td><td>2243 (46%)</td></tr>"
            "<tr><td>Female</td><td>3293 (51%)</td><td>3152 (49%)</td></tr>"
            "</tbody></table></table-wrap>"
        )
        self.assertEqual(check_jats_xml_bytes(xml_row_pct)["findings"], [])

        xml_col_tp = wrap_xml(
            "<table-wrap><label>Table 1</label><caption><p>Demographics</p></caption>"
            "<table><thead><tr><th>Var</th><th>Total (N=100)</th></tr></thead>"
            "<tbody>"
            "<tr><td>HTN</td><td>30 (30.0%)</td></tr>"
            "<tr><td>DM</td><td>20 (20.0%)</td></tr>"
            "<tr><td>CAD</td><td>10 (10.0%)</td></tr>"
            "<tr><td>Male</td><td>55 (65.0%)</td></tr>"
            "<tr><td>Female</td><td>45 (45.0%)</td></tr>"
            "</tbody></table></table-wrap>"
        )
        flags = [fl for f in check_jats_xml_bytes(xml_col_tp)["findings"] for fl in f["flags"]]
        self.assertIn("BINARY_PCT_SUM_IMPOSSIBLE", flags)

    def test_subgroup_sum_mean_sd_no_fp(self):
        xml = wrap_xml(
            "<table-wrap><label>Table 1</label><caption><p>Baseline</p></caption>"
            "<table><thead><tr><th>Feature</th><th>Overall, n (%) N = 100</th><th>Arm A, n (%) N = 40</th><th>Arm B, n (%) N = 60</th></tr></thead>"
            "<tbody><tr><td>Age, Mean (SD)</td><td>60 (7)</td><td>60 (7)</td><td>63 (5)</td></tr></tbody></table></table-wrap>"
        )
        self.assertEqual(check_jats_xml_bytes(xml)["findings"], [])

    def test_arr_removed_and_heart_rate_guarded(self):
        xml = wrap_xml(
            "<p>Annualized relapse rate ARR = 0.08 (95% CI 0.33–0.48). "
            "Resting heart rate in bpm was HR = 72.0 (95% CI 70.0–78.0).</p>"
        )
        self.assertEqual(check_jats_xml_bytes(xml)["findings"], [])

    def test_tortured_and_llm_guards(self):
        xml_nhs = wrap_xml(
            "<p>Children with profound learning disability living near irregular forest patches were assessed.</p>",
            title="Pediatric neurodevelopment",
        )
        res_nhs = check_jats_xml_bytes(xml_nhs)
        self.assertEqual(res_nhs["text_signals"]["tortured_phrases"], [])

        xml_ai_eval = wrap_xml(
            "<p>The model replied: As an AI language model, my knowledge cutoff prevents this.</p>",
            title="Evaluation of ChatGPT and large language models in oncology",
        )
        res_ai = check_jats_xml_bytes(xml_ai_eval)
        self.assertEqual(res_ai["text_signals"]["llm_leaks"], [])

        xml_true_leak = wrap_xml(
            "<p>We analyzed bosom peril cohorts with counterfeit consciousness. Certainly! Here is the revised paragraph.</p>",
            title="Retrospective cohort of breast carcinoma",
        )
        res_leak = check_jats_xml_bytes(xml_true_leak)
        self.assertIn("bosom peril", res_leak["text_signals"]["tortured_phrases"])
        self.assertIn("certainly! here is the revised", res_leak["text_signals"]["llm_leaks"])

    def test_statcheck_cox2_and_corr_pct_no_fp(self):
        xml = wrap_xml(
            "<p>Gene COX2(2) = 0.45, p = 0.001. T(30) = 0.12, p = 0.002. "
            "Coefficient of determination R2 = 5.4%. Pearson's r = 3.21 × 10−2.</p>"
        )
        self.assertEqual(check_jats_xml_bytes(xml)["findings"], [])

    def test_conditional_survival_and_all_frac_no_fp(self):
        xml = wrap_xml(
            "<p>The 1-, 3-, and 5-year conditional overall survival rates were 62.4%, 68.1%, and 74.2%.</p>"
            "<table-wrap><label>Table 3</label><caption><p>Overall survival</p></caption>"
            "<table><thead><tr><th>Group</th><th>1-year OS (%)</th><th>3-year OS (%)</th></tr></thead>"
            "<tbody><tr><td>Rare</td><td>0.8%</td><td>0.9%</td></tr></tbody></table></table-wrap>"
        )
        self.assertEqual(check_jats_xml_bytes(xml)["findings"], [])

    def test_multiclass_and_cross_cohort_no_fp(self):
        xml = wrap_xml(
            "<table-wrap><label>Table 4</label><caption><p>Multi-class classification performance</p></caption>"
            "<table><thead><tr><th>Class</th><th>Sensitivity</th><th>Specificity</th><th>Accuracy</th></tr></thead>"
            "<tbody><tr><td>Class 1</td><td>82.0%</td><td>85.0%</td><td>93.5%</td></tr></tbody></table></table-wrap>"
        )
        self.assertEqual(check_jats_xml_bytes(xml)["findings"], [])

    def test_xref_not_concatenated_to_number(self):
        xml = wrap_xml(
            "<p>OR = 1.25<xref ref-type='bibr'>1</xref> (95% CI 1.00–1.56).</p>"
        )
        res = check_jats_xml_bytes(xml)
        self.assertEqual(res["findings"], [])
        self.assertEqual(res["n_ratio_tuples"], 1)

    def test_new_axes_z_caliper_dataset_iclac_future_refs(self):
        xml = wrap_xml(
            "<sec><title>Materials and Methods</title>"
            "<p>Using NHANES and Mendelian randomization data, HR = 1.40 (95% CI 1.00–1.96). "
            "Cells BGC-823 were cultured.</p></sec>",
            title="NHANES and Mendelian randomization study",
            pub_year="2023",
            refs_xml="<ref><mixed-citation><year>2022</year></mixed-citation></ref><ref><mixed-citation><year>2028</year></mixed-citation></ref>",
        )
        res = check_jats_xml_bytes(xml, pub_year=2023)
        self.assertIn("NHANES", res["dataset_tags"])
        self.assertIn("MENDELIAN_RAND", res["dataset_tags"])
        self.assertIn("BGC-823", res["iclac_cells"])
        self.assertEqual(res["future_refs"], 1)
        self.assertEqual(sum(res["z_bins"]), 1)

    def test_unicode_hyphen_meta_analysis(self):
        xml = wrap_xml(
            "<p>Pooled HR = 1.69 (95% CI 1.24–2.31, P = 0.674).</p>",
            title="Prognostic impact: a meta\u2010analysis",
        )
        self.assertEqual(check_jats_xml_bytes(xml)["findings"], [])

    def test_doc_nonparam_ipcw_and_no_chisquare_oversuppression(self):
        xml_ipcw = wrap_xml(
            "<p>We used IPCW Cox models.</p>"
            "<table-wrap><label>Table 2</label><caption><p>Cox</p></caption>"
            "<table><thead><tr><th>Var</th><th>HR (95% CI)</th></tr></thead>"
            "<tbody><tr><td>A</td><td>0.72 (0.29–120.24)</td></tr></tbody></table></table-wrap>"
        )
        self.assertEqual(check_jats_xml_bytes(xml_ipcw)["findings"], [])

        xml_chisq_recall = wrap_xml(
            "<sec><title>Methods</title><p>Categorical variables were compared using chi-square and Kaplan-Meier log-rank tests.</p></sec>"
            "<p>Pooled HR = 2.50 (95% CI 1.50–3.50).</p>"
        )
        flags = [fl for f in check_jats_xml_bytes(xml_chisq_recall)["findings"] for fl in f["flags"]]
        self.assertIn("LINEAR_POOLING_AMGM_VIOLATION", flags)

    def test_trailing_multigroup_interaction_p_no_fp(self):
        xml = wrap_xml(
            "<table-wrap><label>Table 3</label><caption><p>Subgroups</p></caption>"
            "<table><thead><tr><th>Var</th><th>White OR (95% CI)</th><th>Black OR (95% CI)</th><th>Other OR (95% CI)</th><th>P</th></tr></thead>"
            "<tbody><tr><td>Visit</td><td>1.19 (1.17–1.21)</td><td>1.16 (1.12–1.20)</td><td>1.17 (1.13–1.21)</td><td>0.329</td></tr></tbody></table></table-wrap>"
        )
        self.assertEqual(check_jats_xml_bytes(xml)["findings"], [])

    def test_pvalue_row_and_auc_header_no_fp(self):
        xml = wrap_xml(
            "<table-wrap><label>Table 2</label><caption><p>Diagnostic test</p></caption>"
            "<table><thead><tr><th>Model</th><th>Sensitivity</th><th>Specificity</th><th>Accuracy</th></tr></thead>"
            "<tbody><tr><td>P-value of comparison</td><td>0.317</td><td>0.943</td><td>0.086</td></tr></tbody></table></table-wrap>"
            "<table-wrap><label>Table 3</label><caption><p>ROC</p></caption>"
            "<table><thead><tr><th>Model</th><th>Sensitivity</th><th>Specificity</th><th>Accuracy (AUC)</th></tr></thead>"
            "<tbody><tr><td>M1</td><td>0.65</td><td>0.70</td><td>0.83 (0.71–0.95)</td></tr></tbody></table></table-wrap>"
        )
        self.assertEqual(check_jats_xml_bytes(xml)["findings"], [])

    def test_multipair_row_pct_no_fp(self):
        xml = wrap_xml(
            "<table-wrap><label>Table 1</label><caption><p>Two cohorts</p></caption>"
            "<table><thead><tr><th>Var</th><th>A1 (N=5568)</th><th>A2 (N=5568)</th><th>B1 (N=3850)</th><th>B2 (N=3850)</th></tr></thead>"
            "<tbody>"
            "<tr><td>X1</td><td>1000 (18.0%)</td><td>1000 (18.0%)</td><td>700 (18.2%)</td><td>700 (18.2%)</td></tr>"
            "<tr><td>X2</td><td>1200 (21.6%)</td><td>1200 (21.6%)</td><td>800 (20.8%)</td><td>800 (20.8%)</td></tr>"
            "<tr><td>X3</td><td>1500 (26.9%)</td><td>1500 (26.9%)</td><td>900 (23.4%)</td><td>900 (23.4%)</td></tr>"
            "<tr><td>Male</td><td>5246 (94.2%)</td><td>322 (5.8%)</td><td>3376 (90.0%)</td><td>474 (10.0%)</td></tr>"
            "<tr><td>Female</td><td>2000 (50.0%)</td><td>2000 (50.0%)</td><td>1900 (50.0%)</td><td>1900 (50.0%)</td></tr>"
            "</tbody></table></table-wrap>"
        )
        self.assertEqual(check_jats_xml_bytes(xml)["findings"], [])

    def test_iclac_no_hep2_u937_and_epub_ppub_future_ref(self):
        xml = wrap_xml(
            "<sec><title>Methods</title><p>ANA was tested on HEp-2 slides and U-937 monocytes were stimulated.</p></sec>"
            "<sec><title>Discussion</title><p>Prior studies used SMMC-7721 cells.</p></sec>",
            pub_year="2019",
            refs_xml="<ref><mixed-citation><year>2019</year></mixed-citation></ref>",
        )
        res = check_jats_xml_bytes(xml, pub_year=2016)
        self.assertEqual(res["iclac_cells"], [])
        self.assertEqual(res["future_refs"], 0)

    def test_rrr_not_flagged_as_rr(self):
        xml = wrap_xml(
            "<table-wrap><label>Table 2</label><caption><p>Efficacy</p></caption>"
            "<table><thead><tr><th>Arm</th><th>Relative Risk Reduction % (95% CI)</th></tr></thead>"
            "<tbody><tr><td>Drug vs placebo</td><td>71.3 (51.7–82.9)</td></tr></tbody></table></table-wrap>"
        )
        self.assertEqual(check_jats_xml_bytes(xml)["findings"], [])

    def test_core_tp_checks_still_fire(self):
        xml = wrap_xml(
            "<p>ROC AUC = 0.91 (95% CI: 0.72–0.85). Chi2(2) = 1.10, p = 0.004. "
            "HR = 0.55 (95% CI 1.20–2.40). "
            "The 1-, 3-, and 5-year overall survival rates were 80.0%, 65.0%, and 72.0%.</p>"
            "<table-wrap><label>Table 4</label><caption><p>Binary diagnostic test</p></caption>"
            "<table><thead><tr><th>Model</th><th>Sensitivity</th><th>Specificity</th><th>Accuracy</th></tr></thead>"
            "<tbody><tr><td>M1</td><td>82.0%</td><td>85.0%</td><td>93.5%</td></tr></tbody></table></table-wrap>"
        )
        flags = {fl for f in check_jats_xml_bytes(xml)["findings"] for fl in f["flags"]}
        self.assertTrue({"AUC_OUT_OF_CI", "STATCHECK_DECISION_ERROR", "OUT_OF_BOUNDS", "SURVIVAL_INCREASES_WITH_TIME", "DIAGNOSTIC_ACC_OUTSIDE_SENS_SPEC"}.issubset(flags))


if __name__ == "__main__":
    unittest.main()
