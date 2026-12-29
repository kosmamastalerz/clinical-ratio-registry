import hashlib
import math
import re
import xml.etree.ElementTree as ET
from scipy import stats

Z95 = 1.959963984540054

NUM_TOK = r"[−-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
P_NUM_TOK = r"(?:\d+(?:\.\d+)?\s*[×x\*]\s*10\s*\^?\s*[−\-–]\s*\d+|0?\.\d+(?:[eE][−\-–]?\d+)?)(?!\d|\s*[×x\*]\s*10)"
P_CELL_NUM_TOK = r"(?:\d+(?:\.\d+)?\s*[×x\*]\s*10\s*\^?\s*[−\-–]\s*\d+|\d*\.\d+(?:[eE][−\-–]?\d+)?)(?!\d|\s*[×x\*]\s*10)"

METRIC_INLINE_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"(aHR|uHR|cHR|HR|AHR|aOR|uOR|cOR|OR|AOR|aRR|uRR|RR|[Hh]azard\s+[Rr]atio|[Oo]dds\s+[Rr]atio|[Rr]elative\s+[Rr]isk)"
    r"(?:\s*(?:=|of|was|:)\s*|\s+)"
    r"(" + NUM_TOK + r")"
    r"\s*(?:[,;]\s*|\(\s*)"
    r"(?:95\s*%\s*(?:CI|confidence\s+interval)\s*[:=,]?\s*)"
    r"(" + NUM_TOK + r")\s*(?:–|—|--|-|−|\bto\b|,\s+)\s*(" + NUM_TOK + r")\s*\)?"
    r"(?:\s*[,;]?\s*[pP]\s*(?:[- ]?value\s*)?([=<>≤≥])\s*(" + P_NUM_TOK + r"))?"
)

BAD_PRE_RATIO_RE = re.compile(
    r"(?:log|ln|90\s*%|99\s*%|IQR|interquartile|range|mean|median|SD|SE|β|beta|coef|heart\s+rate|respiratory\s+rate|mean\s+diff|risk\s+diff|WMD|SMD|aMD|absolute\s+risk|relapse\s+rate|risk\s+reduction)\s*$",
    re.IGNORECASE,
)

HEART_RATE_PARA_RE = re.compile(r"\b(heart\s+rate|beats?\s*(?:/|per)\s*min|bpm)\b", re.IGNORECASE)
RESP_RATE_PARA_RE = re.compile(r"\b(respiratory\s+rate|breaths?\s*(?:/|per)\s*min)\b", re.IGNORECASE)

DOC_NONPARAM_STRICT_RE = re.compile(
    r"\b(bootstrap(?:ped|ping)?|bca|bayesian|credible\s+interval|firth|profile\s+likelihood|ipcw)\b",
    re.IGNORECASE,
)

NONPARAM_CI_CTX_RE = re.compile(
    r"\b(bootstrap|bootstrapped|bca|bayesian|credible|cri|hdi|firth|exact|fisher|chi-?square|wilson|baptista|profile\s+likelihood|likelihood\s+ratio|lrt|score\s+test|penalized|monte\s+carlo|log-?rank|kaplan|mantel-?haenszel|ipcw)\b",
    re.IGNORECASE,
)

P_GUARD_CTX_RE = re.compile(
    r"\b(non-?inferior|equivalen|superiority|interaction|p\s+for\s+trend|p-?trend|heterogeneit|i2|i²|cochran|adjusted\s+p|bonferroni|holm|hochberg|fdr|benjamini|q-?value|q-?val|permutation|delong|auc|c-index|concordance)\b",
    re.IGNORECASE,
)

LINEAR_MIXED_HEADER_RE = re.compile(
    r"\b(aMD|WMD|SMD|MD|RD|ARR|RRR|β|beta|coef|diff|difference|change|delta|Δ|slope|mean|median|iqr|range|sd|se|90%|99%|log|ln|heart\s+rate|respiratory\s+rate|risk\s+reduction)\b",
    re.IGNORECASE,
)

FOOTER_ROW_RE = re.compile(
    r"\b(auc|auroc|c-index|c-statistic|concordance|aic|bic|pseudo|hosmer|goodness|omnibus|r-?squared|r2|r²|log-?likelihood|deviance|intercept|constant|total|overall)\b",
    re.IGNORECASE,
)

COMBINED_CELL_RE = re.compile(
    r"^\s*(" + NUM_TOK + r")\s*\(\s*(" + NUM_TOK + r")\s*(?:–|—|--|-|−|\bto\b|,\s+)\s*(" + NUM_TOK + r")\s*\)\s*$",
    re.IGNORECASE,
)

CI_CELL_RE = re.compile(
    r"^\s*[\(\[]?\s*(" + NUM_TOK + r")\s*(?:–|—|--|-|−|\bto\b|,\s+)\s*(" + NUM_TOK + r")\s*[\)\]]?\s*$",
    re.IGNORECASE,
)

NUM_CELL_RE = re.compile(r"^\s*([−-]?(?:\d{1,3}(?:,\d{3})+|\d+)\.\d+)\s*$")

P_CELL_RE = re.compile(
    r"^\s*(?:[pP]\s*)?([=<>≤≥])?\s*(" + P_CELL_NUM_TOK + r")\s*[\*†‡§]?\s*$"
)

STRICT_P_HEADER_RE = re.compile(
    r"^(?:p[\s\-_]?value|p[\s\-_]?val|pr\s*>|p\s*\(|p[\s\-_]?\(?value\)?|p-?values?|two-?sided\s+p)\b",
    re.IGNORECASE,
)

LOOSE_P_HEADER_RE = re.compile(
    r"(^p$|p[- ]?value|^p\s*\(|^p\s*[\*†‡]$|p[- ]?val)",
    re.IGNORECASE,
)

BAD_P_HEADER_RE = re.compile(
    r"(het|i2|i²|\bp_?h\b|p-het|egger|begg|trend|interact|sub|pub|bias|q-stat|cochran|bonferroni|adj|fdr|q-val|q\s+val|preval|penicill|phosph|potass|press|power|person|patient|percent|prop)",
    re.IGNORECASE,
)

STACKED_NON_P_HEADER_RE = re.compile(
    r"(?:\bhr\b|\bor\b|\brr\b|\bci\b|hazard|odds|ratio|mean|median|\bsd\b|\biqr\b|beta|coef|\bse\b|%|log10|stat|chi|score|\bn\s*=)",
    re.IGNORECASE,
)

N_HEADER_RE = re.compile(
    r"(?:\(\s*|\b)[nN]\s*=\s*(\d{1,3}(?:[,\s\u00a0\u2009]\d{3})+|\d{1,6})(?=\s*(?:\)|\]|,|;|$|[^0-9.,]))"
)

COUNT_PCT_STRICT_RE = re.compile(
    r"^\s*(\d{1,3}(?:[,\s\u00a0\u2009]\d{3})+|\d{1,6})\s*\(\s*(\d{1,4}(?:[.,]\d+)?)\s*(%?)\s*\)\s*$"
)

MEAN_SD_RE = re.compile(
    r"^\s*([−-]?\d+(?:\.\d+)?)\s*(?:±|\+/-|\+\s*/\s*-)\s*(\d+(?:\.\d+)?)\s*$"
)

CONT_ROW_EXCLUDE_RE = re.compile(
    r"\b(median|iqr|mean|sd|sem|se|min|mins|minute|hour|hr|day|week|month|year|mmhg|bpm|score|aspects|nihss|apache|sofa|time|door|needle|pressure|age|bmi|mg|mmol|nmol|umol|pg|ng|ml|dl|kg|cm|mm|ratio|index|rate|volume|size|diameter|length|concentration|level|density|duration|follow-?up|dose|creatinine|albumin|glucose|hba1c|hemoglobin|platelet|wbc|crp|cea|psa|bilirubin|ast|alt|egfr|fev1|fvc|dlco|tlc|vo2|lvef|predicted|change|increase|decrease|reduction|recovery|growth|rda|smr|sir|occupancy|intensity)\b",
    re.IGNORECASE,
)

PCT_CHANGE_CAP_RE = re.compile(
    r"(?:%\s*(?:of\s+)?(?:baseline|predicted|control|normal|change|increase|decrease|reduction|recovery|fev1|fvc|rda|target)|percent(?:age)?\s+(?:of\s+)?(?:baseline|predicted|change|recovery|rda))",
    re.IGNORECASE,
)

AUC_STRICT_CI_RE = re.compile(
    r"\b(?:AUROC|C-index|[Cc]-statistic|AUC)\s*(?:=|of|was|:)?\s*(0?\.\d+)"
    r"\s*(?:[,;]\s*|\(\s*)"
    r"(?:95\s*%\s*(?:CI|confidence\s+interval)\s*[:=,]?\s*)"
    r"(0?\.\d+|1\.\d+)\s*(?:–|—|--|-|−|\bto\b|,\s+)\s*(0?\.\d+|1\.\d+)\s*\)?"
)

PK_AUC_CTX_RE = re.compile(
    r"\b(mg|ug|µg|ng|pg|mmol|nmol|pmol|h/l|hr/l|h·|h\*|min/l|pharmacokinet|plasma|serum|clearance|cmax|tmax|half-life|bioavail|infusion|oral\s+dose|cortisol|insulin|glucose|ogtt|area\s+under\s+the\s+concentration|optimism-?corrected|shrinkage|cross-?validated)\b",
    re.IGNORECASE,
)

CORR_INLINE_RE = re.compile(
    r"(?<![A-Za-z0-9_])(Pearson'?s?\s*r|Spearman'?s?\s*(?:r|rho|ρ)|coefficient\s+of\s+determination\s*R[2²])\s*=\s*([−-]?\d+\.\d+)(?!\d|\s*(?:%|[×x\*]\s*10|[eE][−\-–]?\d))",
    re.IGNORECASE,
)

STAT_T_RE = re.compile(
    r"(?<![A-Za-z0-9_])t\s*\(\s*(\d+(?:\.\d+)?)\s*\)\s*=\s*([−-]?\d+\.\d+)\s*[,;(]\s*[pP]\s*([=<>≤≥])\s*(" + P_NUM_TOK + r")"
)

STAT_F_RE = re.compile(
    r"(?<![A-Za-z0-9_])F\s*\(\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*\)\s*=\s*(\d+\.\d+)\s*[,;(]\s*[pP]\s*([=<>≤≥])\s*(" + P_NUM_TOK + r")"
)

STAT_CHI2_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:χ2|chi2|chi-square|X2)\s*\(\s*(?:df\s*=\s*)?(\d+)(?:\s*,\s*[nN]\s*=\s*\d+)?\s*\)\s*=\s*(\d+\.\d+)\s*[,;(]\s*[pP]\s*([=<>≤≥])\s*(" + P_NUM_TOK + r")",
    re.IGNORECASE,
)

