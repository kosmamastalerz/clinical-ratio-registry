import gzip
import json
import math
import os


BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(BASE_DIR, "data")


def cmh_stratified(strata):
    num = den = wp1 = wp2 = wtot = 0.0
    for k1, n1, k2, n2 in strata:
        n = n1 + n2
        if n <= 1 or n1 == 0 or n2 == 0:
            continue
        k = k1 + k2
        e2 = n2 * k / n
        v2 = (n1 * n2 * k * (n - k)) / (n * n * (n - 1))
        num += (k2 - e2)
        den += v2
        w = (n1 * n2) / n
        wp1 += w * (k1 / n1)
        wp2 += w * (k2 / n2)
        wtot += w
    z = num / math.sqrt(den) if den > 0 else 0.0
    pv = math.erfc(abs(z) / math.sqrt(2.0))
    return wp1 / max(wtot, 1e-9), wp2 / max(wtot, 1e-9), z, pv


def main():
    summary = json.load(open(os.path.join(DATA_DIR, "summary_523k.json"), encoding="utf-8"))
    denom = json.load(open(os.path.join(DATA_DIR, "journal_year_denominators_523k.json"), encoding="utf-8"))

    n_tuples = 0
    n_instances = 0
    pmcs = set()
    with gzip.open(os.path.join(DATA_DIR, "findings_523k.jsonl.gz"), "rt", encoding="utf-8") as gz:
        for line in gz:
            rec = json.loads(line)
            n_tuples += 1
            n_instances += len(rec["flags"])
            pmcs.add(rec["pmcid"])

    assert n_tuples == summary["total_error_tuples"]
    assert n_instances == summary["total_flag_instances"]
    assert len(pmcs) == summary["flagged_papers"]

    jt = denom["journal_year_total"]
    jr = denom["journal_year_ratios"]
    jc = denom["journal_year_flagged_papers"]
    jrf = denom["journal_year_ratio_errors"]
    jzb = denom["journal_year_z_below"]
    jza = denom["journal_year_z_above"]
    qt = denom["journal_25_26_q1q3_total"]
    qr = denom["journal_25_26_q1q3_ratios"]
    qc = denom["journal_25_26_q1q3_flagged_papers"]
    qrf = denom["journal_25_26_q1q3_ratio_errors"]
    qzb = denom["journal_25_26_q1q3_z_below"]
    qza = denom["journal_25_26_q1q3_z_above"]

    s_pre_post = []
    s_25_26 = []
    s_q1q3 = []
    s_r25_26 = []
    s_rq1q3 = []
    s_d1 = []
    s_d2 = []
    s_d3 = []

    for jn in jt:
        n1 = sum(jt[jn].get(str(y), 0) for y in range(2016, 2023))
        k1 = sum(jc.get(jn, {}).get(str(y), 0) for y in range(2016, 2023))
        n2 = sum(jt[jn].get(str(y), 0) for y in range(2023, 2026))
        k2 = sum(jc.get(jn, {}).get(str(y), 0) for y in range(2023, 2026))
        if n1 >= 10 and n2 >= 10:
            s_pre_post.append((k1, n1, k2, n2))

        n25, k25 = jt[jn].get("2025", 0), jc.get(jn, {}).get("2025", 0)
        n26, k26 = jt[jn].get("2026", 0), jc.get(jn, {}).get("2026", 0)
        if n25 >= 10 and n26 >= 10:
            s_25_26.append((k25, n25, k26, n26))

        nq25, kq25 = qt.get(jn, {}).get("2025", 0), qc.get(jn, {}).get("2025", 0)
        nq26, kq26 = qt.get(jn, {}).get("2026", 0), qc.get(jn, {}).get("2026", 0)
        if nq25 >= 10 and nq26 >= 10:
            s_q1q3.append((kq25, nq25, kq26, nq26))

        r25, rf25 = jr.get(jn, {}).get("2025", 0), jrf.get(jn, {}).get("2025", 0)
        r26, rf26 = jr.get(jn, {}).get("2026", 0), jrf.get(jn, {}).get("2026", 0)
        if r25 >= 50 and r26 >= 50:
            s_r25_26.append((rf25, r25, rf26, r26))

        rq25, rfq25 = qr.get(jn, {}).get("2025", 0), qrf.get(jn, {}).get("2025", 0)
        rq26, rfq26 = qr.get(jn, {}).get("2026", 0), qrf.get(jn, {}).get("2026", 0)
        if rq25 >= 50 and rq26 >= 50:
            s_rq1q3.append((rfq25, rq25, rfq26, rq26))

        a1 = sum(jza.get(jn, {}).get(str(y), 0) for y in range(2016, 2023))
        b1 = sum(jzb.get(jn, {}).get(str(y), 0) for y in range(2016, 2023))
        a2 = sum(jza.get(jn, {}).get(str(y), 0) for y in range(2023, 2026))
        b2 = sum(jzb.get(jn, {}).get(str(y), 0) for y in range(2023, 2026))
        if (a1 + b1) >= 10 and (a2 + b2) >= 10:
            s_d1.append((a1, a1 + b1, a2, a2 + b2))

        a25, b25 = jza.get(jn, {}).get("2025", 0), jzb.get(jn, {}).get("2025", 0)
        a26, b26 = jza.get(jn, {}).get("2026", 0), jzb.get(jn, {}).get("2026", 0)
        if (a25 + b25) >= 10 and (a26 + b26) >= 10:
            s_d2.append((a25, a25 + b25, a26, a26 + b26))

        aq25, bq25 = qza.get(jn, {}).get("2025", 0), qzb.get(jn, {}).get("2025", 0)
        aq26, bq26 = qza.get(jn, {}).get("2026", 0), qzb.get(jn, {}).get("2026", 0)
        if (aq25 + bq25) >= 10 and (aq26 + bq26) >= 10:
            s_d3.append((aq25, aq25 + bq25, aq26, aq26 + bq26))

    iclac_s = []
    for jn, ym in denom["iclac_journal_year_total"].items():
        for yr_s, ni in ym.items():
            ki = denom["iclac_journal_year_flagged"].get(jn, {}).get(yr_s, 0)
            nt = jt.get(jn, {}).get(yr_s, 0)
            kt = jc.get(jn, {}).get(yr_s, 0)
            if ni >= 1 and (nt - ni) >= 1:
                iclac_s.append((kt - ki, nt - ni, ki, ni))

    m_pre = cmh_stratified(s_pre_post)
    m_25_26 = cmh_stratified(s_25_26)
    m_q1q3 = cmh_stratified(s_q1q3)
    m_r25 = cmh_stratified(s_r25_26)
    m_rq = cmh_stratified(s_rq1q3)
    m_d1 = cmh_stratified(s_d1)
    m_d2 = cmh_stratified(s_d2)
    m_d3 = cmh_stratified(s_d3)
    m_ic = cmh_stratified(iclac_s)

    print(f"Papers scanned: {summary['total_papers']:,} | Extracted ratios: {summary['total_ratios']:,}")
    print(f"Flagged papers: {len(pmcs):,} ({100*len(pmcs)/summary['total_papers']:.3f}%) | Error tuples: {n_tuples:,} | Rule instances: {n_instances:,}")
    print(f"CMH Per-Paper 2016-22 vs 2023-25 [{len(s_pre_post)} j]: {100*m_pre[0]:.3f}% -> {100*m_pre[1]:.3f}% (z={m_pre[2]:.3f}, p={m_pre[3]:.4f})")
    print(f"CMH Per-Paper 2025 vs 2026 [{len(s_25_26)} j]: {100*m_25_26[0]:.3f}% -> {100*m_25_26[1]:.3f}% (z={m_25_26[2]:.3f}, p={m_25_26[3]:.3e})")
    print(f"CMH Per-Paper Q1-Q3 [{len(s_q1q3)} j]: {100*m_q1q3[0]:.3f}% -> {100*m_q1q3[1]:.3f}% (z={m_q1q3[2]:.3f}, p={m_q1q3[3]:.3e})")
    print(f"CMH Ratio-Norm 2025 vs 2026 [{len(s_r25_26)} j]: {1000*m_r25[0]:.2f}/1k -> {1000*m_r25[1]:.2f}/1k (z={m_r25[2]:.3f}, p={m_r25[3]:.3e})")
    print(f"CMH Ratio-Norm Q1-Q3 [{len(s_rq1q3)} j]: {1000*m_rq[0]:.2f}/1k -> {1000*m_rq[1]:.2f}/1k (z={m_rq[2]:.3f}, p={m_rq[3]:.3e})")
    print(f"CMH Discontinuity 16-22 vs 23-25 [{len(s_d1)} j]: {m_d1[0]/(1-m_d1[0]):.3f}x -> {m_d1[1]/(1-m_d1[1]):.3f}x (z={m_d1[2]:.3f}, p={m_d1[3]:.4f})")
    print(f"CMH Discontinuity 2025 vs 2026 [{len(s_d2)} j]: {m_d2[0]/(1-m_d2[0]):.3f}x -> {m_d2[1]/(1-m_d2[1]):.3f}x (z={m_d2[2]:.3f}, p={m_d2[3]:.4f})")
    print(f"CMH Discontinuity Q1-Q3 [{len(s_d3)} j]: {m_d3[0]/(1-m_d3[0]):.3f}x -> {m_d3[1]/(1-m_d3[1]):.3f}x (z={m_d3[2]:.3f}, p={m_d3[3]:.4f})")
    print(f"CMH ICLAC Journal x Year [{len(iclac_s)} strata]: non-ICLAC={100*m_ic[0]:.2f}% vs ICLAC={100*m_ic[1]:.2f}% (z={m_ic[2]:.3f}, p={m_ic[3]:.4f})")
    print("ALL_REPRODUCTION_CHECKS_PASSED")


if __name__ == "__main__":
    main()