STAT_ADJ_CTX_RE = re.compile(
    r"\b(one-?tailed|one-?sided|bonferroni|holm|hochberg|fdr|benjamini|adjusted\s+p|q-?value|tukey|dunnett|scheffe|sidak|greenhouse-?geisser|huynh-?feldt)\b",
    re.IGNORECASE,
)

EXCEL_GENE_RE = re.compile(
    r"^((?:[1-9]|1[01])-Mar|(?:[1-9]|1[0-2]|14|15)-Sep|1-Dec|Mar-(?:[1-9]|1[01])|Sep-(?:[1-9]|1[0-2]|14|15))$"
)

ANY_DATE_CELL_RE = re.compile(
    r"^(?:\d{1,2}-(?:Jan|Feb|Apr|May|Jun|Jul|Aug|Oct|Nov)|(?:1[2-9]|2\d|3[01])-(?:Mar|Sep|Dec)|(?:Jan|Feb|Apr|May|Jun|Jul|Aug|Oct|Nov)-\d{1,2})$",
    re.IGNORECASE,
)

GENE_CONTEXT_RE = re.compile(
    r"\b(gene|genes|mRNA|protein|expression|mutation|transcript|RNA-seq|DEG|pathway|enrichment|proteomic|upregulated|downregulated|fold\s+change|log2FC)\b",
    re.IGNORECASE,
)

SIM_QC_CTX_RE = re.compile(
    r"\b(simulat|monte\s+carlo|phantom|calibrat|tolerance|synthetic|quality\s+control|\bqc\b|assay\s+validation|recovery\s+test|spiked)\b",
    re.IGNORECASE,
)

RCT_MARKER_RE = re.compile(
    r"\b(randomized\s+(?:controlled\s+|clinical\s+|phase\s+[iv0-9a-z]+\s+|double-?blind\s+|open-?label\s+)?trial|randomised\s+(?:controlled\s+|clinical\s+|phase\s+[iv0-9a-z]+\s+)?trial|randomly\s+assigned|randomly\s+allocated|placebo-controlled)\b",
    re.IGNORECASE,
)

METRIC_HEADER_CASE_RE = re.compile(
    r"(?:\b(?:a|u|c|A|U|C)?(?:HR|OR|RR)\b|\b[Hh]azard\s+[Rr]atio\b|\b[Oo]dds\s+[Rr]atio\b|\b[Rr]elative\s+[Rr]isk\b)"
)

SURV_TIME_HEADER_RE = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*[- ]?\s*(year|yr|month|mo)s?\b",
    re.IGNORECASE,
)

SURV_POS_CTX_RE = re.compile(
    r"\b(overall\s+survival|progression-?free\s+survival|disease-?free\s+survival|recurrence-?free\s+survival|relapse-?free\s+survival|cancer-?specific\s+survival|event-?free\s+survival|survival\s+rate|survival\s+probability|\bOS\b|\bPFS\b|\bDFS\b|\bRFS\b|\bCSS\b|\bEFS\b)\b",
    re.IGNORECASE,
)

SURV_NEG_CTX_RE = re.compile(
    r"\b(conditional|relative\s+survival|net\s+survival|mortality|death|incidence|recurrence\s+rate|relapse\s+rate|failure|cumulative\s+risk|hazard|complication|adverse|event\s+rate|cost|number|count|patients?\s+at\s+risk|sample|median|mean|auc|auroc|roc|c-index|sensitivity|specificity|calibration|brier)\b",
    re.IGNORECASE,
)

SURV_INLINE_3PT_RE = re.compile(
    r"\b(\d+)\s*[-,]?\s*,?\s*(\d+)\s*[-,]?\s*,?\s*and\s+(\d+)\s*[- ]?(year|yr|month|mo)\s+"
    r"(?:overall\s+survival|progression-?free\s+survival|disease-?free\s+survival|recurrence-?free\s+survival|cancer-?specific\s+survival|OS|PFS|DFS|RFS|CSS)\s+"
    r"(?:rates?\s+|probabilities?\s+)?(?:were|was|of)\s+"
    r"(\d{1,2}(?:\.\d+)?)\s*%?\s*,\s*(\d{1,2}(?:\.\d+)?)\s*%?\s*,?\s*and\s+(\d{1,2}(?:\.\d+)?)\s*%",
    re.IGNORECASE,
)

PCT_SURV_CELL_RE = re.compile(r"^\s*(\d{1,3}(?:\.\d+)?)\s*(%?)\s*$")
PCT_DIAG_CELL_RE = re.compile(r"^\s*(\d{1,3}(?:\.\d+)?)\s*(%?)(?:\s*\(.*\))?\s*$")

MULTICLASS_CTX_RE = re.compile(
    r"\b(multi-?class|multiclass|macro-?averag|micro-?averag|weighted\s+averag|one-?vs-?rest|ovr|3-class|4-class|5-class|class\s+[1-5]|per-class)\b",
    re.IGNORECASE,
)

SCALED_UNIT_RE = re.compile(
    r"\b(per\s+\d+|per\s+sd|per\s+standard\s+deviation|per\s+iqr|per\s+10|per\s+5|per\s+100|standardized\s+beta|std\.?\s*beta)\b",
    re.IGNORECASE,
)

TORTURED_PHRASES_RE = re.compile(
    r"\b("
    r"bosom\s+(?:peril|malignancy|tumor|tumour|carcinoma|disease)|"
    r"counterfeit\s+(?:consciousness|intelligence|neural)|"
    r"profound\s+neural\s+network|"
    r"irregular\s+(?:timberland|woodland)|"
    r"arbitrary\s+(?:timberland|woodland)|"
    r"colossal\s+information|"
    r"mean\s+squared\s+blunder|"
    r"bolster\s+vector\s+machine|"
    r"flag\s+to\s+clamor|"
    r"haphazardly\s+allotted|"
    r"gullible\s+bayes|"
    r"hereditary\s+calculation|"
    r"worldwide\s+positioning\s+framework|"
    r"vitality\s+utilization"
    r")\b",
    re.IGNORECASE,
)

LLM_LEAK_RE = re.compile(
    r"(?:"
    r"\bas\s+an\s+ai\s+language\s+model\b|"
    r"\bas\s+a\s+large\s+language\s+model\b|"
    r"\bi\s+apologize,?\s+but\s+as\s+an\s+ai\b|"
    r"\bregenerate\s+response\b|"
    r"\bcertainly!\s+here\s+is\s+(?:a|the)\s+(?:rewritten|revised|summary|draft)\b|"
    r"\bsure,\s+here\s+is\s+(?:a|the)\s+(?:rewritten|revised|summary|draft)\b|"
    r"\bmy\s+knowledge\s+cutoff\b"
    r")",
    re.IGNORECASE,
)

AI_META_TOPIC_RE = re.compile(
    r"\b(chatgpt|gpt-?3|gpt-?4|gpt-?5|large\s+language\s+model|llm|chatbot|generative\s+ai|ai-?generated|tortured\s+phrase|paper\s+mill|prompt\s+engineering|claude|gemini)\b",
    re.IGNORECASE,
)

DATASET_PATTERNS = {
    "NHANES": re.compile(r"\bNHANES\b|National\s+Health\s+and\s+Nutrition\s+Examination\s+Survey", re.IGNORECASE),
    "SEER": re.compile(r"\bSEER\b|Surveillance,?\s+Epidemiology,?\s+and\s+End\s+Results", re.IGNORECASE),
    "FAERS": re.compile(r"\bFAERS\b|FDA\s+Adverse\s+Event\s+Reporting\s+System", re.IGNORECASE),
    "MIMIC": re.compile(r"\bMIMIC-(?:III|IV)\b", re.IGNORECASE),
    "UK_BIOBANK": re.compile(r"\bUK\s+Biobank\b", re.IGNORECASE),
    "TCGA": re.compile(r"\bTCGA\b|The\s+Cancer\s+Genome\s+Atlas", re.IGNORECASE),
    "MENDELIAN_RAND": re.compile(r"\bMendelian\s+randomi[sz]ation\b", re.IGNORECASE),
}

ICLAC_CELLS_RE = re.compile(
    r"(?<![A-Za-z0-9\-])(BGC-?823|SGC-?7901|MGC-?803|BEL-?7402|SMMC-?7721|Chang\s+liver|L-?02\s+cells?|LO2\s+cells?|WISH\s+cells?|ECV-?304|HBL-?100|Eca-?109|INT-?407|KB\s+cells?)(?![A-Za-z0-9\-])"
)

ICLAC_GUARD_RE = re.compile(
    r"\b(misidentif|cross-?contaminat|iclac|hela\s+contaminat|cell\s+line\s+authenticat|str\s+profil)\b",
    re.IGNORECASE,
)


def clean_text(elem):
    parts = []
    def walk(node):
        tag = node.tag.split("}")[-1] if isinstance(node.tag, str) else ""
        if tag == "xref":
            return
        if tag in ("break", "p", "br"):
            parts.append(" ")
        if node.text:
            parts.append(node.text)
        for child in node:
            walk(child)
            if child.tail:
                parts.append(child.tail)
        if tag in ("break", "p", "br"):
            parts.append(" ")
    walk(elem)
    return " ".join("".join(parts).split())


def norm_num_str(s):
    return s.strip().replace("−", "-").replace("–", "-").replace(",", "")


def parse_int_sep(s):
    return int(re.sub(r"[,\s\u00a0\u2009]", "", s.strip()))


def decimals_of(num_str):
    s = norm_num_str(num_str)
    if "." not in s:
        return 0
    return len(s.split(".", 1)[1])


def rounding_bounds(num_str):
    s = norm_num_str(num_str)
    v = float(s)
    d = decimals_of(s)
    u = 0.5 * (10.0 ** (-d))
    return v - u, v + u, v, d


def parse_p_value_raw(op_str, p_str):
    if not p_str:
        return None, None, False
    s = p_str.strip().replace("−", "-").replace("–", "-").replace(" ", "").replace("^", "")
    m = re.match(r"^(\d*\.?\d+)[×x\*]10(-?\d+)$", s, re.IGNORECASE)
    if m:
        try:
            val = float(m.group(1)) * (10.0 ** int(m.group(2)))
        except (ValueError, OverflowError):
            return None, None, False
    else:
        try:
            val = float(s)
        except ValueError:
            return None, None, False
    op = op_str.strip() if op_str else "="
    if op == "≤":
        op = "<="
    elif op == "≥":
        op = ">="
    if val > 1.005:
        return op, val, True
    if val < 0.0:
        return None, None, False
    return op, val, False


def wald_p_bounds(l_lo, l_hi, u_lo, u_hi):
    p_vals = []
    for lv in (l_lo, l_hi):
        for uv in (u_lo, u_hi):
            if lv <= 0.0 or uv <= lv:
                continue
            se = (math.log(uv) - math.log(lv)) / (2.0 * Z95)
            if se <= 1e-12:
                continue
            mu = 0.5 * (math.log(lv) + math.log(uv))
            z = abs(mu) / se
            p_vals.append(math.erfc(z / math.sqrt(2.0)))
    if not p_vals:
        return None, None
    p_min = min(p_vals)
    p_max = max(p_vals)
    if (l_lo * u_lo) <= 1.0 <= (l_hi * u_hi):
        p_max = 1.0
    return p_min, p_max


def normalize_metric(s):
    if re.search(r"(?:[Hh]azard|\b[aucAUC]?HR\b)", s):
        return "HR"
    if re.search(r"(?:[Oo]dds|\b[aucAUC]?OR\b)", s):
        return "OR"
    return "RR"


def parent_of_header(full_header):
    if " | " not in full_header:
        return ""
    return full_header.rsplit(" | ", 1)[0].strip().lower()


def evaluate_ratio_tuple(est_s, l_s, u_s, p_op=None, p_val=None, p_raw="", nonparam_ctx=False, p_guard=False, is_meta=False, z_bins=None):
    e_lo, e_hi, e, _ = rounding_bounds(est_s)
    l_lo, l_hi, l, _ = rounding_bounds(l_s)
    u_lo, u_hi, u, _ = rounding_bounds(u_s)
    if abs(e) > 500.0 or abs(u) > 50000.0 or abs(l) > 500.0:
        return None
    if e <= 0.0 or l <= 0.0 or u <= 0.0:
        return None
    flags = []
    diag = {
        "est": e,
        "l": l,
        "u": u,
        "est_s": norm_num_str(est_s),
        "l_s": norm_num_str(l_s),
        "u_s": norm_num_str(u_s),
        "p_op": p_op,
        "p_val": p_val,
    }
    e_lo = max(1e-9, e_lo)
    l_lo = max(1e-9, l_lo)
    u_lo = max(1e-9, u_lo)
    if l_lo > u_hi + 1e-9:
        flags.append("INVERTED_CI")
        return flags, diag
    pw_min, pw_max = wald_p_bounds(l_lo, l_hi, u_lo, u_hi) if u > l else (None, None)
    if pw_min is not None:
        diag["p_wald_min"] = round(pw_min, 6)
        diag["p_wald_max"] = round(pw_max, 6)
    if u > l and e_hi >= l_lo and e_lo <= u_hi and z_bins is not None:
        se_mid = (math.log(u) - math.log(l)) / (2.0 * Z95)
        if se_mid > 1e-9:
            z_mid = abs(math.log(e)) / se_mid
            if 1.50 <= z_mid < 2.50:
                b_idx = int((z_mid - 1.50) / 0.02)
                if 0 <= b_idx < 50:
                    z_bins[b_idx] += 1
    if e_hi < l_lo - 1e-6 or e_lo > u_hi + 1e-6:
        flags.append("OUT_OF_BOUNDS")
        if (
            p_val is not None
            and p_raw
            and norm_num_str(est_s) == norm_num_str(p_raw)
            and pw_min is not None
            and abs(p_val - 0.5 * (pw_min + pw_max)) <= 0.02
        ):
            flags.append("P_COPYPASTE_INTO_EST")
    elif u > l:
        geom_lo = math.sqrt(l_lo * u_lo)
        geom_hi = math.sqrt(l_hi * u_hi)
        geom = math.sqrt(l * u)
        arith_lo = 0.5 * (l_lo + u_lo)
        arith_hi = 0.5 * (l_hi + u_hi)
        arith = 0.5 * (l + u)
        mid_log_lo = 0.5 * (math.log(l_lo) + math.log(u_lo))
        mid_log_hi = 0.5 * (math.log(l_hi) + math.log(u_hi))
        half_w_max = 0.5 * (math.log(u_hi) - math.log(l_lo))
        if e_lo > geom_hi:
            min_log_err = math.log(e_lo) - mid_log_hi
        elif e_hi < geom_lo:
            min_log_err = mid_log_lo - math.log(e_hi)
        else:
            min_log_err = 0.0
        min_rel_asym = min_log_err / max(half_w_max, 1e-9)
        diag["geom"] = round(geom, 4)
        diag["arith"] = round(arith, 4)
        diag["min_rel_log_asym"] = round(min_rel_asym, 4)
        if not nonparam_ctx:
            sparse_right_skew = (u / l) >= 50.0 and e < geom and min_rel_asym < 0.50
            if (u / l) >= 1.25 and min_rel_asym >= 0.30 and not sparse_right_skew:
                flags.append("LOG_ASYMMETRY_SEVERE")
            if (
                (u / l) >= 1.40
                and arith_lo > geom_hi
                and e_lo > geom_hi
                and e_hi >= arith_lo
                and e_lo <= arith_hi
                and (arith - geom) >= 0.02
                and min_rel_asym >= 0.06
                and ((e - geom) / max(arith - geom, 1e-9)) >= 0.85
            ):
                flags.append("LINEAR_POOLING_AMGM_VIOLATION")
        if (
            p_val is not None
            and p_raw
            and norm_num_str(est_s) == norm_num_str(p_raw)
            and min_rel_asym >= 0.25
            and pw_min is not None
            and abs(p_val - 0.5 * (pw_min + pw_max)) <= 0.02
        ):
            flags.append("P_COPYPASTE_INTO_EST")
    if p_val is not None and pw_min is not None and "OUT_OF_BOUNDS" not in flags and not p_guard:
        meta_has_geom_err = ("LINEAR_POOLING_AMGM_VIOLATION" in flags) or ("LOG_ASYMMETRY_SEVERE" in flags)
        if l_hi < 0.97 and u_lo > 1.03 and pw_min >= 0.12:
            if (p_op in ("=", "<", "<=")) and p_val <= 0.04:
                if (not is_meta) or meta_has_geom_err:
                    flags.append("CI_NULL_BUT_SIGNIFICANT_P")
        if not is_meta:
            if (l_lo > 1.03 or u_hi < 0.97) and pw_max <= 0.002:
                if (p_op in ("=", ">", ">=")) and p_val >= 0.12:
                    flags.append("CI_STRONG_BUT_NONSIG_P")
            if (
                not nonparam_ctx
                and p_op == "="
                and 1e-4 <= p_val <= 0.99
                and 1e-6 <= pw_min
                and pw_max <= 0.99
                and ((p_val < 0.05) != (pw_max < 0.05) or p_val < pw_min / 500.0 or p_val > pw_max * 500.0)
            ):
                z_rep = float(stats.norm.isf(p_val / 2.0))
                z_w_lo = float(stats.norm.isf(min(pw_max, 0.999999) / 2.0))
                z_w_hi = float(stats.norm.isf(max(pw_min, 1e-15) / 2.0))
                if (z_rep < z_w_lo - 2.0 or z_rep > z_w_hi + 2.0) and (p_val < pw_min / 100.0 or p_val > pw_max * 100.0):
                    flags.append("GROSS_WALD_P_MISMATCH")
    return flags, diag


def expand_table_grid(section_elem):
    grid = []
    span_flags = []
    raw_widths = []
    for r_idx, tr in enumerate(section_elem.findall("tr")):
        while len(grid) <= r_idx:
            grid.append([])
            span_flags.append([])
            raw_widths.append(0)
        c_idx = 0
        cells = [c for c in tr if c.tag in ("td", "th")]
        for cell in cells:
            while c_idx < len(grid[r_idx]) and grid[r_idx][c_idx] is not None:
                c_idx += 1
            try:
                rs = max(1, min(20, int(cell.attrib.get("rowspan", "1") or "1")))
            except ValueError:
                rs = 1
            try:
                cs = max(1, min(20, int(cell.attrib.get("colspan", "1") or "1")))
            except ValueError:
                cs = 1
            txt = clean_text(cell)
            for dr in range(rs):
                while len(grid) <= r_idx + dr:
                    grid.append([])
                    span_flags.append([])
                    raw_widths.append(0)
                for dc in range(cs):
                    while len(grid[r_idx + dr]) <= c_idx + dc:
                        grid[r_idx + dr].append(None)
                        span_flags[r_idx + dr].append(False)
                    grid[r_idx + dr][c_idx + dc] = txt
                    span_flags[r_idx + dr][c_idx + dc] = (rs > 1 or cs > 1)
            c_idx += cs
        raw_widths[r_idx] = len(grid[r_idx])
    max_cols = max((len(r) for r in grid), default=0)
    ragged_rows = set()
    for r_idx in range(len(grid)):
        if raw_widths[r_idx] < max_cols:
            ragged_rows.add(r_idx)
        while len(grid[r_idx]) < max_cols:
            grid[r_idx].append("")
            span_flags[r_idx].append(False)
        grid[r_idx] = [x if x is not None else "" for x in grid[r_idx]]
    return grid, span_flags, max_cols, ragged_rows


def build_leaf_headers(head_grid, max_cols):
    if not head_grid:
        return []
    leaf = []
    for ci in range(max_cols):
        parts = []
        for row in head_grid:
            val = row[ci].strip()
            if val and (not parts or parts[-1] != val):
                parts.append(val)
        leaf.append(" | ".join(parts))
    return leaf


def extract_outlier_proof_fingerprint(vals):
    nums = []
    for v in vals:
        s = v.strip().replace("−", "-")
        m = re.match(r"^(-?\d+\.\d{2,})$", s)
        if m:
            nums.append(float(m.group(1)))
    if len(nums) < 8:
        return None
    if len(set(nums)) < 7:
        return None
    non_int = sum(1 for x in nums if abs(x - round(x)) > 1e-4)
    if non_int < 6:
        return None
    diffs = [nums[i + 1] - nums[i] for i in range(len(nums) - 1)]
    if all(d >= 0 for d in diffs) or all(d <= 0 for d in diffs):
        return None
    sig = ",".join(f"{round(x, 4):.4f}" for x in nums[:10])
    return hashlib.sha1(sig.encode("ascii")).hexdigest()[:16], len(nums), nums[:10]


def column_has_negative_values(body_rows, col_indices):
    for vals in body_rows:
        for ci in col_indices:
            cell = vals[ci]
            if re.search(r"(?:^|[\s\(\[,;])(?:-|−)\d+\.\d+", cell):
                return True
    return False


def adjacent_row_missing_p(body_rows, r_i, p_idx):
    for nr in (r_i - 1, r_i + 1):
        if 0 <= nr < len(body_rows):
            pv = body_rows[nr][p_idx].strip()
            if pv in ("", "-", "—", "–", "NA", "N/A"):
                row_other = " ".join(body_rows[nr])
                if re.search(r"\b(ref|reference|1\.00?)\b", row_other, re.IGNORECASE) or COMBINED_CELL_RE.search(row_other):
                    return True
    return False


def parse_xml_tables(root, is_meta, doc_nonparam, z_bins):
    ratio_recs = []
    findings = []
    col_hashes = []
    term_digits = [0] * 10
    for tw in root.iter("table-wrap"):
        label = clean_text(tw.find("label")) if tw.find("label") is not None else ""
        cap = clean_text(tw.find("caption")) if tw.find("caption") is not None else ""
        foot = " ".join(clean_text(fn) for fn in tw.iter("table-wrap-foot"))
        cap_low = (cap + " " + foot).lower()
        nonparam_tbl = doc_nonparam or bool(NONPARAM_CI_CTX_RE.search(cap_low))
        p_guard_tbl = bool(P_GUARD_CTX_RE.search(cap_low))
        bad_ci_level = any(tok in cap_low for tok in ("90% ci", "99% ci", "90% confidence", "99% confidence"))
        is_gene_tbl = bool(GENE_CONTEXT_RE.search(cap_low))
        is_sim_qc = bool(SIM_QC_CTX_RE.search(cap_low))
        is_multiclass = bool(MULTICLASS_CTX_RE.search(cap_low))
        for tbl in tw.iter("table"):
            thead = tbl.find("thead")
            tbody = tbl.find("tbody")
            if thead is None or tbody is None:
                continue
            head_grid, _, h_cols, _ = expand_table_grid(thead)
            body_rows, body_spans, b_cols, ragged_rows = expand_table_grid(tbody)
            if not head_grid or not body_rows or h_cols != b_cols or h_cols < 2:
                continue
            ncols = h_cols
            headers = build_leaf_headers(head_grid, ncols)
            leaf_headers = [head_grid[-1][i].strip() for i in range(ncols)]
            combined_cols = []
            est_cols = []
            ci_cols = []
            beta_cols = []
            se_cols = []
            p_cols = []
            strict_p_cols = []
            n_cols = {}
            het_cols = set()
            diag_cols_by_parent = {}
            surv_time_cols = []

            for idx, h in enumerate(headers):
                lh = leaf_headers[idx]
                hl = h.lower()
                lhl = lh.lower()
                parent_h = parent_of_header(h)
                nm = N_HEADER_RE.search(h)
                if nm:
                    n_val = parse_int_sep(nm.group(1))
                    if 5 <= n_val <= 1000000:
                        n_cols[idx] = n_val
                if re.search(r"(i2|i²|het|cochran|q-stat)", hl):
                    het_cols.add(idx)
                is_strict_p = bool(STRICT_P_HEADER_RE.search(lhl)) and not bool(BAD_P_HEADER_RE.search(hl)) and not bool(STACKED_NON_P_HEADER_RE.search(hl))
                is_loose_p = bool(LOOSE_P_HEADER_RE.search(lhl)) and not bool(BAD_P_HEADER_RE.search(hl)) and not bool(STACKED_NON_P_HEADER_RE.search(hl))
                if is_strict_p:
                    strict_p_cols.append(idx)
                if is_loose_p:
                    p_cols.append(idx)
                if bool(re.match(r"^(?:β|beta|log\s*(?:or|hr|rr)|regression\s+coef(?:ficient)?)(?:\s*[\(\[].*[\)\]])?$", lhl)) and not is_loose_p and not SCALED_UNIT_RE.search(hl):
                    beta_cols.append(idx)
                if bool(re.match(r"^(?:se|s\.e\.|std\.?\s*error|standard\s+error)(?:\s*[\(\[].*[\)\]])?$", lhl)):
                    se_cols.append(idx)
                if re.match(r"^sens(?:itivity)?\b", lhl):
                    diag_cols_by_parent.setdefault(parent_h, {})["sens"] = idx
                elif re.match(r"^spec(?:ificity)?\b", lhl):
                    diag_cols_by_parent.setdefault(parent_h, {})["spec"] = idx
                elif re.match(r"^(?:overall\s+)?acc(?:uracy)?\b", lhl) and not re.search(r"\b(auc|auroc|roc|area)\b", hl):
                    diag_cols_by_parent.setdefault(parent_h, {})["acc"] = idx

                sm = SURV_TIME_HEADER_RE.search(lh)
                if sm and SURV_POS_CTX_RE.search(h) and not SURV_NEG_CTX_RE.search(h + " " + cap_low):
                    val_t = float(sm.group(1))
                    unit_t = sm.group(2).lower()
                    months = val_t * 12.0 if unit_t.startswith("y") else val_t
                    if 0.5 <= months <= 240.0:
                        surv_time_cols.append((idx, months, lh, parent_h))

                if LINEAR_MIXED_HEADER_RE.search(lh) or LINEAR_MIXED_HEADER_RE.search(h):
                    continue
                is_metric = bool(METRIC_HEADER_CASE_RE.search(lh))
                is_ci = bool(re.search(r"(95\s*%\s*ci|95\s*%\s*confidence|\bci\b)", lhl))
                if is_metric and is_ci:
                    combined_cols.append((idx, normalize_metric(lh)))
                elif is_metric:
                    est_cols.append((idx, normalize_metric(lh)))
                elif is_ci and ("95" in lhl or "95" in hl):
                    ci_cols.append(idx)

            if is_meta and het_cols:
                for pi in list(p_cols):
                    if (pi - 1) in het_cols or (pi + 1) in het_cols:
                        het_cols.add(pi)

            p_col_set = set(p_cols)
            for col_i in range(1, ncols):
                if col_i in p_col_set:
                    continue
                col_cells = [r[col_i] for r_i, r in enumerate(body_rows) if r_i not in ragged_rows]
                h_res = extract_outlier_proof_fingerprint(col_cells)
                if h_res is not None:
                    h_key, n_pts, sample_vals = h_res
                    col_hashes.append({
                        "hash": h_key,
                        "table": label,
                        "col": headers[col_i][:40],
                        "n_pts": n_pts,
                        "sample": sample_vals,
                    })
                for cell in col_cells:
                    dm = re.match(r"^\s*-?\d+\.(\d{2,4})\s*$", cell)
                    if dm:
                        term_digits[int(dm.group(1)[-1])] += 1

            for pi in strict_p_cols:
                valid_p_count = 0
                gt1_cands = []
                for r_i, vals in enumerate(body_rows):
                    if r_i in ragged_rows or body_spans[r_i][pi] or FOOTER_ROW_RE.search(vals[0]):
                        continue
                    if re.match(r"^\s*\d+(\.\d+)?\s*$", vals[0]):
                        continue
                    pm = P_CELL_RE.match(vals[pi])
                    if pm:
                        p_op, p_val, p_gt1 = parse_p_value_raw(pm.group(1), pm.group(2))
                        if p_val is not None:
                            if p_gt1:
                                if 1.005 < p_val <= 9.99 and not re.search(r"(10\^|e-|\b%\b)", vals[pi], re.IGNORECASE):
                                    gt1_cands.append((r_i, p_val, vals))
                            else:
                                valid_p_count += 1
                if valid_p_count >= 3 and 0 < len(gt1_cands) <= max(1, valid_p_count // 3):
                    for r_i, p_val, vals in gt1_cands:
                        findings.append({
                            "module": "M2_P_BOUNDS",
                            "source": "table_p",
                            "table": label,
                            "metric": "P_VAL",
                            "flags": ["P_GREATER_THAN_ONE"],
                            "diag": {"p_val": p_val, "valid_p_in_col": valid_p_count, "header": headers[pi][:50]},
                            "snippet": f"{label} ({headers[pi][:40]}) :: {' | '.join(vals)[:200]}",
                        })

            if not bad_ci_level and (combined_cols or (est_cols and ci_cols)):
                linear_contaminated = set()
                for c_idx, _ in combined_cols:
                    if column_has_negative_values(body_rows, [c_idx]):
                        linear_contaminated.add(c_idx)
                for e_idx, _ in est_cols:
                    check_cs = [e_idx] + ([e_idx + 1] if (e_idx + 1) in ci_cols else [])
                    if column_has_negative_values(body_rows, check_cs):
                        linear_contaminated.add(e_idx)

                flat_left_p_layout = bool(p_cols) and bool(combined_cols) and (combined_cols[0][0] - p_cols[0] == 1) and (parent_of_header(headers[combined_cols[0][0]]) == "" and parent_of_header(headers[p_cols[0]]) == "")
                combined_col_set = {x[0] for x in combined_cols}
                est_col_set = {x[0] for x in est_cols}

                beta_consistent_pairs = {}
                for b_idx in beta_cols:
                    b_par = parent_of_header(headers[b_idx])
                    for c_idx, _ in combined_cols:
                        if c_idx == b_idx + 1 and c_idx not in linear_contaminated and parent_of_header(headers[c_idx]) == b_par:
                            good_rows = 0
                            for r_i, vals in enumerate(body_rows):
                                if r_i in ragged_rows:
                                    continue
                                bm = NUM_CELL_RE.match(vals[b_idx])
                                cm = COMBINED_CELL_RE.match(vals[c_idx])
                                if bm and cm:
                                    bv = float(norm_num_str(bm.group(1)))
                                    ev = float(norm_num_str(cm.group(1)))
                                    if -5.0 <= bv <= 5.0 and ev > 0 and abs(math.log(ev) - bv) < 0.08:
                                        good_rows += 1
                            if good_rows >= 2:
                                beta_consistent_pairs[c_idx] = b_idx
                    for e_idx, _ in est_cols:
                        if e_idx == b_idx + 1 and e_idx not in linear_contaminated and parent_of_header(headers[e_idx]) == b_par:
                            good_rows = 0
                            for r_i, vals in enumerate(body_rows):
                                if r_i in ragged_rows:
                                    continue
                                bm = NUM_CELL_RE.match(vals[b_idx])
                                em = NUM_CELL_RE.match(vals[e_idx])
                                if bm and em:
                                    bv = float(norm_num_str(bm.group(1)))
                                    ev = float(norm_num_str(em.group(1)))
                                    if -5.0 <= bv <= 5.0 and ev > 0 and abs(math.log(ev) - bv) < 0.08:
                                        good_rows += 1
                            if good_rows >= 2:
                                beta_consistent_pairs[e_idx] = b_idx

                for r_i, vals in enumerate(body_rows):
                    if r_i in ragged_rows:
                        continue
                    row_txt = " | ".join(vals)
                    if re.search(r"\b(ref|reference)\b", row_txt, re.IGNORECASE) or FOOTER_ROW_RE.search(vals[0]):
                        continue
                    nonparam_row = nonparam_tbl or bool(NONPARAM_CI_CTX_RE.search(row_txt))
                    p_guard_row = p_guard_tbl or bool(P_GUARD_CTX_RE.search(row_txt))
                    for c_idx, mtype in combined_cols:
                        if body_spans[r_i][c_idx] or c_idx in linear_contaminated:
                            continue
                        m = COMBINED_CELL_RE.match(vals[c_idx])
                        if not m:
                            continue
                        p_op, p_val, p_raw = None, None, ""
                        c_par = parent_of_header(headers[c_idx])
                        if (
                            not flat_left_p_layout
                            and (c_idx - 1) not in combined_col_set
                            and (c_idx + 1) in p_cols
                            and (c_idx + 1) not in het_cols
                            and parent_of_header(headers[c_idx + 1]) == c_par
                            and not body_spans[r_i][c_idx + 1]
                            and not adjacent_row_missing_p(body_rows, r_i, c_idx + 1)
                        ):
                            pm = P_CELL_RE.match(vals[c_idx + 1])
                            if pm:
                                p_op, p_val, p_gt1 = parse_p_value_raw(pm.group(1), pm.group(2))
                                if p_gt1:
                                    p_op, p_val = None, None
                                else:
                                    p_raw = pm.group(2)
                        res = evaluate_ratio_tuple(m.group(1), m.group(2), m.group(3), p_op, p_val, p_raw, nonparam_row, p_guard_row, is_meta, z_bins)
                        if res is not None:
                            flags, diag = res
                            diag["header"] = headers[c_idx][:50]
                            if c_idx in beta_consistent_pairs and not body_spans[r_i][beta_consistent_pairs[c_idx]] and not SCALED_UNIT_RE.search(row_txt):
                                bm = NUM_CELL_RE.match(vals[beta_consistent_pairs[c_idx]])
                                if bm:
                                    b_val = float(norm_num_str(bm.group(1)))
                                    if -5.0 <= b_val <= 5.0 and diag["est"] > 0:
                                        exp_b = math.exp(b_val)
                                        exp_2b = math.exp(2.0 * b_val) if abs(b_val) <= 3.0 else -1.0
                                        if abs(math.log(diag["est"]) - b_val) >= 0.35 and abs(diag["est"] - exp_b) >= 0.15 and abs(diag["est"] - exp_2b) >= 0.15:
                                            flags.append("EXP_BETA_VS_RATIO_CONFLICT")
                                            diag["beta"] = b_val
                                            diag["exp_beta"] = round(exp_b, 4)
                            rec = {
                                "module": "M1_M2_RATIO_CI",
                                "source": "table_combined",
                                "table": label,
                                "metric": mtype,
                                "flags": flags,
                                "diag": diag,
                                "snippet": f"{label} [{headers[c_idx][:35]}] :: {row_txt[:220]}",
                            }
                            ratio_recs.append(rec)
                            if flags:
                                findings.append(rec)
                    for e_idx, mtype in est_cols:
                        if body_spans[r_i][e_idx] or e_idx in linear_contaminated:
                            continue
                        em = NUM_CELL_RE.match(vals[e_idx])
                        if not em or (e_idx + 1) not in ci_cols:
                            continue
                        cm = CI_CELL_RE.match(vals[e_idx + 1])
                        if not cm:
                            continue
                        p_op, p_val, p_raw = None, None, ""
                        e_par = parent_of_header(headers[e_idx])
                        if (
                            (e_idx - 2) not in est_col_set
                            and (e_idx + 2) in p_cols
                            and (e_idx + 2) not in het_cols
                            and parent_of_header(headers[e_idx + 2]) == e_par
                            and not body_spans[r_i][e_idx + 2]
                            and not adjacent_row_missing_p(body_rows, r_i, e_idx + 2)
                        ):
                            pm = P_CELL_RE.match(vals[e_idx + 2])
                            if pm:
                                p_op, p_val, p_gt1 = parse_p_value_raw(pm.group(1), pm.group(2))
                                if p_gt1:
                                    p_op, p_val = None, None
                                else:
                                    p_raw = pm.group(2)
                        res = evaluate_ratio_tuple(em.group(1), cm.group(1), cm.group(2), p_op, p_val, p_raw, nonparam_row, p_guard_row, is_meta, z_bins)
                        if res is not None:
                            flags, diag = res
                            diag["header"] = headers[e_idx][:50]
                            if e_idx in beta_consistent_pairs and not body_spans[r_i][beta_consistent_pairs[e_idx]] and not SCALED_UNIT_RE.search(row_txt):
                                bm = NUM_CELL_RE.match(vals[beta_consistent_pairs[e_idx]])
                                if bm:
                                    b_val = float(norm_num_str(bm.group(1)))
                                    if -5.0 <= b_val <= 5.0 and diag["est"] > 0:
                                        exp_b = math.exp(b_val)
                                        exp_2b = math.exp(2.0 * b_val) if abs(b_val) <= 3.0 else -1.0
                                        if abs(math.log(diag["est"]) - b_val) >= 0.35 and abs(diag["est"] - exp_b) >= 0.15 and abs(diag["est"] - exp_2b) >= 0.15:
                                            flags.append("EXP_BETA_VS_RATIO_CONFLICT")
                                            diag["beta"] = b_val
                                            diag["exp_beta"] = round(exp_b, 4)
                            rec = {
                                "module": "M1_M2_RATIO_CI",
                                "source": "table_split",
                                "table": label,
                                "metric": mtype,
                                "flags": flags,
                                "diag": diag,
                                "snippet": f"{label} [{headers[e_idx][:35]}] :: {row_txt[:220]}",
                            }
                            ratio_recs.append(rec)
                            if flags:
                                findings.append(rec)

            if beta_cols and se_cols and strict_p_cols and not p_guard_tbl and not nonparam_tbl and not SCALED_UNIT_RE.search(cap_low):
                for b_idx in beta_cols:
                    b_par = parent_of_header(headers[b_idx])
                    se_idx = (b_idx + 1) if ((b_idx + 1) in se_cols and parent_of_header(headers[b_idx + 1]) == b_par) else None
                    p_idx = None
                    if se_idx is not None:
                        if (se_idx + 1) in strict_p_cols and parent_of_header(headers[se_idx + 1]) == b_par:
                            p_idx = se_idx + 1
                        elif (se_idx + 2) in strict_p_cols and parent_of_header(headers[se_idx + 2]) == b_par:
                            p_idx = se_idx + 2
                    if se_idx is None or p_idx is None:
                        continue
                    consistent_triads = 0
                    total_triads = 0
                    triad_cands = []
                    for r_i, vals in enumerate(body_rows):
                        if r_i in ragged_rows or body_spans[r_i][b_idx] or body_spans[r_i][se_idx] or body_spans[r_i][p_idx]:
                            continue
                        if FOOTER_ROW_RE.search(vals[0]) or P_GUARD_CTX_RE.search(" ".join(vals)) or adjacent_row_missing_p(body_rows, r_i, p_idx):
                            continue
                        bm = NUM_CELL_RE.match(vals[b_idx])
                        sm = NUM_CELL_RE.match(vals[se_idx])
                        pm = P_CELL_RE.match(vals[p_idx])
                        if not (bm and sm and pm):
                            continue
                        b_lo, b_hi, bv, _ = rounding_bounds(bm.group(1))
                        s_lo, s_hi, sv, _ = rounding_bounds(sm.group(1))
                        p_op, p_val, p_gt1 = parse_p_value_raw(pm.group(1), pm.group(2))
                        if p_gt1 or p_val is None or sv <= 0.0 or s_lo <= 1e-6:
                            continue
                        total_triads += 1
                        b_min_abs = 0.0 if (b_lo <= 0.0 <= b_hi) else min(abs(b_lo), abs(b_hi))
                        b_max_abs = max(abs(b_lo), abs(b_hi))
                        z_lo = b_min_abs / s_hi
                        z_hi = b_max_abs / s_lo
                        p_t30_max = float(2.0 * stats.t.sf(z_lo, 30))
                        p_z_min = float(2.0 * stats.norm.sf(z_hi))
                        p_z_mid = float(2.0 * stats.norm.sf(abs(bv) / sv))
                        if (p_z_mid < 0.05) == (p_val < 0.05) and abs(p_z_mid - p_val) <= 0.04:
                            consistent_triads += 1
                        if p_t30_max <= 0.001 and p_op in ("=", ">", ">=") and p_val >= 0.15:
                            triad_cands.append((r_i, bv, sv, p_val, p_t30_max, vals))
                        elif p_z_min >= 0.25 and p_op in ("=", "<", "<=") and p_val <= 0.005:
                            triad_cands.append((r_i, bv, sv, p_val, p_z_min, vals))
                    if consistent_triads >= 3 and (consistent_triads / max(total_triads, 1)) >= 0.70 and len(triad_cands) <= max(2, total_triads // 4):
                        for r_i, bv, sv, p_val, p_calc, vals in triad_cands:
                            findings.append({
                                "module": "M13_BETA_SE_WALD",
                                "source": "table_beta_se_p",
                                "table": label,
                                "metric": "WALD_TRIAD",
                                "flags": ["REGRESSION_WALD_TRIAD_CONFLICT"],
                                "diag": {"beta": bv, "se": sv, "z": round(abs(bv) / sv, 3), "p_rep": p_val, "p_bound": round(p_calc, 6)},
                                "snippet": f"{label} ({headers[b_idx][:20]}/{headers[se_idx][:15]}/{headers[p_idx][:15]}) :: {' | '.join(vals)[:200]}",
                            })

            if n_cols:
                n_col_indices = sorted(n_cols.keys())
                total_cands = [ci for ci in n_col_indices if re.search(r"\b(total|all|overall)\b", headers[ci], re.IGNORECASE)]
                total_col_idx = total_cands[0] if len(total_cands) == 1 else None
                group_cols = [ci for ci in n_col_indices if ci != total_col_idx]

                col_pct_calibrated = {}
                for ci in n_col_indices:
                    cal_hits = 0
                    for r_i, vals in enumerate(body_rows):
                        if r_i in ragged_rows or body_spans[r_i][ci]:
                            continue
                        mc = COUNT_PCT_STRICT_RE.match(vals[ci])
                        if mc and (mc.group(3) == "%" or "%" in headers[ci]):
                            kv = parse_int_sep(mc.group(1))
                            pv = float(mc.group(2).replace(",", "."))
                            if 0 < kv <= n_cols[ci] and abs(pv - 100.0 * kv / n_cols[ci]) <= 1.5:
                                cal_hits += 1
                    col_pct_calibrated[ci] = cal_hits

                male_row = None
                female_row = None
                for r_i, vals in enumerate(body_rows):
                    if r_i in ragged_rows:
                        continue
                    row_label = vals[0]
                    row_txt = " | ".join(vals)
                    is_cont_row = bool(CONT_ROW_EXCLUDE_RE.search(row_label)) or bool(PCT_CHANGE_CAP_RE.search(cap_low)) or bool(PCT_CHANGE_CAP_RE.search(row_label))
                    row_counts = {}
                    for ci in n_col_indices:
                        if body_spans[r_i][ci]:
                            continue
                        mc = COUNT_PCT_STRICT_RE.match(vals[ci])
                        if mc:
                            has_pct_marker = (mc.group(3) == "%") or ("%" in headers[ci])
                            if has_pct_marker:
                                k_v = parse_int_sep(mc.group(1))
                                p_s = mc.group(2)
                                p_v = float(p_s.replace(",", "."))
                                if p_v > 100.5 and p_v <= 999.9 and mc.group(3) == "%" and not is_cont_row and k_v <= n_cols[ci] and col_pct_calibrated.get(ci, 0) >= 3:
                                    findings.append({
                                        "module": "M10_PCT_OVER_100",
                                        "source": "table_counts",
                                        "table": label,
                                        "metric": "PCT_GT_100",
                                        "flags": ["PERCENTAGE_OVER_100"],
                                        "diag": {"k": k_v, "N": n_cols[ci], "pct_rep": p_v, "header": headers[ci][:50]},
                                        "snippet": f"{label} ({headers[ci][:40]}) :: {row_txt[:200]}",
                                    })
                                elif p_v <= 100.0 and not is_cont_row:
                                    row_counts[ci] = (k_v, p_s, p_v, mc.group(3) == "%")
                    if total_col_idx is not None and total_col_idx in row_counts and len(group_cols) >= 2 and all(ci in row_counts for ci in group_cols):
                        if sum(n_cols[ci] for ci in group_cols) == n_cols[total_col_idx]:
                            g_sum = sum(row_counts[ci][0] for ci in group_cols)
                            t_cnt = row_counts[total_col_idx][0]
                            pct_ok_cnt = 0
                            for ci in group_cols:
                                kv, _, pv, exp_pct = row_counts[ci]
                                col_p = 100.0 * kv / n_cols[ci]
                                row_p = 100.0 * kv / max(g_sum, 1)
                                if exp_pct or abs(pv - col_p) <= 2.0 or abs(pv - row_p) <= 2.0:
                                    pct_ok_cnt += 1
                            if pct_ok_cnt >= 2 and abs(g_sum - t_cnt) >= 2:
                                findings.append({
                                    "module": "M4_TABLE1_COHORT",
                                    "source": "table_sum",
                                    "table": label,
                                    "metric": "SUM",
                                    "flags": ["SUBGROUP_SUM_VS_TOTAL_CONFLICT"],
                                    "diag": {"group_sum": g_sum, "total_count": t_cnt, "header": headers[total_col_idx][:40]},
                                    "snippet": f"{label} :: {row_txt[:200]}",
                                })
                    rl_clean = row_label.strip().lower()
                    if re.match(r"^(?:male|men)(?:\s*[\(,].*)?$", rl_clean):
                        male_row = (r_i, row_counts, row_txt)
                    elif re.match(r"^(?:female|women)(?:\s*[\(,].*)?$", rl_clean):
                        female_row = (r_i, row_counts, row_txt)
                if male_row is not None and female_row is not None and abs(male_row[0] - female_row[0]) <= 2:
                    m_group_p_sum = sum(male_row[1][ci][2] for ci in group_cols if ci in male_row[1])
                    f_group_p_sum = sum(female_row[1][ci][2] for ci in group_cols if ci in female_row[1])
                    is_row_pct_sex = (len(group_cols) >= 2) and (97.0 <= m_group_p_sum <= 103.0 or 97.0 <= f_group_p_sum <= 103.0)
                    if not is_row_pct_sex:
                        for ci in n_col_indices:
                            if ci in male_row[1] and ci in female_row[1] and col_pct_calibrated.get(ci, 0) >= 3:
                                pm_v = male_row[1][ci][2]
                                pf_v = female_row[1][ci][2]
                                km_v = male_row[1][ci][0]
                                kf_v = female_row[1][ci][0]
                                m_row_k = sum(male_row[1][g][0] for g in group_cols if g in male_row[1])
                                if m_row_k > 0 and abs(pm_v - 100.0 * km_v / m_row_k) <= 1.5 and abs(pm_v - 100.0 * km_v / n_cols[ci]) > 3.0:
                                    continue
                                adj_pair_100 = any(
                                    (adj in male_row[1] and 98.5 <= (pm_v + male_row[1][adj][2]) <= 101.5)
                                    for adj in (ci - 1, ci + 1)
                                )
                                if adj_pair_100:
                                    continue
                                matches_col_denom = (
                                    abs(pm_v - 100.0 * km_v / n_cols[ci]) <= 2.0
                                    or abs(pf_v - 100.0 * kf_v / n_cols[ci]) <= 2.0
                                )
                                if matches_col_denom and pm_v + pf_v > 102.0 and km_v + kf_v <= n_cols[ci] + 1:
                                    findings.append({
                                        "module": "M14_BINARY_PCT_SUM",
                                        "source": "table_sex_sum",
                                        "table": label,
                                        "metric": "PCT_SUM",
                                        "flags": ["BINARY_PCT_SUM_IMPOSSIBLE"],
                                        "diag": {"male_pct": pm_v, "female_pct": pf_v, "sum_pct": round(pm_v + pf_v, 2), "header": headers[ci][:40]},
                                        "snippet": f"{label} ({headers[ci][:35]}) :: {male_row[2][:95]} || {female_row[2][:95]}",
                                    })

            if len(surv_time_cols) >= 2:
                by_parent = {}
                for ci, mo, lh, par in surv_time_cols:
                    by_parent.setdefault(par, []).append((ci, mo, lh))
                for par, cols_grp in by_parent.items():
                    cols_grp.sort(key=lambda x: x[1])
                    if len({x[1] for x in cols_grp}) < 2:
                        continue
                    for r_i, vals in enumerate(body_rows):
                        if r_i in ragged_rows or SURV_NEG_CTX_RE.search(vals[0]) or FOOTER_ROW_RE.search(vals[0]):
                            continue
                        pts = []
                        any_pct_sym = False
                        for ci, mo, lh in cols_grp:
                            if body_spans[r_i][ci]:
                                continue
                            m_p = PCT_SURV_CELL_RE.match(vals[ci])
                            if m_p:
                                pv = float(m_p.group(1))
                                if m_p.group(2) == "%" or "%" in headers[ci]:
                                    any_pct_sym = True
                                if 0.0 < pv <= 100.0:
                                    pts.append((mo, pv, lh))
                        if len(pts) >= 2:
                            all_frac = (not any_pct_sym) and all(p[1] <= 1.0 for p in pts)
                            scale = 100.0 if all_frac else 1.0
                            found_mono = False
                            for i1 in range(len(pts)):
                                for i2 in range(i1 + 1, len(pts)):
                                    m1, v1, h1 = pts[i1]
                                    m2, v2, h2 = pts[i2]
                                    if m2 > m1 and (v2 - v1) * scale > 2.5:
                                        findings.append({
                                            "module": "M11_SURVIVAL_MONO",
                                            "source": "table_survival",
                                            "table": label,
                                            "metric": "KM_MONO",
                                            "flags": ["SURVIVAL_INCREASES_WITH_TIME"],
                                            "diag": {"t1_mo": m1, "s1": v1, "t2_mo": m2, "s2": v2, "h1": h1, "h2": h2},
                                            "snippet": f"{label} ({h1} vs {h2}) :: {' | '.join(vals)[:200]}",
                                        })
                                        found_mono = True
                                        break
                                if found_mono:
                                    break

            if not is_multiclass:
                for par, dcols in diag_cols_by_parent.items():
                    if not ("sens" in dcols and "spec" in dcols and "acc" in dcols):
                        continue
                    sens_col, spec_col, acc_col = dcols["sens"], dcols["spec"], dcols["acc"]
                    if max(sens_col, spec_col, acc_col) - min(sens_col, spec_col, acc_col) > 5:
                        continue
                    for r_i, vals in enumerate(body_rows):
                        if r_i in ragged_rows or body_spans[r_i][sens_col] or body_spans[r_i][spec_col] or body_spans[r_i][acc_col]:
                            continue
                        if MULTICLASS_CTX_RE.search(vals[0]) or FOOTER_ROW_RE.search(vals[0]) or re.match(r"^\s*(?:p\b|p[\s\-‐‑]?val)", vals[0], re.IGNORECASE):
                            continue
                        if ("(" in vals[acc_col]) and ("(" not in vals[sens_col]) and ("(" not in vals[spec_col]):
                            continue
                        ms1 = PCT_DIAG_CELL_RE.match(vals[sens_col])
                        ms2 = PCT_DIAG_CELL_RE.match(vals[spec_col])
                        ms3 = PCT_DIAG_CELL_RE.match(vals[acc_col])
                        if ms1 and ms2 and ms3:
                            se_v = float(ms1.group(1))
                            sp_v = float(ms2.group(1))
                            ac_v = float(ms3.group(1))
                            if all(0.0 < v <= 1.0 for v in (se_v, sp_v, ac_v)) and not any(m.group(2) == "%" for m in (ms1, ms2, ms3)):
                                se_v, sp_v, ac_v = se_v * 100.0, sp_v * 100.0, ac_v * 100.0
                            if all(1.0 <= v <= 100.0 for v in (se_v, sp_v, ac_v)):
                                lo_b = min(se_v, sp_v)
                                hi_b = max(se_v, sp_v)
                                if ac_v < lo_b - 2.0 or ac_v > hi_b + 2.0:
                                    findings.append({
                                        "module": "M12_DIAG_CONVEXITY",
                                        "source": "table_diag",
                                        "table": label,
                                        "metric": "DIAG_ACC",
                                        "flags": ["DIAGNOSTIC_ACC_OUTSIDE_SENS_SPEC"],
                                        "diag": {"sens": round(se_v, 2), "spec": round(sp_v, 2), "acc": round(ac_v, 2)},
                                        "snippet": f"{label} (Sens={se_v:.1f}, Spec={sp_v:.1f}, Acc={ac_v:.1f}) :: {' | '.join(vals)[:180]}",
                                    })

            if not is_sim_qc:
                for col_i in range(1, ncols):
                    cvs = []
                    means_list = []
                    uniq_m = set()
                    for r_i, vals in enumerate(body_rows):
                        if r_i in ragged_rows:
                            continue
                        ms = MEAN_SD_RE.match(vals[col_i])
                        if ms:
                            mv = float(norm_num_str(ms.group(1)))
                            sv = float(norm_num_str(ms.group(2)))
                            if mv >= 5.0 and sv > 0.0:
                                cvs.append(sv / mv)
                                means_list.append(mv)
                                uniq_m.add(round(mv, 2))
                    if len(cvs) >= 6 and len(uniq_m) >= 5 and (max(means_list) / max(min(means_list), 1e-6)) >= 3.0:
                        mean_cv = sum(cvs) / len(cvs)
                        var_cv = sum((c - mean_cv) ** 2 for c in cvs) / len(cvs)
                        std_cv = math.sqrt(var_cv)
                        if 0.02 <= mean_cv <= 0.30 and std_cv <= 0.0010:
                            findings.append({
                                "module": "M9_FABRICATION_SIG",
                                "source": "table_cv",
                                "table": label,
                                "metric": "CONST_CV",
                                "flags": ["CONSTANT_CV_ERROR_BARS"],
                                "diag": {"col": headers[col_i][:40], "n_rows": len(cvs), "mean_cv": round(mean_cv, 5), "std_cv": round(std_cv, 6), "mean_span": round(max(means_list) / min(means_list), 2)},
                                "snippet": f"{label} col={headers[col_i][:35]} :: {len(cvs)} rows with CV={mean_cv:.4f} +/- {std_cv:.5f}",
                            })

            if is_gene_tbl and not re.search(r"(date|time|visit|month|day|period|sampl|schedul)", headers[0], re.IGNORECASE):
                has_cal_dates = any(ANY_DATE_CELL_RE.fullmatch(vals[0].strip()) for vals in body_rows)
                if not has_cal_dates:
                    for r_i, vals in enumerate(body_rows):
                        if r_i in ragged_rows:
                            continue
                        first_cell = vals[0].strip()
                        gm = EXCEL_GENE_RE.fullmatch(first_cell)
                        if gm:
                            findings.append({
                                "module": "M9_FABRICATION_SIG",
                                "source": "table_gene",
                                "table": label,
                                "metric": "EXCEL_GENE",
                                "flags": ["EXCEL_DATE_GENE_CORRUPTION"],
                                "diag": {"token": gm.group(1)},
                                "snippet": f"{label} :: {' | '.join(vals)[:180]}",
                            })
    return ratio_recs, findings, col_hashes, term_digits


def parse_xml_text(root, is_meta, doc_nonparam, is_ai_topic, z_bins):
    ratio_recs = []
    findings = []
    text_signals = {"tortured_phrases": [], "llm_leaks": []}
    seen_tp = set()
    seen_llm = set()
    for tag in ("abstract", "body"):
        node = root.find(f".//{tag}")
        if node is None:
            continue
        for p in node.iter("p"):
            txt = clean_text(p)

            if not is_ai_topic:
                for tm in TORTURED_PHRASES_RE.finditer(txt):
                    tok = tm.group(1).lower()
                    if tok not in seen_tp:
                        seen_tp.add(tok)
                        text_signals["tortured_phrases"].append(tok)
                for lm in LLM_LEAK_RE.finditer(txt):
                    tok = lm.group(0).lower()
                    if tok not in seen_llm:
                        seen_llm.add(tok)
                        text_signals["llm_leaks"].append(tok)

            para_p_guard = bool(P_GUARD_CTX_RE.search(txt))
            para_nonparam = doc_nonparam or bool(NONPARAM_CI_CTX_RE.search(txt))
            para_hr_bad = bool(HEART_RATE_PARA_RE.search(txt))
            para_rr_bad = bool(RESP_RATE_PARA_RE.search(txt))

            if "95%" in txt or "95 %" in txt:
                for m in METRIC_INLINE_RE.finditer(txt):
                    m_raw = m.group(1)
                    if m_raw == "HR" and para_hr_bad:
                        continue
                    if m_raw == "RR" and para_rr_bad:
                        continue
                    pre = txt[max(0, m.start() - 35) : m.start()]
                    if BAD_PRE_RATIO_RE.search(pre):
                        continue
                    p_op, p_val, p_gt1 = parse_p_value_raw(m.group(5), m.group(6)) if m.group(6) else (None, None, False)
                    if m.group(6):
                        post_p = txt[m.end() : min(len(txt), m.end() + 45)]
                        pre_p = txt[max(0, m.start(5) - 25) : m.start(5)] if m.start(5) >= 0 else ""
                        if re.search(r"(?:I2|I²|heterogeneit|Cochran|\bQ\s*=|for\s+interaction|for\s+trend|non-?inferior)", post_p, re.IGNORECASE) or re.search(r"(?:heterogeneit|p_?het|p-?het|interaction|trend)\s*$", pre_p, re.IGNORECASE):
                            p_op, p_val, p_gt1 = None, None, False
                    if p_gt1:
                        p_op, p_val = None, None
                    p_raw = m.group(6) if (m.group(6) and p_val is not None) else ""
                    res = evaluate_ratio_tuple(m.group(2), m.group(3), m.group(4), p_op, p_val, p_raw, para_nonparam, para_p_guard, is_meta, z_bins)
                    if res is not None:
                        flags, diag = res
                        rec = {
                            "module": "M1_M2_RATIO_CI",
                            "source": f"text_{tag}",
                            "table": "",
                            "metric": normalize_metric(m_raw),
                            "flags": flags,
                            "diag": diag,
                            "snippet": txt[max(0, m.start() - 60) : min(len(txt), m.end() + 60)],
                        }
                        ratio_recs.append(rec)
                        if flags:
                            findings.append(rec)

            if any(tok in txt for tok in ("AUC", "AUROC", "C-index", "c-statistic", "C-statistic")):
                for m in AUC_STRICT_CI_RE.finditer(txt):
                    ctx = txt[max(0, m.start() - 120) : min(len(txt), m.end() + 120)]
                    if PK_AUC_CTX_RE.search(ctx):
                        continue
                    e_lo, e_hi, auc, _ = rounding_bounds(m.group(1))
                    l_lo, l_hi, l, _ = rounding_bounds(m.group(2))
                    u_lo, u_hi, u, _ = rounding_bounds(m.group(3))
                    if not (0.50 <= auc <= 1.0 and 0.0 < l <= 1.05 and 0.0 < u <= 1.05):
                        continue
                    a_flags = []
                    if l_lo > u_hi + 1e-9:
                        a_flags.append("AUC_INVERTED_CI")
                    elif e_hi < l_lo - 0.01 or e_lo > u_hi + 0.01:
                        a_flags.append("AUC_OUT_OF_CI")
                    if a_flags:
                        findings.append({
                            "module": "M7_AUC_CORR",
                            "source": f"text_{tag}",
                            "table": "",
                            "metric": "AUC",
                            "flags": a_flags,
                            "diag": {"auc": auc, "l": l, "u": u},
                            "snippet": txt[max(0, m.start() - 40) : min(len(txt), m.end() + 60)],
                        })

            for m in CORR_INLINE_RE.finditer(txt):
                val = float(norm_num_str(m.group(2)))
                if 1.005 < abs(val) < 10.0:
                    findings.append({
                        "module": "M7_AUC_CORR",
                        "source": f"text_{tag}",
                        "table": "",
                        "metric": "CORR",
                        "flags": ["CORR_OUT_OF_RANGE"],
                        "diag": {"stat": m.group(1), "val": val},
                        "snippet": txt[max(0, m.start() - 40) : min(len(txt), m.end() + 60)],
                    })

            if "survival" in txt.lower() or "OS" in txt or "PFS" in txt:
                for m in SURV_INLINE_3PT_RE.finditer(txt):
                    s_ctx = txt[max(0, m.start() - 80) : min(len(txt), m.end() + 80)]
                    if SURV_NEG_CTX_RE.search(s_ctx):
                        continue
                    t1, t2, t3 = int(m.group(1)), int(m.group(2)), int(m.group(3))
                    s1, s2, s3 = float(m.group(5)), float(m.group(6)), float(m.group(7))
                    if t1 < t2 < t3 and (s2 > s1 + 2.5 or s3 > s2 + 2.5 or s3 > s1 + 2.5):
                        findings.append({
                            "module": "M11_SURVIVAL_MONO",
                            "source": f"text_{tag}",
                            "table": "",
                            "metric": "KM_MONO",
                            "flags": ["SURVIVAL_INCREASES_WITH_TIME"],
                            "diag": {"times": [t1, t2, t3], "unit": m.group(4), "surv": [s1, s2, s3]},
                            "snippet": txt[max(0, m.start() - 40) : min(len(txt), m.end() + 60)],
                        })

            para_stat_adj = bool(STAT_ADJ_CTX_RE.search(txt))
            if not para_stat_adj:
                for m in STAT_T_RE.finditer(txt):
                    df = float(m.group(1))
                    t_lo, t_hi, tv, _ = rounding_bounds(m.group(2))
                    p_op, p_val, p_gt1 = parse_p_value_raw(m.group(3), m.group(4))
                    if p_val is not None and not p_gt1 and df >= 2:
                        p_two_min = float(2.0 * stats.t.sf(max(abs(t_lo), abs(t_hi)), df))
                        t_min_abs = 0.0 if (t_lo <= 0.0 <= t_hi) else min(abs(t_lo), abs(t_hi))
                        p_two_max = float(2.0 * stats.t.sf(t_min_abs, df))
                        if 0.5 * p_two_min >= 0.10 and p_op in ("=", "<", "<=") and p_val < 0.05:
                            findings.append({
                                "module": "M6_STATCHECK",
                                "source": f"text_{tag}",
                                "table": "",
                                "metric": "T_STAT",
                                "flags": ["STATCHECK_DECISION_ERROR"],
                                "diag": {"df": df, "t": tv, "p_rep": p_val, "p_calc_2t_min": round(p_two_min, 6)},
                                "snippet": txt[max(0, m.start() - 40) : min(len(txt), m.end() + 60)],
                            })
                        elif p_two_max <= 0.005 and p_op in ("=", ">", ">=") and p_val >= 0.10:
                            findings.append({
                                "module": "M6_STATCHECK",
                                "source": f"text_{tag}",
                                "table": "",
                                "metric": "T_STAT",
                                "flags": ["STATCHECK_DECISION_ERROR"],
                                "diag": {"df": df, "t": tv, "p_rep": p_val, "p_calc_2t_max": round(p_two_max, 6)},
                                "snippet": txt[max(0, m.start() - 40) : min(len(txt), m.end() + 60)],
                            })

                for m in STAT_F_RE.finditer(txt):
                    df1, df2 = float(m.group(1)), float(m.group(2))
                    f_lo, f_hi, fv, _ = rounding_bounds(m.group(3))
                    p_op, p_val, p_gt1 = parse_p_value_raw(m.group(4), m.group(5))
                    if p_val is not None and not p_gt1 and 1 <= df1 <= 50 and df2 >= 2 and fv >= 0.0:
                        p_min = float(stats.f.sf(max(0.0, f_hi), df1, df2))
                        p_max = float(stats.f.sf(max(0.0, f_lo), df1, df2))
                        if p_min >= 0.10 and p_op in ("=", "<", "<=") and p_val < 0.05:
                            findings.append({
                                "module": "M6_STATCHECK",
                                "source": f"text_{tag}",
                                "table": "",
                                "metric": "F_STAT",
                                "flags": ["STATCHECK_DECISION_ERROR"],
                                "diag": {"df1": df1, "df2": df2, "F": fv, "p_rep": p_val, "p_calc_min": round(p_min, 6)},
                                "snippet": txt[max(0, m.start() - 40) : min(len(txt), m.end() + 60)],
                            })
                        elif p_max <= 0.005 and p_op in ("=", ">", ">=") and p_val >= 0.10:
                            findings.append({
                                "module": "M6_STATCHECK",
                                "source": f"text_{tag}",
                                "table": "",
                                "metric": "F_STAT",
                                "flags": ["STATCHECK_DECISION_ERROR"],
                                "diag": {"df1": df1, "df2": df2, "F": fv, "p_rep": p_val, "p_calc_max": round(p_max, 6)},
                                "snippet": txt[max(0, m.start() - 40) : min(len(txt), m.end() + 60)],
                            })

                for m in STAT_CHI2_RE.finditer(txt):
                    df = int(m.group(1))
                    c_lo, c_hi, cv, _ = rounding_bounds(m.group(2))
                    p_op, p_val, p_gt1 = parse_p_value_raw(m.group(3), m.group(4))
                    if p_val is not None and not p_gt1 and 1 <= df <= 30 and cv >= 0.0:
                        p_min = float(stats.chi2.sf(max(0.0, c_hi), df))
                        p_max = float(stats.chi2.sf(max(0.0, c_lo), df))
                        if p_min >= 0.10 and p_op in ("=", "<", "<=") and p_val < 0.05:
                            findings.append({
                                "module": "M6_STATCHECK",
                                "source": f"text_{tag}",
                                "table": "",
                                "metric": "CHI2_STAT",
                                "flags": ["STATCHECK_DECISION_ERROR"],
                                "diag": {"df": df, "chi2": cv, "p_rep": p_val, "p_calc_min": round(p_min, 6)},
                                "snippet": txt[max(0, m.start() - 40) : min(len(txt), m.end() + 60)],
                            })
                        elif p_max <= 0.005 and p_op in ("=", ">", ">=") and p_val >= 0.10:
                            findings.append({
                                "module": "M6_STATCHECK",
                                "source": f"text_{tag}",
                                "table": "",
                                "metric": "CHI2_STAT",
                                "flags": ["STATCHECK_DECISION_ERROR"],
                                "diag": {"df": df, "chi2": cv, "p_rep": p_val, "p_calc_max": round(p_max, 6)},
                                "snippet": txt[max(0, m.start() - 40) : min(len(txt), m.end() + 60)],
                            })

    return ratio_recs, findings, text_signals


def check_text_vs_table(table_ratios, text_ratios):
    findings = []
    if not table_ratios or not text_ratios:
        return findings
    ci_to_tbl = {}
    for tr in table_ratios:
        d = tr["diag"]
        if decimals_of(d["l_s"]) >= 2 and decimals_of(d["u_s"]) >= 2 and d["l"] >= 0.05 and d["u"] > d["l"]:
            key = (tr["metric"], round(d["l"], 2), round(d["u"], 2))
            ci_to_tbl.setdefault(key, []).append(tr)
    seen = set()
    for tx in text_ratios:
        d = tx["diag"]
        if decimals_of(d["l_s"]) < 2 or decimals_of(d["u_s"]) < 2 or d["l"] < 0.05:
            continue
        key = (tx["metric"], round(d["l"], 2), round(d["u"], 2))
        if key not in ci_to_tbl:
            continue
        l_lo, l_hi, _, _ = rounding_bounds(d["l_s"])
        u_lo, u_hi, _, _ = rounding_bounds(d["u_s"])
        geom_spread = math.sqrt(max(1e-9, l_hi) * max(1e-9, u_hi)) - math.sqrt(max(1e-9, l_lo) * max(1e-9, u_lo))
        min_gap = max(0.15, geom_spread + 0.10)
        tbl_ests = [t["diag"]["est"] for t in ci_to_tbl[key]]
        if all(abs(d["est"] - te) >= min_gap for te in tbl_ests):
            best_t = min(ci_to_tbl[key], key=lambda t: abs(d["est"] - t["diag"]["est"]))
            sig_key = (key, round(d["est"], 2), round(best_t["diag"]["est"], 2))
            if sig_key in seen:
                continue
            seen.add(sig_key)
            findings.append({
                "module": "M3_TEXT_VS_TABLE",
                "source": tx["source"],
                "table": best_t["table"],
                "metric": tx["metric"],
                "flags": ["TEXT_VS_TABLE_EST_CONFLICT"],
                "diag": {
                    "ci": [key[1], key[2]],
                    "text_est": d["est"],
                    "table_est": best_t["diag"]["est"],
                },
                "snippet": f"TEXT: {tx['snippet'][:120]} || TABLE: {best_t['snippet'][:120]}",
            })
    return findings


def deduplicate_findings(findings):
    seen = {}
    out = []
    for f in findings:
        d = f["diag"]
        if f["module"] == "M1_M2_RATIO_CI":
            key = (f["module"], d.get("est_s"), d.get("l_s"), d.get("u_s"))
            if key in seen:
                prev = seen[key]
                added = False
                for fl in f["flags"]:
                    if fl not in prev["flags"]:
                        prev["flags"].append(fl)
                        added = True
                if added and prev["diag"].get("p_val") is None and d.get("p_val") is not None:
                    prev["diag"]["p_val"] = d.get("p_val")
                    prev["diag"]["p_op"] = d.get("p_op")
                    prev["snippet"] = (prev["snippet"][:130] + " || " + f["snippet"][:130])
                continue
            seen[key] = f
            out.append(f)
        else:
            key = (f["module"], f["table"], tuple(sorted(f["flags"])), str(sorted(d.items())))
            if key not in seen:
                seen[key] = f
                out.append(f)
    return out


def extract_ref_anomalies(root, pub_year):
    future_refs = 0
    total_refs = 0
    cand_years = [pub_year] if (pub_year and pub_year >= 2000) else []
    for tag_parent in ("pub-date", "date"):
        for pd in root.iter(tag_parent):
            ye = pd.find("year")
            if ye is not None and ye.text and re.match(r"^\s*(20\d{2})\s*$", ye.text):
                cand_years.append(int(ye.text.strip()))
    eff_pub_year = max(cand_years) if cand_years else 0
    if eff_pub_year < 2000:
        return 0, 0
    for ref in root.iter("ref"):
        total_refs += 1
        for child in ref.iter():
            tag_c = child.tag.split("}")[-1] if isinstance(child.tag, str) else ""
            if tag_c == "date-in-citation":
                continue
            if tag_c == "year" and child.text:
                m = re.match(r"^\s*(20\d{2})\s*$", child.text)
                if m:
                    ry = int(m.group(1))
                    if ry >= max(eff_pub_year + 4, 2027) and ry <= 2035:
                        future_refs += 1
                        break
    return total_refs, future_refs


def check_jats_xml_bytes(raw_bytes, pub_year=None):
    root = ET.fromstring(raw_bytes)
    full_head = ""
    for tag in ("article-title", "abstract"):
        el = root.find(f".//{tag}")
        if el is not None:
            full_head += " " + clean_text(el)
    methods_txt = ""
    for sec in root.iter("sec"):
        st = sec.find("title")
        if st is not None and re.search(r"(method|statistic|material|cell\s+culture|experiment)", clean_text(st), re.IGNORECASE):
            methods_txt += " " + clean_text(sec)
    body_el = root.find(".//body")
    body_txt = clean_text(body_el) if body_el is not None else ""
    is_rct = bool(RCT_MARKER_RE.search(full_head))
    is_meta = bool(re.search(r"\b(meta[\s\-‐‑–—]?analys(?:is|es)|systematic\s+review)\b", full_head, re.IGNORECASE))
    is_ai_topic = bool(AI_META_TOPIC_RE.search(full_head))
    doc_nonparam = bool(DOC_NONPARAM_STRICT_RE.search(body_txt))

    iclac_cells = []
    if methods_txt and not ICLAC_GUARD_RE.search(full_head + " " + methods_txt):
        found_ic = {cm.group(1).upper().replace(" CELLS", "").replace(" CELL", "").strip() for cm in ICLAC_CELLS_RE.finditer(methods_txt)}
        iclac_cells = sorted(found_ic)

    dataset_tags = []
    scan_ds = full_head + " " + methods_txt[:4000]
    for ds_name, pat in DATASET_PATTERNS.items():
        if pat.search(scan_ds):
            dataset_tags.append(ds_name)

    z_bins = [0] * 50
    tbl_ratios, tbl_findings, col_hashes, term_digits = parse_xml_tables(root, is_meta, doc_nonparam, z_bins)
    txt_ratios, txt_findings, text_signals = parse_xml_text(root, is_meta, doc_nonparam, is_ai_topic, z_bins)
    cross_findings = check_text_vs_table(tbl_ratios, txt_ratios)
    all_findings = deduplicate_findings(tbl_findings + txt_findings + cross_findings)

    total_refs, future_refs = extract_ref_anomalies(root, pub_year)

    return {
        "is_rct": is_rct,
        "is_meta": is_meta,
        "n_ratio_tuples": len(tbl_ratios) + len(txt_ratios),
        "n_table_ratios": len(tbl_ratios),
        "n_text_ratios": len(txt_ratios),
        "findings": all_findings,
        "col_hashes": col_hashes,
        "text_signals": text_signals,
        "dataset_tags": dataset_tags,
        "iclac_cells": iclac_cells,
        "total_refs": total_refs,
        "future_refs": future_refs,
        "z_bins": z_bins,
        "term_digits": term_digits,
    }
