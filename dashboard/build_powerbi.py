"""Build the standalone, executive-grade Microsoft Power BI Project (.pbip) for DS111 (Bài 3).

Reads directly from data/processed/, data/reference/, models/, and reports/ (zero HTML dependency).
Outputs under dashboard/powerbi/:
  - Star Schema CSVs (DimTask, DimModel, DimBatch, FactByConfig, FactRuns, DimConstants, ModelBenchmark)
  - Corporate Navy custom theme (ds111_theme.json) & DAX catalog (measures.dax)
  - Complete Power BI Project (DS111_AI_Energy/DS111_AI_Energy.pbip):
      * SemanticModel (TMDL v4.2): 7 Star Schema tables + 9 native What-If parameter tables,
        clean Model View diagramLayout.json, embedded Base64 CSVs (en-US parsing), and 30+ DAX measures
        including exact native DAX inference of the Bài 5 Poly2 model (diff < 1e-14 vs scikit-learn).
      * Report (PBIR v4.0): 6 executive pages with persistent Corporate Navy Left Navigation Rail
        (native PageNavigation + ClearAllSlicers buttons, synced slicers), Page 1 Goal panel and Key Result
        cards with target markers, combo chart, visual-filtered scaling charts, in-cell data bars,
        gradient & traffic-light icon conditional formatting, Page 5 native
        What-If Poly2 Simulator, and Page 6 distribution charts (Python Visuals: histogram + KDE, violin + box).
"""

from __future__ import annotations

import base64
import hashlib
import json
import shutil
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_PROC = ROOT / "data" / "processed"
DATA_REF = ROOT / "data" / "reference"
MODELS_DIR = ROOT / "models"
REPORTS_DIR = ROOT / "reports"
PBI_ROOT = ROOT / "dashboard" / "powerbi"

PROJ_NAME = "DS111_AI_Energy"
PROJ_DIR = PBI_ROOT / PROJ_NAME
MODEL_DIR = PROJ_DIR / f"{PROJ_NAME}.SemanticModel"
REPORT_DIR = PROJ_DIR / f"{PROJ_NAME}.Report"

THEME_FILENAME = "DS111ExecutiveNavy-b7e4c1a2.json"
VISUAL_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json"
REPORT_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.0.0/schema.json"

TASK_META = [
    ("text classification", "Phân loại văn bản", "Không sinh", 0, 1, "#257de0"),
    ("question answering", "Hỏi đáp trích xuất", "Không sinh", 0, 2, "#f47230"),
    ("image classification", "Phân loại ảnh", "Không sinh", 0, 3, "#00b894"),
    ("text generation", "Sinh văn bản", "Sinh nội dung", 1, 4, "#f2a600"),
    ("summarization", "Tóm tắt văn bản", "Sinh nội dung", 1, 5, "#ee7fac"),
]

MODEL_META = {
    "textattack/bert-base-uncased-SST-2": ("BERT-base-SST2", "Encoder-only (BERT)"),
    "distilbert-base-uncased-finetuned-sst-2-english": ("DistilBERT-SST2", "Encoder-only (DistilBERT)"),
    "deepset/roberta-base-squad2": ("RoBERTa-SQuAD2", "Encoder-only (RoBERTa)"),
    "distilbert-base-cased-distilled-squad": ("DistilBERT-SQuAD", "Encoder-only (DistilBERT)"),
    "microsoft/resnet-18": ("ResNet-18", "CNN (ResNet)"),
    "microsoft/resnet-50": ("ResNet-50", "CNN (ResNet)"),
    "google/vit-base-patch16-224": ("ViT-base-224", "Vision Transformer"),
    "distilgpt2": ("DistilGPT-2", "Decoder-only (GPT)"),
    "gpt2": ("GPT-2", "Decoder-only (GPT)"),
    "gpt2-medium": ("GPT-2 Medium", "Decoder-only (GPT)"),
    "t5-small": ("T5-small", "Encoder-Decoder (T5)"),
    "sshleifer/distilbart-cnn-12-6": ("DistilBART-CNN", "Encoder-Decoder (BART)"),
}

NAV_PAGES = [
    ("page1_tong_quan", "1. Tổng quan", "1. Tổng quan"),
    ("page2_cau_hinh", "2. Batch & Độ dài", "2. Batch & Độ dài"),
    ("page3_do_luong", "3. Đo lường & Kiểm chứng", "3. Đo lường & Kiểm chứng"),
    ("page4_chi_tiet", "4. Chi tiết mô hình", "4. Chi tiết mô hình"),
    ("page5_mo_phong", "5. Mô phỏng Poly2", "5. Mô phỏng Poly2"),
    ("page6_phan_bo", "6. Phân bố Điện năng", "6. Phân bố Điện năng"),
]

# Ngưỡng Key Result hiển thị ở Trang 1. Đổi ngưỡng ở đây rồi chạy lại script.
KR_BATCH_MIN = 5.0      # KR1: batch 1 → 8 giảm điện nhóm sinh nội dung ít nhất 5 lần (tức ≥ 80%)
KR_OUTPUT_MIN = 4.0     # KR2: output 100 → 20 token giảm điện ít nhất 4 lần
GOAL_CUT_MIN = 1 - 1 / KR_BATCH_MIN  # Goal: giảm ít nhất 80% điện, cùng ngưỡng với KR1 viết theo phần trăm
KR_PRED_ERR_MAX = 20.0  # KR3: sai số trung vị khi dự đoán mô hình mới đã đo trước 1 cấu hình (%)

# Trang 5: mốc tham số lấy đúng từ 12 mô hình đã đo (không làm tròn), cộng 1 mốc cố ý nằm ngoài vùng đo.
SIM_PARAMS_EXTRA = [500.0]
SIM_DEFAULT_MODEL = "gpt2"

# Design System Tokens (Executive Navy IBCS)
C_RAIL = "#0F243E"
C_RAIL_DIV = "#243E61"
C_RAIL_BTN = "#163052"
C_RAIL_ACTIVE = "#1E3E68"
C_RAIL_HOVER = "#234876"
C_NAVY = "#1F3A5F"
C_NAVY_DARK = "#0F243E"
C_AMBER = "#F18F01"
C_TEAL = "#0D9488"
C_BLUE = "#257DE0"
C_GREEN = "#2E7D32"
C_RED = "#C62828"
C_CANVAS = "#F4F6FA"
C_CARD = "#FFFFFF"
C_BORDER = "#E2E8F0"
C_TEXT = "#1E293B"
C_MUTED = "#64748B"
C_TRACK = "#E5EAF1"      # nền thanh tiến độ
C_MISS = "#C2410C"       # kết quả chưa tới mục tiêu


# =============================================================================
# LOW-LEVEL PBIR / TMDL HELPERS
# =============================================================================

# Thanh tiến độ ở Trang 1: measure -> (điểm cuối thanh, mục tiêu, càng cao càng tốt?, màu khi tới mục tiêu)
BULLETS = {
    "Goal Da giam": (1.0, GOAL_CUT_MIN, True, "#5FB87A"),
    "KR1 Batch": (8.0, KR_BATCH_MIN, True, C_GREEN),
    "KR2 Output": (8.0, KR_OUTPUT_MIN, True, C_GREEN),
    "KR3 Sai so": (40.0, KR_PRED_ERR_MAX, False, C_GREEN),
}


def vid(seed: str) -> str:
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:20]


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def lit_str(val: str) -> dict:
    escaped = val.replace("'", "''")
    return {"expr": {"Literal": {"Value": f"'{escaped}'"}}}


def lit_num(val: float | int, suffix: str = "D") -> dict:
    return {"expr": {"Literal": {"Value": f"{val}{suffix}"}}}


def lit_bool(val: bool) -> dict:
    return {"expr": {"Literal": {"Value": "true" if val else "false"}}}


def solid_color(hex_color: str) -> dict:
    return {"solid": {"color": lit_str(hex_color)}}


def col_proj(entity: str, prop: str, active: bool | None = None, display_name: str | None = None) -> dict:
    p: dict = {
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }
    if active is not None:
        p["active"] = active
    if display_name:
        p["displayName"] = display_name
    return p


def meas_proj(entity: str, prop: str, display_name: str | None = None) -> dict:
    p: dict = {
        "field": {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }
    if display_name:
        p["displayName"] = display_name
    return p


def agg_proj(entity: str, prop: str, func: int = 1, label_prefix: str = "Average of", display_name: str | None = None) -> dict:
    fn_map = {0: "Sum", 1: "Avg", 2: "Count", 3: "Min", 4: "Max", 6: "Median"}
    p: dict = {
        "field": {
            "Aggregation": {
                "Expression": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
                "Function": func,
            }
        },
        "queryRef": f"{fn_map[func]}({entity}.{prop})",
        "nativeQueryRef": f"{label_prefix} {prop}",
    }
    if display_name:
        p["displayName"] = display_name
    return p


def tmdl_name(name: str) -> str:
    if any(ch in name for ch in " -/()%·→[].,'+") or name[0].isdigit():
        return "'" + name.replace("'", "''") + "'"
    return name


def m_embedded_csv(csv_path: Path, col_types: list[tuple[str, str]]) -> str:
    raw = csv_path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    b64 = base64.b64encode(raw).decode("ascii")
    chunk_size = 2000
    chunks = [f'"{b64[i:i + chunk_size]}"' for i in range(0, len(b64), chunk_size)]
    if len(chunks) == 1:
        b64_expr = chunks[0]
    else:
        joined = ",\n\t\t\t\t\t".join(chunks)
        b64_expr = f"Text.Combine({{\n\t\t\t\t\t{joined}\n\t\t\t\t}})"
    type_pairs = ", ".join(f'{{"{c}", {t}}}' for c, t in col_types)
    return (
        "\t\t\tlet\n"
        f"\t\t\t\tEncoded = {b64_expr},\n"
        '\t\t\t\tSource = Csv.Document(Binary.FromText(Encoded, BinaryEncoding.Base64), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n'
        "\t\t\t\tPromoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),\n"
        f'\t\t\t\tTyped = Table.TransformColumnTypes(Promoted, {{{type_pairs}}}, "en-US")\n'
        "\t\t\tin\n"
        "\t\t\t\tTyped"
    )


def build_table_tmdl(table_name: str, csv_path: Path, columns: list[dict]) -> str:
    lines = [f"table {tmdl_name(table_name)}", ""]
    m_types = []
    tmdl_to_m = {"string": "type text", "int64": "Int64.Type", "double": "type number", "decimal": "type number"}
    for col in columns:
        cname = col["name"]
        dtype = col["dataType"]
        m_types.append((cname, tmdl_to_m[dtype]))
        lines.append(f"\tcolumn {tmdl_name(cname)}")
        lines.append(f"\t\tdataType: {dtype}")
        if col.get("isKey"):
            lines.append("\t\tisKey")
        if col.get("isHidden"):
            lines.append("\t\tisHidden")
        if col.get("formatString"):
            lines.append(f"\t\tformatString: {col['formatString']}")
        lines.append(f"\t\tsummarizeBy: {col.get('summarizeBy', 'none')}")
        lines.append(f"\t\tsourceColumn: {cname}")
        if col.get("sortByColumn"):
            lines.append(f"\t\tsortByColumn: {tmdl_name(col['sortByColumn'])}")
        lines.append("")

    lines.append(f"\tpartition {tmdl_name(table_name)} = m")
    lines.append("\t\tmode: import")
    lines.append("\t\tsource =")
    lines.append(m_embedded_csv(csv_path, m_types))
    lines.append("")
    return "\n".join(lines)


def build_calc_table_tmdl(table_name: str, columns: list[dict], dax_source: str) -> str:
    lines = [f"table {tmdl_name(table_name)}", ""]
    for col in columns:
        cname = col["name"]
        lines.append(f"\tcolumn {tmdl_name(cname)}")
        lines.append(f"\t\tdataType: {col['dataType']}")
        if col.get("isHidden"):
            lines.append("\t\tisHidden")
        if col.get("formatString"):
            lines.append(f"\t\tformatString: {col['formatString']}")
        lines.append(f"\t\tsummarizeBy: {col.get('summarizeBy', 'none')}")
        lines.append(f"\t\tsourceColumn: [{cname}]")
        if col.get("sortByColumn"):
            lines.append(f"\t\tsortByColumn: {tmdl_name(col['sortByColumn'])}")
        lines.append("")
    lines.append(f"\tpartition {tmdl_name(table_name)} = calculated")
    lines.append("\t\tmode: import")
    lines.append(f"\t\tsource = {dax_source}")
    lines.append("")
    return "\n".join(lines)


# =============================================================================
# 1. STANDALONE STAR SCHEMA DATA EXPORT (DIRECTLY FROM data/ & reports/)
# =============================================================================

def export_star_schema_csvs() -> tuple[float, float]:
    """Export all Star Schema CSVs directly from data/processed, data/reference, and reports/."""
    PBI_ROOT.mkdir(parents=True, exist_ok=True)

    clean = pd.read_csv(DATA_PROC / "dataset_clean.csv")
    by_cfg = pd.read_csv(DATA_PROC / "dataset_by_config.csv")
    luccioni = pd.read_csv(DATA_REF / "luccioni_table2.csv")
    consts = pd.read_csv(DATA_REF / "constants.csv")
    kq = pd.read_csv(REPORTS_DIR / "ket_qua_mo_hinh.csv")

    evn_price = float(consts.loc[consts["name"] == "evn_price_vnd_per_kwh", "value"].iloc[0])
    grid_co2 = float(consts.loc[consts["name"] == "grid_emission_g_per_kwh", "value"].iloc[0])

    # DimTask
    luc_map = luccioni.set_index("task")[["luccioni_kwh_per_1000q", "luccioni_std"]].to_dict("index")
    dim_task = pd.DataFrame([
        {
            "task": t,
            "task_vi": t_vi,
            "task_group": grp,
            "is_generative": is_gen,
            "sort_order": order,
            "color_hex": hx,
            "luccioni_kwh_per_1000q": float(luc_map[t]["luccioni_kwh_per_1000q"]),
            "luccioni_std": float(luc_map[t]["luccioni_std"]),
        }
        for t, t_vi, grp, is_gen, order, hx in TASK_META
    ])
    dim_task.to_csv(PBI_ROOT / "DimTask.csv", index=False, encoding="utf-8-sig")

    # DimModel
    task_grp_map = dict(zip(dim_task["task"], dim_task["task_group"]))
    mod_rows = (
        by_cfg[["model", "task", "params_million"]]
        .drop_duplicates()
        .sort_values(["task", "params_million"])
        .copy()
    )
    mod_rows["model_short"] = mod_rows["model"].map(lambda m: MODEL_META[m][0])
    mod_rows["architecture"] = mod_rows["model"].map(lambda m: MODEL_META[m][1])
    mod_rows["task_group"] = mod_rows["task"].map(task_grp_map)
    mod_rows.to_csv(PBI_ROOT / "DimModel.csv", index=False, encoding="utf-8-sig")

    # DimBatch: mức batch đã đo, lọc chung cho cả FactByConfig và FactRuns
    pd.DataFrame({"batch_size": sorted(by_cfg["batch_size"].unique())}).to_csv(
        PBI_ROOT / "DimBatch.csv", index=False, encoding="utf-8-sig")

    # Aggregate run-level NVML & power breakdown onto FactByConfig (93 rows)
    cfg_cols = ["task", "model", "batch_size", "input_len", "output_len"]
    c = clean.copy()
    c["gpu_wh_nvml"] = c["gpu_kwh_nvml"] * 1000.0 / c["n_queries"]
    c["gpu_w_cc"] = c["gpu_kwh"] * 3_600_000.0 / c["seconds"]
    c["gpu_w_nvml"] = c["gpu_kwh_nvml"] * 3_600_000.0 / c["seconds"]
    c["ram_w"] = c["ram_kwh"] * 3_600_000.0 / c["seconds"]
    c["cpu_w"] = c["cpu_kwh"] * 3_600_000.0 / c["seconds"]
    c["cc_nvml_ratio"] = c["gpu_kwh"] / c["gpu_kwh_nvml"]

    extra = (
        c.groupby(cfg_cols, as_index=False)
        .agg(
            gpu_wh_nvml_mean=("gpu_wh_nvml", "mean"),
            seconds_mean=("seconds", "mean"),
            gpu_w_cc_mean=("gpu_w_cc", "mean"),
            gpu_w_nvml_mean=("gpu_w_nvml", "mean"),
            ram_w_mean=("ram_w", "mean"),
            cpu_w_mean=("cpu_w", "mean"),
            cc_nvml_ratio_med=("cc_nvml_ratio", "median"),
            gpu_kwh_sum=("gpu_kwh", "sum"),
            ram_kwh_sum=("ram_kwh", "sum"),
            cpu_kwh_sum=("cpu_kwh", "sum"),
            kwh_sum=("kwh", "sum"),
            is_short_cfg=("flag_short", lambda s: int(s.astype(bool).any())),
        )
    )
    extra["gpu_share_pct"] = extra["gpu_kwh_sum"] / extra["kwh_sum"] * 100.0
    extra["ram_share_pct"] = extra["ram_kwh_sum"] / extra["kwh_sum"] * 100.0
    extra["cpu_share_pct"] = extra["cpu_kwh_sum"] / extra["kwh_sum"] * 100.0

    fact_cfg = by_cfg.merge(
        extra.drop(columns=["gpu_kwh_sum", "ram_kwh_sum", "cpu_kwh_sum", "kwh_sum"]),
        on=cfg_cols,
        how="left",
    )
    fact_cfg["model_short"] = fact_cfg["model"].map(lambda m: MODEL_META[m][0])
    fact_cfg["architecture"] = fact_cfg["model"].map(lambda m: MODEL_META[m][1])
    fact_cfg["task_group"] = fact_cfg["task"].map(task_grp_map)
    fact_cfg["config_key"] = (
        fact_cfg["model_short"]
        + " | b" + fact_cfg["batch_size"].astype(str)
        + " | i" + fact_cfg["input_len"].astype(str)
        + " | o" + fact_cfg["output_len"].astype(str)
    )
    fact_cfg["vnd_per_1m"] = fact_cfg["wh_per_query_mean"] * 1000.0 * evn_price
    fact_cfg["kgco2_per_1m"] = fact_cfg["wh_per_query_mean"] * grid_co2

    keep_cfg = [
        "config_key", "task", "task_group", "model", "model_short", "architecture",
        "params_million", "batch_size", "input_len", "output_len", "n_runs",
        "wh_per_query_mean", "wh_per_query_std", "gpu_wh_nvml_mean", "cv_pct",
        "ms_per_query_mean", "seconds_mean", "power_w_mean", "gpu_w_cc_mean",
        "gpu_w_nvml_mean", "ram_w_mean", "cpu_w_mean", "cc_nvml_ratio_med",
        "gpu_share_pct", "ram_share_pct", "cpu_share_pct",
        "vnd_per_1000q_mean", "vnd_per_1m", "co2_g_per_1000q_mean", "kgco2_per_1m",
        "log10_wh_per_query", "is_short_cfg",
    ]
    fact_cfg[keep_cfg].to_csv(PBI_ROOT / "FactByConfig.csv", index=False, encoding="utf-8-sig")

    # FactRuns (1,019 cleaned rows)
    keep_runs = [
        "task", "model", "params_million", "batch_size", "input_len", "output_len",
        "n_queries", "run_id", "seconds", "kwh", "gpu_kwh", "cpu_kwh", "ram_kwh",
        "gpu_kwh_nvml", "wh_per_query", "log10_wh_per_query", "vnd_per_1000q",
        "co2_g_per_1000q", "power_w", "ms_per_query", "flag_short",
    ]
    clean[keep_runs].to_csv(PBI_ROOT / "FactRuns.csv", index=False, encoding="utf-8-sig")

    # DimConstants
    consts.to_csv(PBI_ROOT / "DimConstants.csv", index=False, encoding="utf-8-sig")

    # ModelBenchmark (Bài 5)
    bench_df = pd.DataFrame({
        "model_name": kq.iloc[:, 0],
        "sort_order": range(1, len(kq) + 1),
        "A_R2": kq["A R2"],
        "A_med_pct": kq["A sai_trung_vi_%"],
        "B_R2": kq["B R2"],
        "B_med_pct": kq["B sai_trung_vi_%"],
        "B_p90_pct": kq["B sai_p90_%"],
        "B_gop_med_pct": kq["B_gop sai_trung_vi_%"],
        "B_macro_model_pct": kq["B_macro_mo_hinh_sai_%"],
        "B_macro_task_pct": kq["B_macro_task_sai_%"],
        "C_R2": kq["C R2"],
        "C_med_pct": kq["C sai_trung_vi_%"],
    })
    bench_df.to_csv(PBI_ROOT / "ModelBenchmark.csv", index=False, encoding="utf-8-sig")

    return evn_price, grid_co2


# =============================================================================
# 2. EXACT NATIVE DAX GENERATOR FOR POLY2 MODEL (models/poly2_log10_wh.joblib)
# =============================================================================

def measured_params() -> pd.DataFrame:
    """Return (task, model, params_million) of the 12 measured models, checked against the Poly2 domain."""
    cfg = pd.read_csv(DATA_PROC / "dataset_by_config.csv")
    rows = cfg[["task", "model", "params_million"]].drop_duplicates().reset_index(drop=True)
    dom = json.loads((MODELS_DIR / "poly2_log10_wh.json").read_text(encoding="utf-8"))["domain"]
    for r in rows.itertuples():
        lo, hi = dom[r.task]["params"]
        if not lo <= r.params_million <= hi:
            raise ValueError(f"{r.model}: {r.params_million}M nằm ngoài vùng đo {lo}–{hi}M của {r.task}")
    return rows


def sim_params_dax() -> str:
    values = sorted(set(measured_params()["params_million"]) | set(SIM_PARAMS_EXTRA))
    return 'DATATABLE ( "params_m", DOUBLE, { ' + ", ".join(f"{{{v}}}" for v in values) + " } )"


def sim_default_params() -> float:
    rows = measured_params()
    return float(rows.loc[rows["model"] == SIM_DEFAULT_MODEL, "params_million"].iloc[0])


def generate_poly2_dax(batch_override_expr: str | None = None) -> str:
    """Emit exact DAX calculation matching scikit-learn Poly2 pipeline to < 1e-14."""
    pipe = joblib.load(MODELS_DIR / "poly2_log10_wh.joblib")
    scaler = pipe.named_steps["standardscaler"]
    poly = pipe.named_steps["polynomialfeatures"]
    reg = pipe.named_steps["linearregression"]

    batch_expr = batch_override_expr or "SELECTEDVALUE ( Sim_Batch[batch_size], 1 )"

    lines = [
        'VAR _task = SELECTEDVALUE ( Sim_Task[task], "text generation" )',
        f"VAR _params = SELECTEDVALUE ( Sim_Params[params_m], {sim_default_params()} )",
        f"VAR _batch = {batch_expr}",
        'VAR _in_raw = SELECTEDVALUE ( Sim_InputLen[input_len], 128 )',
        'VAR _out_raw = SELECTEDVALUE ( Sim_OutputLen[output_len], 100 )',
        'VAR _is_gen = ( _task = "text generation" || _task = "summarization" )',
        'VAR _x0 = IF ( _task = "text classification", 1, 0 )',
        'VAR _x1 = IF ( _task = "question answering", 1, 0 )',
        'VAR _x2 = IF ( _task = "image classification", 1, 0 )',
        'VAR _x3 = IF ( _task = "text generation", 1, 0 )',
        'VAR _x4 = IF ( _task = "summarization", 1, 0 )',
        "VAR _x5 = LOG10 ( _params )",
        "VAR _x6 = LOG ( _batch, 2 )",
        'VAR _x7 = IF ( _task = "image classification", 0, _in_raw )',
        "VAR _x8 = IF ( _is_gen, _out_raw, 0 )",
    ]
    for i in range(9):
        lines.append(f"VAR _z{i} = ( _x{i} - ({scaler.mean_[i]:.15g}) ) / ({scaler.scale_[i]:.15g})")

    terms = [f"({reg.intercept_:.15g})"]
    for coef, pwr in zip(reg.coef_, poly.powers_):
        if abs(coef) < 1e-14:
            continue
        factors = []
        for j, e in enumerate(pwr):
            if e == 1:
                factors.append(f"_z{j}")
            elif e == 2:
                factors.append(f"_z{j} * _z{j}")
        terms.append(f"({coef:.15g}) * " + " * ".join(factors))

    lines.append("VAR _log10_wh = " + " + ".join(terms))
    lines.append("RETURN POWER ( 10, _log10_wh )")
    return "\n\t\t\t".join(lines)


def generate_domain_check_dax() -> str:
    meta = json.loads((MODELS_DIR / "poly2_log10_wh.json").read_text(encoding="utf-8"))
    dom = meta["domain"]
    checks = []
    for task, d in dom.items():
        pmin, pmax = d["params"]
        bmin, bmax = d["batch"]
        imin, imax = d["input"]
        omin, omax = d["output"]
        checks.append(
            f'"{task}", '
            f'IF ( _params >= {pmin} && _params <= {pmax} && _batch >= {bmin} && _batch <= {bmax} '
            f'&& _in_eff >= {imin} && _in_eff <= {imax} && _out_eff >= {omin} && _out_eff <= {omax}, '
            f'"", "Ngoài vùng đã đo, kết quả chỉ để tham khảo" )'
        )
    switch_body = ",\n\t\t\t\t".join(checks)
    return "\n\t\t\t".join([
        'VAR _task = SELECTEDVALUE ( Sim_Task[task], "text generation" )',
        f"VAR _params = SELECTEDVALUE ( Sim_Params[params_m], {sim_default_params()} )",
        "VAR _batch = SELECTEDVALUE ( Sim_Batch[batch_size], 1 )",
        "VAR _in_raw = SELECTEDVALUE ( Sim_InputLen[input_len], 128 )",
        "VAR _out_raw = SELECTEDVALUE ( Sim_OutputLen[output_len], 100 )",
        'VAR _is_gen = ( _task = "text generation" || _task = "summarization" )',
        'VAR _in_eff = IF ( _task = "image classification", 0, _in_raw )',
        "VAR _out_eff = IF ( _is_gen, _out_raw, 0 )",
        "RETURN",
        "\tSWITCH ( _task,",
        f"\t\t{switch_body},",
        '\t\t""',
        "\t)",
    ])


# =============================================================================
# 3. SEMANTIC MODEL BUILDER (TMDL v4.2 + CLEAN MODEL VIEW DIAGRAM LAYOUT)
# =============================================================================

def bullet_measures_tmdl() -> str:
    """Mỗi thanh tiến độ cần phần nền còn lại và màu (xanh khi tới mục tiêu, cam khi chưa)."""
    out = []
    for name, (end, target, higher_better, ok_hex) in BULLETS.items():
        op = ">=" if higher_better else "<="
        out.append(
            f"\tmeasure '{name} Nen' = MAX ( 0, {end:g} - [{name}] )\n\t\tisHidden\n\t\tdisplayFolder: 00. Muc tieu (Key Result)\n\n"
            f"\tmeasure '{name} Mau' = IF ( [{name}] {op} {target:g}, \"{ok_hex}\", \"{C_MISS}\" )\n\t\tisHidden\n\t\tdisplayFolder: 00. Muc tieu (Key Result)\n"
        )
    return "\n".join(out)


def build_semantic_model(evn_price: float, grid_co2: float) -> None:
    write_json(MODEL_DIR / "definition.pbism", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2",
        "settings": {"qnaEnabled": True},
    })

    def_dir = MODEL_DIR / "definition"
    write_text(def_dir / "database.tmdl", f"database {PROJ_NAME}\n\tcompatibilityLevel: 1567\n")

    all_tables = [
        "DimTask", "DimModel", "DimBatch", "FactByConfig", "FactRuns", "DimConstants", "ModelBenchmark", "_Measures",
        "Sim_Task", "Sim_Params", "Sim_Batch", "Sim_InputLen", "Sim_OutputLen",
        "Sim_VolumeM", "Sim_PUE", "Sim_BatchAxis", "Sim_PUEAxis",
    ]
    model_lines = [
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "",
        *[f"ref table {t}" for t in all_tables],
        "",
    ]
    write_text(def_dir / "model.tmdl", "\n".join(model_lines))

    # Core Star Schema Tables
    write_text(def_dir / "tables" / "DimTask.tmdl", build_table_tmdl(
        "DimTask", PBI_ROOT / "DimTask.csv",
        [
            {"name": "task", "dataType": "string", "isKey": True, "sortByColumn": "sort_order"},
            {"name": "task_vi", "dataType": "string", "sortByColumn": "sort_order"},
            {"name": "task_group", "dataType": "string"},
            {"name": "is_generative", "dataType": "int64", "formatString": "0"},
            {"name": "sort_order", "dataType": "int64", "formatString": "0"},
            {"name": "color_hex", "dataType": "string"},
            {"name": "luccioni_kwh_per_1000q", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "luccioni_std", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
        ],
    ))

    write_text(def_dir / "tables" / "DimModel.tmdl", build_table_tmdl(
        "DimModel", PBI_ROOT / "DimModel.csv",
        [
            {"name": "model", "dataType": "string", "isKey": True},
            {"name": "task", "dataType": "string"},
            {"name": "params_million", "dataType": "double", "formatString": "#,0.00", "summarizeBy": "average"},
            {"name": "model_short", "dataType": "string"},
            {"name": "architecture", "dataType": "string"},
            {"name": "task_group", "dataType": "string"},
        ],
    ))

    write_text(def_dir / "tables" / "DimBatch.tmdl", build_table_tmdl(
        "DimBatch", PBI_ROOT / "DimBatch.csv",
        [{"name": "batch_size", "dataType": "int64", "isKey": True, "formatString": "0"}],
    ))

    write_text(def_dir / "tables" / "FactByConfig.tmdl", build_table_tmdl(
        "FactByConfig", PBI_ROOT / "FactByConfig.csv",
        [
            {"name": "config_key", "dataType": "string", "isKey": True},
            {"name": "task", "dataType": "string"},
            {"name": "task_group", "dataType": "string"},
            {"name": "model", "dataType": "string"},
            {"name": "model_short", "dataType": "string"},
            {"name": "architecture", "dataType": "string"},
            {"name": "params_million", "dataType": "double", "formatString": "#,0.00"},
            {"name": "batch_size", "dataType": "int64", "formatString": "0"},
            {"name": "input_len", "dataType": "int64", "formatString": "0"},
            {"name": "output_len", "dataType": "int64", "formatString": "0"},
            {"name": "n_runs", "dataType": "int64", "formatString": "0", "summarizeBy": "sum"},
            {"name": "wh_per_query_mean", "dataType": "double", "formatString": "0.00000", "summarizeBy": "average"},
            {"name": "wh_per_query_std", "dataType": "double", "formatString": "0.00000", "summarizeBy": "average"},
            {"name": "gpu_wh_nvml_mean", "dataType": "double", "formatString": "0.00000", "summarizeBy": "average"},
            {"name": "cv_pct", "dataType": "double", "formatString": "0.00", "summarizeBy": "average"},
            {"name": "ms_per_query_mean", "dataType": "double", "formatString": "#,0.0", "summarizeBy": "average"},
            {"name": "seconds_mean", "dataType": "double", "formatString": "0.00", "summarizeBy": "average"},
            {"name": "power_w_mean", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "gpu_w_cc_mean", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "gpu_w_nvml_mean", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "ram_w_mean", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "cpu_w_mean", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "cc_nvml_ratio_med", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "gpu_share_pct", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "ram_share_pct", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "cpu_share_pct", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "vnd_per_1000q_mean", "dataType": "double", "formatString": "#,0.00", "summarizeBy": "average"},
            {"name": "vnd_per_1m", "dataType": "double", "formatString": "#,0", "summarizeBy": "average"},
            {"name": "co2_g_per_1000q_mean", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "kgco2_per_1m", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "log10_wh_per_query", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "is_short_cfg", "dataType": "int64", "formatString": "0"},
        ],
    ))

    write_text(def_dir / "tables" / "FactRuns.tmdl", build_table_tmdl(
        "FactRuns", PBI_ROOT / "FactRuns.csv",
        [
            {"name": "task", "dataType": "string"},
            {"name": "model", "dataType": "string"},
            {"name": "params_million", "dataType": "double", "formatString": "#,0.00"},
            {"name": "batch_size", "dataType": "int64", "formatString": "0"},
            {"name": "input_len", "dataType": "int64", "formatString": "0"},
            {"name": "output_len", "dataType": "int64", "formatString": "0"},
            {"name": "n_queries", "dataType": "int64", "formatString": "#,0", "summarizeBy": "sum"},
            {"name": "run_id", "dataType": "int64", "formatString": "0"},
            {"name": "seconds", "dataType": "double", "formatString": "0.00", "summarizeBy": "average"},
            {"name": "kwh", "dataType": "double", "formatString": "0.000000", "summarizeBy": "sum"},
            {"name": "gpu_kwh", "dataType": "double", "formatString": "0.000000", "summarizeBy": "sum"},
            {"name": "cpu_kwh", "dataType": "double", "formatString": "0.000000", "summarizeBy": "sum"},
            {"name": "ram_kwh", "dataType": "double", "formatString": "0.000000", "summarizeBy": "sum"},
            {"name": "gpu_kwh_nvml", "dataType": "double", "formatString": "0.000000", "summarizeBy": "sum"},
            {"name": "wh_per_query", "dataType": "double", "formatString": "0.00000", "summarizeBy": "average"},
            {"name": "log10_wh_per_query", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "vnd_per_1000q", "dataType": "double", "formatString": "#,0.00", "summarizeBy": "average"},
            {"name": "co2_g_per_1000q", "dataType": "double", "formatString": "0.000", "summarizeBy": "average"},
            {"name": "power_w", "dataType": "double", "formatString": "0.0", "summarizeBy": "average"},
            {"name": "ms_per_query", "dataType": "double", "formatString": "#,0.0", "summarizeBy": "average"},
            {"name": "flag_short", "dataType": "string"},
        ],
    ))

    write_text(def_dir / "tables" / "DimConstants.tmdl", build_table_tmdl(
        "DimConstants", PBI_ROOT / "DimConstants.csv",
        [
            {"name": "name", "dataType": "string", "isKey": True},
            {"name": "value", "dataType": "double", "formatString": "#,0.0000"},
            {"name": "unit", "dataType": "string"},
            {"name": "source", "dataType": "string"},
            {"name": "source_url", "dataType": "string"},
            {"name": "date_accessed", "dataType": "string"},
            {"name": "note", "dataType": "string"},
        ],
    ))

    write_text(def_dir / "tables" / "ModelBenchmark.tmdl", build_table_tmdl(
        "ModelBenchmark", PBI_ROOT / "ModelBenchmark.csv",
        [
            {"name": "model_name", "dataType": "string", "isKey": True, "sortByColumn": "sort_order"},
            {"name": "sort_order", "dataType": "int64", "formatString": "0"},
            {"name": "A_R2", "dataType": "double", "formatString": "0.000"},
            {"name": "A_med_pct", "dataType": "double", "formatString": "0.0"},
            {"name": "B_R2", "dataType": "double", "formatString": "0.000"},
            {"name": "B_med_pct", "dataType": "double", "formatString": "0.0"},
            {"name": "B_p90_pct", "dataType": "double", "formatString": "0.0"},
            {"name": "B_gop_med_pct", "dataType": "double", "formatString": "0.0"},
            {"name": "B_macro_model_pct", "dataType": "double", "formatString": "0.0"},
            {"name": "B_macro_task_pct", "dataType": "double", "formatString": "0.0"},
            {"name": "C_R2", "dataType": "double", "formatString": "0.000"},
            {"name": "C_med_pct", "dataType": "double", "formatString": "0.0"},
        ],
    ))

    # Native Power BI What-If Parameter Tables (Page 5 Poly2 Simulator)
    write_text(def_dir / "tables" / "Sim_Task.tmdl", build_calc_table_tmdl(
        "Sim_Task",
        [
            {"name": "task", "dataType": "string", "sortByColumn": "sort_order"},
            {"name": "sort_order", "dataType": "int64", "formatString": "0", "isHidden": True},
        ],
        'DATATABLE ( "task", STRING, "sort_order", INTEGER, { '
        '{"text generation", 1}, {"summarization", 2}, {"image classification", 3}, '
        '{"question answering", 4}, {"text classification", 5} } )',
    ))

    write_text(def_dir / "tables" / "Sim_Params.tmdl", build_calc_table_tmdl(
        "Sim_Params",
        [{"name": "params_m", "dataType": "double", "formatString": "#,0.00"}],
        sim_params_dax(),
    ))

    write_text(def_dir / "tables" / "Sim_Batch.tmdl", build_calc_table_tmdl(
        "Sim_Batch",
        [{"name": "batch_size", "dataType": "int64", "formatString": "0"}],
        'DATATABLE ( "batch_size", INTEGER, { {1}, {2}, {4}, {8}, {16}, {32} } )',
    ))

    write_text(def_dir / "tables" / "Sim_InputLen.tmdl", build_calc_table_tmdl(
        "Sim_InputLen",
        [{"name": "input_len", "dataType": "int64", "formatString": "0"}],
        'DATATABLE ( "input_len", INTEGER, { {0}, {32}, {64}, {128}, {256} } )',
    ))

    write_text(def_dir / "tables" / "Sim_OutputLen.tmdl", build_calc_table_tmdl(
        "Sim_OutputLen",
        [{"name": "output_len", "dataType": "int64", "formatString": "0"}],
        'DATATABLE ( "output_len", INTEGER, { {0}, {20}, {50}, {100}, {150} } )',
    ))

    write_text(def_dir / "tables" / "Sim_VolumeM.tmdl", build_calc_table_tmdl(
        "Sim_VolumeM",
        [{"name": "queries_m", "dataType": "int64", "formatString": "#,0"}],
        'DATATABLE ( "queries_m", INTEGER, { {1}, {5}, {10}, {25}, {50}, {100} } )',
    ))

    write_text(def_dir / "tables" / "Sim_PUE.tmdl", build_calc_table_tmdl(
        "Sim_PUE",
        [
            {"name": "pue_label", "dataType": "string", "sortByColumn": "sort_order"},
            {"name": "pue_value", "dataType": "double", "formatString": "0.00"},
            {"name": "sort_order", "dataType": "int64", "formatString": "0", "isHidden": True},
        ],
        'DATATABLE ( "pue_label", STRING, "pue_value", DOUBLE, "sort_order", INTEGER, { '
        '{"1.00 (Colab/GPU)", 1.00, 1}, {"1.20 (Cloud tối ưu)", 1.20, 2}, '
        '{"1.58 (TB Datacenter)", 1.58, 3}, {"2.00 (On-prem cũ)", 2.00, 4} } )',
    ))

    # Disconnected scenario axes for Page 5 comparison charts (never collapsed by top slicers!)
    write_text(def_dir / "tables" / "Sim_BatchAxis.tmdl", build_calc_table_tmdl(
        "Sim_BatchAxis",
        [
            {"name": "batch_label", "dataType": "string", "sortByColumn": "batch_size"},
            {"name": "batch_size", "dataType": "int64", "formatString": "0"},
        ],
        'DATATABLE ( "batch_label", STRING, "batch_size", INTEGER, { '
        '{"Batch 1", 1}, {"Batch 4", 4}, {"Batch 8", 8}, {"Batch 16", 16}, {"Batch 32", 32} } )',
    ))

    write_text(def_dir / "tables" / "Sim_PUEAxis.tmdl", build_calc_table_tmdl(
        "Sim_PUEAxis",
        [
            {"name": "pue_label", "dataType": "string", "sortByColumn": "sort_order"},
            {"name": "pue_value", "dataType": "double", "formatString": "0.00"},
            {"name": "sort_order", "dataType": "int64", "formatString": "0", "isHidden": True},
        ],
        'DATATABLE ( "pue_label", STRING, "pue_value", DOUBLE, "sort_order", INTEGER, { '
        '{"PUE 1.00 (GPU)", 1.00, 1}, {"PUE 1.20 (Cloud)", 1.20, 2}, '
        '{"PUE 1.58 (TB toàn cầu)", 1.58, 3}, {"PUE 2.00 (On-prem)", 2.00, 4} } )',
    ))

    # Dedicated _Measures table with 30+ Executive & Native Poly2 DAX Measures
    poly2_current = generate_poly2_dax()
    bullet_measures = bullet_measures_tmdl()
    # TMDL: chuỗi mở đầu bằng dấu nháy phải bọc thêm nháy và nhân đôi nháy bên trong
    quote = lambda f: '"' + f.replace('"', '""') + '"'
    fmt_times, fmt_error, fmt_cut = quote('"Giảm "0.00" lần"'), quote('"Sai "0.0"%"'), quote('"Giảm "0%')
    poly2_b8 = generate_poly2_dax("8")
    poly2_axis = generate_poly2_dax("SELECTEDVALUE ( Sim_BatchAxis[batch_size], 1 )")
    domain_check = generate_domain_check_dax()

    measures_tmdl = f"""table _Measures

\tmeasure 'So cau hinh' = COUNTROWS ( FactByConfig )
\t\tformatString: #,0
\t\tdisplayFolder: 01. KPI Tong quan

\tmeasure 'So lan do sach' = COUNTROWS ( FactRuns )
\t\tformatString: #,0
\t\tdisplayFolder: 01. KPI Tong quan

\tmeasure 'Wh Trung vi' = MEDIAN ( FactByConfig[wh_per_query_mean] )
\t\tformatString: 0.00000 "Wh"
\t\tdisplayFolder: 01. KPI Tong quan

\tmeasure 'Wh Trung binh' = AVERAGE ( FactByConfig[wh_per_query_mean] )
\t\tformatString: 0.00000 "Wh"
\t\tdisplayFolder: 01. KPI Tong quan

\tmeasure 'VND 1M Trung vi' = MEDIAN ( FactByConfig[vnd_per_1m] )
\t\tformatString: #,0 "VND"
\t\tdisplayFolder: 01. KPI Tong quan

\tmeasure 'kgCO2 1M Trung vi' = MEDIAN ( FactByConfig[kgco2_per_1m] )
\t\tformatString: 0.00 "kg CO2"
\t\tdisplayFolder: 01. KPI Tong quan

\tmeasure 'Bien do Dat Re' = DIVIDE ( MAX ( FactByConfig[wh_per_query_mean] ), MIN ( FactByConfig[wh_per_query_mean] ) )
\t\tformatString: #,0"×"
\t\tdisplayFolder: 01. KPI Tong quan

\tmeasure 'Truc VND' = 3.2 * MAXX ( ALLSELECTED ( DimTask[task] ), [VND 1M Trung vi] )
\t\tisHidden
\t\tdisplayFolder: 01. KPI Tong quan

\tmeasure 'Truc ms tren' = 2.2 * MAXX ( ALLSELECTED ( DimTask[task] ), [ms per Query] )
\t\tisHidden
\t\tdisplayFolder: 01. KPI Tong quan

\tmeasure 'Truc ms duoi' = -2.6 * MAXX ( ALLSELECTED ( DimTask[task] ), [ms per Query] )
\t\tisHidden
\t\tdisplayFolder: 01. KPI Tong quan

\tmeasure 'ms per Query' = MEDIAN ( FactByConfig[ms_per_query_mean] )
\t\tformatString: #,0.0 "ms"
\t\tdisplayFolder: 01. KPI Tong quan

\tmeasure 'Params M' = AVERAGE ( FactByConfig[params_million] )
\t\tformatString: #,0.00 "M"
\t\tdisplayFolder: 01. KPI Tong quan

\tmeasure 'KR1 Batch' = CALCULATE ( [He so giam Batch 1-8], REMOVEFILTERS (), DimTask[is_generative] = 1 )
\t\tformatString: {fmt_times}
\t\tdisplayFolder: 00. Muc tieu (Key Result)

\tmeasure 'KR2 Output' = CALCULATE ( [Tang Output 20-100], REMOVEFILTERS () )
\t\tformatString: {fmt_times}
\t\tdisplayFolder: 00. Muc tieu (Key Result)

\tmeasure 'KR3 Sai so' = CALCULATE ( [Poly2 B Sai TV], REMOVEFILTERS () )
\t\tformatString: {fmt_error}
\t\tdisplayFolder: 00. Muc tieu (Key Result)

\tmeasure 'Goal Da giam' = IF ( NOT ISBLANK ( [KR1 Batch] ), 1 - DIVIDE ( 1, [KR1 Batch] ) )
\t\tformatString: {fmt_cut}
\t\tdisplayFolder: 00. Muc tieu (Key Result)

{bullet_measures}
\tmeasure 'He so giam Batch 1-8' =
\t\t\tVAR _pairs =
\t\t\t    SUMMARIZE ( FactByConfig, FactByConfig[model], FactByConfig[input_len], FactByConfig[output_len] )
\t\t\tRETURN
\t\t\t    MEDIANX (
\t\t\t        _pairs,
\t\t\t        VAR _b1 = CALCULATE ( AVERAGE ( FactByConfig[wh_per_query_mean] ), REMOVEFILTERS ( DimBatch ), FactByConfig[batch_size] = 1 )
\t\t\t        VAR _b8 = CALCULATE ( AVERAGE ( FactByConfig[wh_per_query_mean] ), REMOVEFILTERS ( DimBatch ), FactByConfig[batch_size] = 8 )
\t\t\t        RETURN IF ( NOT ISBLANK ( _b1 ) && NOT ISBLANK ( _b8 ), DIVIDE ( _b1, _b8 ) )
\t\t\t    )
\t\tformatString: 0.00"×"
\t\tdisplayFolder: 02. Toi uu Batch & Cau hinh

\tmeasure 'Giam Batch 1-8 Sinh' =
\t\t\tCALCULATE ( [He so giam Batch 1-8], DimTask[is_generative] = 1 )
\t\tformatString: 0.00"×"
\t\tdisplayFolder: 02. Toi uu Batch & Cau hinh

\tmeasure 'Giam Batch 1-8 Khong sinh' =
\t\t\tCALCULATE ( [He so giam Batch 1-8], DimTask[is_generative] = 0 )
\t\tformatString: 0.00"×"
\t\tdisplayFolder: 02. Toi uu Batch & Cau hinh

\tmeasure 'Tang Output 20-100' =
\t\t\tMEDIANX (
\t\t\t    FILTER ( FactByConfig, FactByConfig[output_len] = 20 ),
\t\t\t    VAR _m = FactByConfig[model]
\t\t\t    VAR _b = FactByConfig[batch_size]
\t\t\t    VAR _i = FactByConfig[input_len]
\t\t\t    VAR _w20 = FactByConfig[wh_per_query_mean]
\t\t\t    VAR _w100 =
\t\t\t        CALCULATE (
\t\t\t            AVERAGE ( FactByConfig[wh_per_query_mean] ),
\t\t\t            REMOVEFILTERS ( FactByConfig ),
\t\t\t            FactByConfig[model] = _m,
\t\t\t            FactByConfig[batch_size] = _b,
\t\t\t            FactByConfig[input_len] = _i,
\t\t\t            FactByConfig[output_len] = 100
\t\t\t        )
\t\t\t    RETURN DIVIDE ( _w100, _w20 )
\t\t\t)
\t\tformatString: 0.00"×"
\t\tdisplayFolder: 02. Toi uu Batch & Cau hinh

\tmeasure 'GPU Share' = DIVIDE ( SUM ( FactRuns[gpu_kwh] ), SUM ( FactRuns[kwh] ) )
\t\tformatString: 0.0%
\t\tdisplayFolder: 03. Co cau & Do luong

\tmeasure 'RAM Share' = DIVIDE ( SUM ( FactRuns[ram_kwh] ), SUM ( FactRuns[kwh] ) )
\t\tformatString: 0.0%
\t\tdisplayFolder: 03. Co cau & Do luong

\tmeasure 'CPU Share' = DIVIDE ( SUM ( FactRuns[cpu_kwh] ), SUM ( FactRuns[kwh] ) )
\t\tformatString: 0.0%
\t\tdisplayFolder: 03. Co cau & Do luong

\tmeasure 'Wh NVML Trung vi' = MEDIAN ( FactByConfig[gpu_wh_nvml_mean] )
\t\tformatString: 0.00000 "Wh"
\t\tdisplayFolder: 03. Co cau & Do luong

\tmeasure 'Ti so CC NVML' = MEDIAN ( FactByConfig[cc_nvml_ratio_med] )
\t\tformatString: 0.000
\t\tdisplayFolder: 03. Co cau & Do luong

\tmeasure 'GPU NVML W' = MEDIAN ( FactByConfig[gpu_w_nvml_mean] )
\t\tformatString: 0.0 "W"
\t\tdisplayFolder: 03. Co cau & Do luong

\tmeasure 'CV Trung vi' = MEDIAN ( FactByConfig[cv_pct] )
\t\tformatString: 0.00"%"
\t\tdisplayFolder: 03. Co cau & Do luong

\tmeasure 'T4 kWh 1000q' = AVERAGE ( FactByConfig[wh_per_query_mean] )
\t\tformatString: 0.00000 "kWh"
\t\tdisplayFolder: 04. So sanh Luccioni

\tmeasure 'Luccioni kWh 1000q' = AVERAGE ( DimTask[luccioni_kwh_per_1000q] )
\t\tformatString: 0.000 "kWh"
\t\tdisplayFolder: 04. So sanh Luccioni

\tmeasure 'Ti so Luccioni' = DIVIDE ( [Luccioni kWh 1000q], [T4 kWh 1000q] )
\t\tformatString: 0.0"×"
\t\tdisplayFolder: 04. So sanh Luccioni

\tmeasure 'Poly2 B Sai TV' = CALCULATE ( AVERAGE ( ModelBenchmark[B_med_pct] ), ModelBenchmark[sort_order] = 4 )
\t\tformatString: 0.0"%"
\t\tdisplayFolder: 04. So sanh Luccioni

\tmeasure 'Sim Wh Du doan' =
\t\t\t{poly2_current}
\t\tformatString: 0.00000 "Wh"
\t\tdisplayFolder: 05. Mo phong Poly2 (DAX)

\tmeasure 'Sim Wh Batch 8' =
\t\t\t{poly2_b8}
\t\tformatString: 0.00000 "Wh"
\t\tdisplayFolder: 05. Mo phong Poly2 (DAX)

\tmeasure 'Sim Chi phi Thang VND' =
\t\t\tVAR _wh = [Sim Wh Du doan]
\t\t\tVAR _vol = SELECTEDVALUE ( Sim_VolumeM[queries_m], 10 )
\t\t\tVAR _pue = SELECTEDVALUE ( Sim_PUE[pue_value], 1.20 )
\t\t\tRETURN
\t\t\t    _wh * _vol * 1000 * _pue * {evn_price}
\t\tformatString: #,0 "VND"
\t\tdisplayFolder: 05. Mo phong Poly2 (DAX)

\tmeasure 'Sim CO2 Thang kg' =
\t\t\tVAR _wh = [Sim Wh Du doan]
\t\t\tVAR _vol = SELECTEDVALUE ( Sim_VolumeM[queries_m], 10 )
\t\t\tVAR _pue = SELECTEDVALUE ( Sim_PUE[pue_value], 1.20 )
\t\t\tRETURN
\t\t\t    _wh * _vol * _pue * {grid_co2}
\t\tformatString: #,0.0 "kg CO2"
\t\tdisplayFolder: 05. Mo phong Poly2 (DAX)

\tmeasure 'Sim Tiet kiem Batch 8 VND' =
\t\t\tVAR _wh_now = [Sim Wh Du doan]
\t\t\tVAR _wh_b8 = [Sim Wh Batch 8]
\t\t\tVAR _vol = SELECTEDVALUE ( Sim_VolumeM[queries_m], 10 )
\t\t\tVAR _pue = SELECTEDVALUE ( Sim_PUE[pue_value], 1.20 )
\t\t\tRETURN
\t\t\t    MAX ( 0, ( _wh_now - _wh_b8 ) * _vol * 1000 * _pue * {evn_price} )
\t\tformatString: #,0 "VND"
\t\tdisplayFolder: 05. Mo phong Poly2 (DAX)

\tmeasure 'Sim Wh Theo Batch Axis' =
\t\t\t{poly2_axis}
\t\tformatString: 0.00000 "Wh"
\t\tdisplayFolder: 05. Mo phong Poly2 (DAX)

\tmeasure 'Sim Chi phi theo Batch' =
\t\t\tVAR _wh_b = [Sim Wh Theo Batch Axis]
\t\t\tVAR _vol = SELECTEDVALUE ( Sim_VolumeM[queries_m], 10 )
\t\t\tVAR _pue = SELECTEDVALUE ( Sim_PUE[pue_value], 1.20 )
\t\t\tRETURN
\t\t\t    _wh_b * _vol * 1000 * _pue * {evn_price}
\t\tformatString: #,0 "VND"
\t\tdisplayFolder: 05. Mo phong Poly2 (DAX)

\tmeasure 'Sim Chi phi Nam theo PUE' =
\t\t\tVAR _wh = [Sim Wh Du doan]
\t\t\tVAR _vol = SELECTEDVALUE ( Sim_VolumeM[queries_m], 10 )
\t\t\tVAR _pue_ax = SELECTEDVALUE ( Sim_PUEAxis[pue_value], 1.20 )
\t\t\tRETURN
\t\t\t    _wh * _vol * 1000 * _pue_ax * {evn_price} * 12
\t\tformatString: #,0 "VND"
\t\tdisplayFolder: 05. Mo phong Poly2 (DAX)

\tmeasure 'Sim Canh bao mien' =
\t\t\t{domain_check}
\t\tdisplayFolder: 05. Mo phong Poly2 (DAX)

\tcolumn _Placeholder
\t\tdataType: int64
\t\tisHidden
\t\tsummarizeBy: none
\t\tsourceColumn: [Value]

\tpartition _Measures = calculated
\t\tmode: import
\t\tsource = {{ 0 }}
"""
    write_text(def_dir / "tables" / "_Measures.tmdl", measures_tmdl)
    # Also export readable measures.dax reference
    write_text(PBI_ROOT / "measures.dax", measures_tmdl)

    # Star Schema Relationships (clean 1:* Single direction)
    rels_tmdl = """relationship 'FactByConfig_to_DimTask'
\tfromColumn: FactByConfig.task
\ttoColumn: DimTask.task

relationship 'FactByConfig_to_DimModel'
\tfromColumn: FactByConfig.model
\ttoColumn: DimModel.model

relationship 'FactRuns_to_DimTask'
\tfromColumn: FactRuns.task
\ttoColumn: DimTask.task

relationship 'FactRuns_to_DimModel'
\tfromColumn: FactRuns.model
\ttoColumn: DimModel.model

relationship 'FactByConfig_to_DimBatch'
\tfromColumn: FactByConfig.batch_size
\ttoColumn: DimBatch.batch_size

relationship 'FactRuns_to_DimBatch'
\tfromColumn: FactRuns.batch_size
\ttoColumn: DimBatch.batch_size
"""
    write_text(def_dir / "relationships.tmdl", rels_tmdl)

    # Clean Star Schema Model View Diagram Layout (textbook arrangement!)
    nodes = [
        ("DimTask", 80, 30, 230, 220),
        ("DimModel", 420, 30, 230, 200),
        ("DimBatch", 330, 245, 160, 60),
        ("FactByConfig", 80, 320, 250, 320),
        ("FactRuns", 420, 320, 250, 320),
        ("_Measures", 760, 30, 240, 280),
        ("ModelBenchmark", 760, 360, 240, 240),
        ("DimConstants", 1060, 30, 220, 190),
        ("Sim_Task", 1060, 250, 190, 110),
        ("Sim_Params", 1060, 380, 190, 100),
        ("Sim_Batch", 1060, 500, 190, 100),
        ("Sim_InputLen", 1280, 30, 190, 100),
        ("Sim_OutputLen", 1280, 150, 190, 100),
        ("Sim_VolumeM", 1280, 270, 190, 100),
        ("Sim_PUE", 1280, 390, 190, 110),
        ("Sim_BatchAxis", 1280, 520, 190, 110),
        ("Sim_PUEAxis", 1500, 30, 190, 110),
    ]
    write_json(MODEL_DIR / "diagramLayout.json", {
        "version": "1.1.0",
        "diagrams": [{
            "ordinal": 0,
            "scrollPosition": {"x": 0, "y": 0},
            "nodes": [
                {
                    "location": {"x": x, "y": y},
                    "nodeIndex": name,
                    "nodeLineageTag": vid(f"node_{name}"),
                    "size": {"height": h, "width": w},
                }
                for name, x, y, w, h in nodes
            ],
            "name": "DS111 Star Schema",
            "zoomValue": 85,
            "pinKeyFieldsToTop": True,
            "showExtraHeaderInfo": False,
            "hideKeyFieldsWhenCollapsed": False,
            "tablesLocked": False,
        }],
        "selectedDiagram": "DS111 Star Schema",
        "defaultDiagram": "DS111 Star Schema",
    })


# =============================================================================
# 4. EXECUTIVE PBIR REPORT VISUAL BUILDERS (OFFICIAL MICROSOFT 2.9.0 SCHEMA)
# =============================================================================

def vco_card(title: str | None = None, pad: int = 8, radius: int = 8) -> dict:
    vco: dict = {
        "background": [{"properties": {"show": lit_bool(True), "color": solid_color(C_CARD), "transparency": lit_num(0)}}],
        "border": [{"properties": {"show": lit_bool(True), "color": solid_color(C_BORDER), "radius": lit_num(radius)}}],
        "dropShadow": [{"properties": {"show": lit_bool(False)}}],
        "padding": [{"properties": {"top": lit_num(pad), "bottom": lit_num(pad), "left": lit_num(pad), "right": lit_num(pad)}}],
    }
    if title is not None:
        vco["title"] = [{
            "properties": {
                "show": lit_bool(True),
                "text": lit_str(title),
                "titleWrap": lit_bool(True),
                "fontFamily": lit_str("Segoe UI Semibold"),
                "fontSize": lit_num(10.5),
                "fontColor": solid_color(C_NAVY_DARK),
            }
        }]
    return vco


def make_rect(page_id: str, key: str, x: int, y: int, w: int, h: int, fill_hex: str, z: int = 0, radius: int = 0, line_hex: str | None = None) -> dict:
    shape_props = {"tileShape": lit_str("rectangleRounded" if radius > 0 else "rectangle")}
    if radius > 0:
        shape_props["rectangleRoundedCurve"] = lit_num(radius, "L")
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_rect_{key}"),
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "shape",
            "objects": {
                "shape": [{"properties": shape_props}],
                "fill": [{"properties": {"fillColor": solid_color(fill_hex), "transparency": lit_num(0)}, "selector": {"id": "default"}}],
                "outline": (
                    [{"properties": {"show": lit_bool(True)}}, {"properties": {"lineColor": solid_color(line_hex), "weight": lit_num(1)}, "selector": {"id": "default"}}]
                    if line_hex
                    else [{"properties": {"show": lit_bool(False)}}]
                ),
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": lit_bool(False)}}],
                "border": [{"properties": {"show": lit_bool(False)}}],
                "padding": [{"properties": {"top": lit_num(0), "bottom": lit_num(0), "left": lit_num(0), "right": lit_num(0)}}],
            },
        },
    }


def make_textbox(page_id: str, key: str, x: int, y: int, w: int, h: int, paragraphs: list[dict], z: int = 20, bg_hex: str | None = None, radius: int = 0) -> dict:
    vco: dict = {
        "background": [{"properties": {"show": lit_bool(bg_hex is not None), **({"color": solid_color(bg_hex), "transparency": lit_num(0)} if bg_hex else {})}}],
        "border": [{"properties": {"show": lit_bool(False), **({"radius": lit_num(radius)} if radius > 0 else {})}}],
        "padding": [{"properties": {"top": lit_num(0), "bottom": lit_num(0), "left": lit_num(0), "right": lit_num(0)}}],
    }
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_txt_{key}"),
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]},
            "visualContainerObjects": vco,
        },
    }


def make_action_button(
    page_id: str,
    key: str,
    label: str,
    x: int,
    y: int,
    w: int,
    h: int,
    action_type: str,
    nav_target: str | None = None,
    is_active: bool = False,
    fill_default: str = C_RAIL_BTN,
    fill_hover: str = C_RAIL_HOVER,
    text_color: str = "#CBD5E1",
    font_size: float = 9.5,
    h_align: str = "left",
    outline_color: str | None = None,
    z: int = 60,
) -> dict:
    link_props: dict = {"show": lit_bool(True), "type": lit_str(action_type)}
    if nav_target:
        link_props["navigationSection"] = lit_str(nav_target)
    objs: dict = {
        "text": [
            {"properties": {"show": lit_bool(True)}},
            {
                "properties": {
                    "text": lit_str(label),
                    "fontFamily": lit_str("Segoe UI Semibold" if is_active else "Segoe UI"),
                    "fontSize": lit_num(font_size),
                    "fontColor": solid_color("#FFFFFF" if is_active else text_color),
                    "horizontalAlignment": lit_str(h_align),
                    "leftPadding": lit_num(12 if h_align == "left" else 4, "L"),
                },
                "selector": {"id": "default"},
            },
            {
                "properties": {
                    "text": lit_str(label),
                    "fontFamily": lit_str("Segoe UI Semibold"),
                    "fontSize": lit_num(font_size),
                    "fontColor": solid_color("#FFFFFF"),
                    "horizontalAlignment": lit_str(h_align),
                    "leftPadding": lit_num(12 if h_align == "left" else 4, "L"),
                },
                "selector": {"id": "hover"},
            },
        ],
        "icon": [{"properties": {"show": lit_bool(False)}}],
        "fill": [
            {"properties": {"show": lit_bool(True)}},
            {"properties": {"fillColor": solid_color(C_RAIL_ACTIVE if is_active else fill_default), "transparency": lit_num(0)}, "selector": {"id": "default"}},
            {"properties": {"fillColor": solid_color(fill_hover), "transparency": lit_num(0)}, "selector": {"id": "hover"}},
        ],
        "outline": (
            [
                {"properties": {"show": lit_bool(True)}},
                {"properties": {"lineColor": solid_color(outline_color), "weight": lit_num(1)}, "selector": {"id": "default"}},
            ]
            if outline_color
            else [{"properties": {"show": lit_bool(False)}}]
        ),
        "shape": [
            {"properties": {"tileShape": lit_str("rectangleRounded"), "rectangleRoundedCurve": lit_num(6, "L")}},
            {"properties": {"tileShape": lit_str("rectangleRounded")}, "selector": {"id": "default"}},
        ],
    }
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_btn_{key}"),
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "actionButton",
            "objects": objs,
            "visualContainerObjects": {
                "background": [{"properties": {"show": lit_bool(False)}}],
                "border": [{"properties": {"show": lit_bool(False)}}],
                "padding": [{"properties": {"top": lit_num(0), "bottom": lit_num(0), "left": lit_num(0), "right": lit_num(0)}}],
                "visualLink": [{"properties": link_props}],
            },
            "drillFilterOtherVisuals": True,
        },
        "howCreated": "InsertVisualButton",
    }


def make_slicer(
    page_id: str,
    key: str,
    entity: str,
    col: str,
    label: str,
    x: int,
    y: int,
    w: int,
    h: int = 76,
    pad: int = 6,
    sync_group: str | None = None,
    z: int = 400,
    default: str | None = None,
) -> dict:
    vis: dict = {
        "visualType": "slicer",
        "query": {"queryState": {"Values": {"projections": [col_proj(entity, col)]}}},
        "objects": {
            "data": [{"properties": {"mode": lit_str("Dropdown")}}],
            "header": [{"properties": {
                "show": lit_bool(True),
                "text": lit_str(label),
                "fontFamily": lit_str("Segoe UI Semibold"),
                "fontColor": solid_color(C_NAVY),
                "textSize": lit_num(9.5),
            }}],
            "items": [{"properties": {
                "fontColor": solid_color(C_TEXT),
                "textSize": lit_num(9),
            }}],
        },
        "visualContainerObjects": vco_card(title=None, pad=pad, radius=6),
    }
    if default is not None:  # giá trị chọn sẵn, viết theo kiểu literal của Power BI: 'chữ', 8L, 1.5D
        vis["objects"]["general"] = [{"properties": {"filter": {"filter": {
            "Version": 2,
            "From": [{"Name": "s", "Entity": entity, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": col}}],
                "Values": [[{"Literal": {"Value": default}}]],
            }}}],
        }}}}]
    if sync_group:
        vis["syncGroup"] = {
            "groupName": sync_group,
            "fieldChanges": True,
            "filterChanges": True,
        }
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_sl_{key}"),
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": vis,
    }


NO_CHROME = {
    "title": [{"properties": {"show": lit_bool(False)}}],
    "dropShadow": [{"properties": {"show": lit_bool(False)}}],
    "background": [{"properties": {"show": lit_bool(False)}}],
    "border": [{"properties": {"show": lit_bool(False)}}],
    "padding": [{"properties": {"top": lit_num(0), "bottom": lit_num(0), "left": lit_num(0), "right": lit_num(0)}}],
    "visualHeader": [{"properties": {"show": lit_bool(False)}}],
    "visualTooltip": [{"properties": {"show": lit_bool(False)}}],
}


def run(text: str, size: float, color: str, bold: bool = False) -> dict:
    font = "Segoe UI Semibold" if bold else "Segoe UI"
    return {"value": text, "textStyle": {"fontFamily": font, "fontSize": f"{size:g}pt", "color": color}}


def para(*runs: dict, align: str = "left") -> dict:
    return {"textRuns": list(runs), "horizontalTextAlignment": align}


def make_value(page_id: str, key: str, measure: str, x: int, y: int, w: int, h: int, size: float, color: str, align: str = "left", bold: bool = True, z: int = 100) -> dict:
    """Một con số không có khung, đặt trên nền có sẵn."""
    zero = {f"{side}OuterMargin": lit_num(0, "L") for side in ("top", "bottom", "left", "right")}
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_val_{key}"),
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "cardVisual",
            "query": {"queryState": {"Data": {"projections": [meas_proj("_Measures", measure)]}}},
            "objects": {
                "outline": [{"properties": {"show": lit_bool(False)}}],
                "fillCustom": [{"properties": {"show": lit_bool(False)}}],
                "cardCalloutArea": [{"properties": {"show": lit_bool(False)}}, {"properties": {"paddingUniform": lit_num(0, "L")}, "selector": {"id": "default"}}],
                "accentBar": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
                "label": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
                "value": [{"properties": {
                    "fontFamily": lit_str("Segoe UI Semibold" if bold else "Segoe UI"),
                    "fontSize": lit_num(size), "bold": lit_bool(bold), "fontColor": solid_color(color),
                    "horizontalAlignment": lit_str(align), "labelDisplayUnits": lit_num(1),
                }, "selector": {"id": "default"}}],
                "layout": [{"properties": {**zero, "paddingUniform": lit_num(0, "L"), "backgroundShow": lit_bool(False)}, "selector": {"id": "default"}}],
                "padding": [{"properties": {f"{side}Margin": lit_num(0, "L") for side in ("top", "bottom", "left", "right")}, "selector": {"id": "default"}}],
            },
            "visualContainerObjects": NO_CHROME,
        },
    }


def make_bullet(page_id: str, key: str, measure: str, x: int, y: int, w: int, h: int, track_hex: str, z: int = 110) -> dict:
    """Thanh so với mục tiêu: phần kết quả và phần nền còn lại. Vạch mục tiêu đặt chồng lên bằng make_rect."""
    end = BULLETS[measure][0]
    color_expr = {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": f"{measure} Mau"}}}}}
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_bullet_{key}"),
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "barChart",
            "query": {"queryState": {"Y": {"projections": [meas_proj("_Measures", measure), meas_proj("_Measures", f"{measure} Nen")]}}},
            "objects": {
                "categoryAxis": [{"properties": {"show": lit_bool(False), "innerPadding": lit_num(35, "L")}}],
                "valueAxis": [{"properties": {"show": lit_bool(False), "start": lit_num(0), "end": lit_num(end), "gridlineShow": lit_bool(False)}}],
                "labels": [{"properties": {"show": lit_bool(False)}}],
                "legend": [{"properties": {"show": lit_bool(False)}}],
                "dataPoint": [
                    {"properties": {"fill": color_expr}, "selector": {"metadata": f"_Measures.{measure}"}},
                    {"properties": {"fill": solid_color(track_hex)}, "selector": {"metadata": f"_Measures.{measure} Nen"}},
                ],
            },
            "visualContainerObjects": NO_CHROME,
        },
    }


def goal_panel(pid: str, x: int, y: int, w: int, h: int) -> list[dict]:
    """Dải mục tiêu: câu mục tiêu bên trái, kết quả đo và vạch mục tiêu bên phải."""
    bx, bw = x + w - 440, 420
    mark = bx + round(bw * GOAL_CUT_MIN)
    return [
        make_rect(pid, "goal_bg", x, y, w, h, C_NAVY, z=90, radius=8),
        make_textbox(pid, "goal_txt", x + 20, y + 6, w - 480, h - 8, [
            para(run("Mục tiêu (Goal)", 11, "#FDBA5C", bold=True)),
            para(run(f"Giảm ít nhất {GOAL_CUT_MIN:.0%} điện, chi phí và CO₂", 16, "#FFFFFF", bold=True)),
            para(run("trên mỗi truy vấn của nhóm sinh nội dung", 16, "#FFFFFF", bold=True)),
        ], z=95),
        make_value(pid, "goal", "Goal Da giam", bx - 9, y + 3, 220, 42, 26, "#FFFFFF", z=96),
        make_textbox(pid, "goal_how", bx + 220, y + 19, bw - 220, 20, [para(run("khi tăng batch từ 1 lên 8", 9.5, "#CBD5E1"), align="right")], z=97),
        make_bullet(pid, "goal", "Goal Da giam", bx, y + 32, bw, 44, "#3A5680", z=98),
        make_rect(pid, "goal_line", mark - 1, y + 46, 3, 18, "#FFFFFF", z=99),
        make_textbox(pid, "goal_mark", mark - 80, y + 65, 160, 18, [para(run(f"Mục tiêu {GOAL_CUT_MIN:.0%}", 9.5, "#FFFFFF"), align="center")], z=100),
    ]


def kr_card(pid: str, key: str, measure: str, title: str, unit_text: str, target_text: str, value_w: int, x: int, y: int, w: int, h: int, z: int) -> list[dict]:
    """Một Key Result: việc cần làm, kết quả đo, thanh so với mục tiêu."""
    end, target, _, _ = BULLETS[measure]
    bx, bw = x + 14, w - 28
    mark = bx + round(bw * target / end)
    return [
        make_rect(pid, f"{key}_bg", x, y, w, h, C_CARD, z=z, radius=8, line_hex=C_BORDER),
        make_textbox(pid, f"{key}_title", bx, y + 8, bw, 20, [para(run(title, 10.5, C_NAVY_DARK, bold=True))], z=z + 1),
        make_value(pid, key, measure, bx - 9, y + 26, value_w, 34, 20, C_NAVY_DARK, z=z + 2),
        make_textbox(pid, f"{key}_unit", bx + value_w - 12, y + 37, bw - value_w + 12, 20, [para(run(unit_text, 9.5, C_MUTED))], z=z + 3),
        make_bullet(pid, key, measure, bx, y + 48, bw, 44, C_TRACK, z=z + 4),
        make_rect(pid, f"{key}_line", mark - 1, y + 62, 3, 18, C_NAVY_DARK, z=z + 5),
        make_textbox(pid, f"{key}_mark", mark - 100, y + 81, 200, 18, [para(run(target_text, 9.5, C_TEXT), align="center")], z=z + 6),
    ]


def metric_strip(pid: str, x: int, y: int, w: int, h: int, metrics: list[tuple[str, str, str]]) -> list[dict]:
    """Một dải nhiều chỉ số: nhãn bên trái, số bên phải, ngăn bằng vạch mảnh."""
    cell = (w + 12) // len(metrics)
    vis = [make_rect(pid, "metric_bg", x, y, w, h, C_CARD, z=124, radius=8, line_hex=C_BORDER)]
    for i, (key, measure, label) in enumerate(metrics):
        cx = x + i * cell
        if i:
            vis.append(make_rect(pid, f"metric_div_{i}", cx - 6, y + 10, 1, h - 20, C_BORDER, z=125))
        vis.append(make_textbox(pid, f"metric_{key}", cx + 14, y + 12, 176, 20, [para(run(label, 9.5, C_MUTED))], z=126 + i))
        vis.append(make_value(pid, key, measure, cx + 186, y + 3, cell - 12 - 200, h - 10, 14, C_NAVY_DARK, align="right", z=130 + i))
    return vis


SOURCE_NOTE = "Nguồn: Nhóm DS111 tự đo trên Google Colab GPU Tesla T4 (CodeCarbon + NVML) · Đối chiếu Luccioni et al. (2024) · Giá điện EVN 2.159,9 VND/kWh · Lưới VN 659,2 gCO₂/kWh"


def make_frame(active_page_id: str, page_title: str, slicers: list[dict] | None = None, source_note: bool = False) -> list[dict]:
    """Khung chung của 6 trang: cột trái (chuyển trang, bộ lọc) và tiêu đề trang."""
    pid0 = active_page_id
    vis: list[dict] = [
        make_rect(pid0, "rail_bg", 0, 0, 192, 720, C_RAIL, z=0),
        make_rect(pid0, "hdr_white", 192, 0, 1088, 52, "#FFFFFF", z=0),
        make_rect(pid0, "hdr_rule", 192, 52, 1088, 1, C_BORDER, z=5),
        make_textbox(pid0, "hdr_title", 208, 8, 900, 38, [para(run(page_title, 18, C_NAVY_DARK, bold=True))], z=20),
    ]
    for idx, (pid, _, btn_lbl) in enumerate(NAV_PAGES):
        by = 14 + idx * 38
        is_act = pid == pid0
        vis.append(make_action_button(pid0, f"nav_{idx}", btn_lbl, 10, by, 172, 34, action_type="PageNavigation", nav_target=pid, is_active=is_act, z=60 + idx))
        if is_act:
            vis.append(make_rect(pid0, f"nav_pill_{idx}", 10, by + 6, 4, 22, C_AMBER, z=80, radius=2))
    if slicers is None:
        vis += [
            make_rect(pid0, "rail_div", 14, 254, 164, 1, C_RAIL_DIV, z=15),
            make_slicer(pid0, "grp", "DimTask", "task_group", "Nhóm task", 10, 268, 172, 74, pad=5, sync_group="DS111_TaskGroup", z=400),
            make_slicer(pid0, "tsk", "DimTask", "task", "Loại task", 10, 350, 172, 74, pad=5, sync_group="DS111_Task", z=401),
            make_slicer(pid0, "bat", "DimBatch", "batch_size", "Batch size", 10, 432, 172, 74, pad=5, sync_group="DS111_Batch", z=402),
            make_slicer(pid0, "arc", "DimModel", "architecture", "Kiến trúc mô hình", 10, 514, 172, 74, pad=5, sync_group="DS111_Arch", z=403),
            make_action_button(
                pid0, "clear_slicers", "↺  Đặt lại bộ lọc", 10, 602, 172, 38, action_type="ClearAllSlicers",
                fill_default=C_RAIL_BTN, fill_hover=C_AMBER, text_color="#E2E8F0", h_align="center", outline_color="#3B5B84", z=410,
            ),
        ]
    else:
        vis += slicers
    if source_note:
        vis.append(make_textbox(pid0, "foot_attr", 208, 697, 1056, 18, [para(run(SOURCE_NOTE, 7.5, C_MUTED))], z=20))
    return vis


def make_kpi_card(
    page_id: str,
    key: str,
    measure_name: str,
    label_text: str,
    x: int,
    y: int,
    w: int,
    h: int = 76,
    font_size: float = 19,
    z: int = 100,
) -> dict:
    """Thẻ một con số: nhãn ở trên, giá trị ở dưới, nền trắng."""
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_kpi_{key}"),
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "cardVisual",
            "query": {"queryState": {"Data": {"projections": [meas_proj("_Measures", measure_name, display_name=label_text)]}}},
            "objects": {
                "outline": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
                "accentBar": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
                "value": [{
                    "properties": {
                        "fontFamily": lit_str("Segoe UI Semibold"),
                        "fontSize": lit_num(font_size),
                        "bold": lit_bool(True),
                        "fontColor": solid_color(C_NAVY_DARK),
                        "labelDisplayUnits": lit_num(1),
                    },
                    "selector": {"id": "default"},
                }],
                "label": [{
                    "properties": {
                        "show": lit_bool(True),
                        "text": lit_str(label_text),
                        "fontFamily": lit_str("Segoe UI"),
                        "fontSize": lit_num(10),
                        "fontColor": solid_color(C_MUTED),
                    },
                    "selector": {"id": "default"},
                }],
                "layout": [{
                    "properties": {
                        "topOuterMargin": lit_num(0, "L"), "bottomOuterMargin": lit_num(0, "L"),
                        "leftOuterMargin": lit_num(0, "L"), "rightOuterMargin": lit_num(0, "L"),
                        "paddingUniform": lit_num(0, "L"),
                    },
                    "selector": {"id": "default"},
                }],
                "padding": [{
                    "properties": {
                        "topMargin": lit_num(6, "L"), "bottomMargin": lit_num(6, "L"),
                        "leftMargin": lit_num(14, "L"), "rightMargin": lit_num(10, "L"),
                    },
                    "selector": {"id": "default"},
                }],
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": lit_bool(True), "color": solid_color(C_CARD), "transparency": lit_num(0)}}],
                "border": [{"properties": {"show": lit_bool(True), "color": solid_color(C_BORDER), "radius": lit_num(8)}}],
                "dropShadow": [{"properties": {"show": lit_bool(False)}}],
                "padding": [{"properties": {"top": lit_num(0), "bottom": lit_num(0), "left": lit_num(0), "right": lit_num(0)}}],
            },
        },
    }


def make_bar_chart(
    page_id: str,
    key: str,
    title: str,
    x: int,
    y: int,
    w: int,
    h: int,
    cat_entity: str,
    cat_col: str,
    y_projs: list[dict],
    visual_type: str = "clusteredBarChart",
    series_proj: dict | None = None,
    log_y: bool = False,
    val_start: float | None = None,
    cat_font_size: float = 8.5,
    cat_axis_type: str | None = None,
    inner_padding: int | None = None,
    max_margin_factor: int | None = None,
    sort_desc_proj: dict | None = None,
    single_color: str | None = None,
    series_colors: list[tuple[str, str]] | None = None,
    show_labels: bool = True,
    show_val_axis: bool = True,
    label_display_units: int | None = None,
    tab: int = 100,
) -> dict:
    qstate: dict = {
        "Category": {"projections": [col_proj(cat_entity, cat_col, active=True)]},
        "Y": {"projections": y_projs},
    }
    if series_proj:
        qstate["Series"] = {"projections": [series_proj]}
    query: dict = {"queryState": qstate}
    if sort_desc_proj:
        query["sortDefinition"] = {
            "sort": [{"field": sort_desc_proj["field"], "direction": "Descending"}],
            "isDefaultSort": True,
        }
    cat_props: dict = {"show": lit_bool(True), "fontSize": lit_num(cat_font_size), "labelColor": solid_color(C_TEXT)}
    if cat_axis_type:
        cat_props["axisType"] = lit_str(cat_axis_type)
    if inner_padding is not None:
        cat_props["innerPadding"] = lit_num(inner_padding, "L")
    if max_margin_factor is not None:
        cat_props["maxMarginFactor"] = lit_num(max_margin_factor, "L")
    val_props: dict = {
        "show": lit_bool(show_val_axis),
        "fontSize": lit_num(8.5),
        "labelColor": solid_color(C_MUTED),
        "gridlineStyle": lit_str("dotted"),
        "gridlineColor": solid_color("#E2E8F0"),
    }
    if log_y:
        val_props["logAxisScale"] = lit_bool(True)
    if val_start is not None:
        val_props["start"] = lit_num(val_start)
    lbl_props: dict = {"show": lit_bool(show_labels), "fontSize": lit_num(8.0), "color": solid_color(C_TEXT)}
    if label_display_units is not None:
        lbl_props["labelDisplayUnits"] = lit_num(label_display_units)

    objs: dict = {
        "categoryAxis": [{"properties": cat_props}],
        "valueAxis": [{"properties": val_props}],
        "labels": [{"properties": lbl_props}],
    }
    if len(y_projs) > 1 or series_proj is not None:
        objs["legend"] = [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.5), "showTitle": lit_bool(False)}}]
    if single_color and len(y_projs) == 1 and series_proj is None:
        # Official color-strategy.md rule: single-series charts use dataPoint.defaultColor!
        objs["dataPoint"] = [{"properties": {"defaultColor": solid_color(single_color)}}]
    elif series_colors:
        objs["dataPoint"] = [
            {"properties": {"fill": solid_color(hx)}, "selector": {"metadata": qref}}
            for qref, hx in series_colors
        ]
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_{key}"),
        "position": {"x": x, "y": y, "z": 200, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": visual_type,
            "query": query,
            "objects": objs,
            "visualContainerObjects": vco_card(title, pad=8),
            "drillFilterOtherVisuals": True,
        },
    }


def axis_end(measure: str) -> dict:
    return {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": measure}}}


def make_combo_chart(
    page_id: str,
    key: str,
    title: str,
    x: int,
    y: int,
    w: int,
    h: int,
    cat_entity: str,
    cat_col: str,
    col_proj_y: dict,
    line_proj_y2: dict,
    col_color: str = C_AMBER,
    line_color: str = C_NAVY,
    tab: int = 120,
) -> dict:
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_{key}"),
        "position": {"x": x, "y": y, "z": 200, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": "lineClusteredColumnComboChart",
            "query": {
                "queryState": {
                    "Category": {"projections": [col_proj(cat_entity, cat_col, active=True)]},
                    "Y": {"projections": [col_proj_y]},
                    "Y2": {"projections": [line_proj_y2]},
                },
                "sortDefinition": {
                    "sort": [{"field": col_proj_y["field"], "direction": "Descending"}],
                    "isDefaultSort": True,
                },
            },
            "objects": {
                "categoryAxis": [{"properties": {"show": lit_bool(True), "fontSize": lit_num(8), "maxMarginFactor": lit_num(45, "L"), "labelColor": solid_color(C_TEXT)}}],
                # Cột nằm nửa dưới, đường nằm nửa trên để nhãn không đè nhau; đọc bằng nhãn nên ẩn hai trục
                "valueAxis": [{"properties": {
                    "show": lit_bool(False), "gridlineShow": lit_bool(False), "start": lit_num(0), "end": axis_end("Truc VND"),
                    "secShow": lit_bool(False), "secStart": axis_end("Truc ms duoi"), "secEnd": axis_end("Truc ms tren"),
                }}],
                "dataPoint": [
                    {"properties": {"defaultColor": solid_color(col_color)}},
                    {"properties": {"fill": solid_color(col_color)}, "selector": {"metadata": col_proj_y["queryRef"]}},
                    {"properties": {"fill": solid_color(line_color)}, "selector": {"metadata": line_proj_y2["queryRef"]}},
                ],
                "lineStyles": [
                    {"properties": {"strokeWidth": lit_num(2.5), "showMarker": lit_bool(True), "markerSize": lit_num(5)}},
                    {"properties": {"strokeColor": solid_color(line_color), "markerColor": solid_color(line_color)}, "selector": {"metadata": line_proj_y2["queryRef"]}},
                ],
                "labels": [
                    {"properties": {"show": lit_bool(True), "fontSize": lit_num(8.0), "labelDisplayUnits": lit_num(1)}},
                    {"properties": {"labelPosition": lit_str("Above")}, "selector": {"metadata": line_proj_y2["queryRef"]}},
                ],
                "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.5), "showTitle": lit_bool(False)}}],
            },
            "visualContainerObjects": vco_card(title, pad=8),
            "drillFilterOtherVisuals": True,
        },
    }


def make_line_chart(
    page_id: str,
    key: str,
    title: str,
    x: int,
    y: int,
    w: int,
    h: int,
    cat_entity: str,
    cat_col: str,
    series_entity: str,
    series_col: str,
    y_proj: dict,
    log_y: bool = True,
    filter_config: dict | None = None,
    tab: int = 100,
) -> dict:
    v: dict = {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_{key}"),
        "position": {"x": x, "y": y, "z": 200, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": "lineChart",
            "query": {
                "queryState": {
                    "Category": {"projections": [col_proj(cat_entity, cat_col, active=True)]},
                    "Series": {"projections": [col_proj(series_entity, series_col)]},
                    "Y": {"projections": [y_proj]},
                }
            },
            "objects": {
                "categoryAxis": [{"properties": {"show": lit_bool(True), "axisType": lit_str("Categorical"), "fontSize": lit_num(8.5)}}],
                "valueAxis": [{"properties": {
                    "show": lit_bool(True),
                    "fontSize": lit_num(8.5),
                    "gridlineStyle": lit_str("dotted"),
                    "gridlineColor": solid_color("#E2E8F0"),
                    **({"logAxisScale": lit_bool(True)} if log_y else {}),
                }}],
                "lineStyles": [{"properties": {"strokeWidth": lit_num(2.5), "showMarker": lit_bool(True), "markerSize": lit_num(5)}}],
                "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.0), "showTitle": lit_bool(False)}}],
            },
            "visualContainerObjects": vco_card(title, pad=8),
            "drillFilterOtherVisuals": True,
        },
    }
    if filter_config:
        v["filterConfig"] = filter_config
    return v


def make_scatter_chart(
    page_id: str,
    key: str,
    title: str,
    x: int,
    y: int,
    w: int,
    h: int,
    detail_entity: str,
    detail_col: str,
    series_entity: str,
    series_col: str,
    x_proj: dict,
    y_proj: dict,
    log_x: bool = False,
    log_y: bool = False,
    x_title: str | None = None,
    y_title: str | None = None,
    tab: int = 100,
) -> dict:
    cat_props: dict = {"show": lit_bool(True), "fontSize": lit_num(8.5)}
    if log_x:
        cat_props["logAxisScale"] = lit_bool(True)
    if x_title:
        cat_props["titleText"] = lit_str(x_title)
        cat_props["titleFontSize"] = lit_num(8.5)
    val_props: dict = {"show": lit_bool(True), "fontSize": lit_num(8.5)}
    if log_y:
        val_props["logAxisScale"] = lit_bool(True)
    if y_title:
        val_props["titleText"] = lit_str(y_title)
        val_props["titleFontSize"] = lit_num(8.5)
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_{key}"),
        "position": {"x": x, "y": y, "z": 200, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": "scatterChart",
            "query": {
                "queryState": {
                    "Category": {"projections": [col_proj(detail_entity, detail_col)]},
                    "Series": {"projections": [col_proj(series_entity, series_col)]},
                    "X": {"projections": [x_proj]},
                    "Y": {"projections": [y_proj]},
                }
            },
            "objects": {
                "categoryAxis": [{"properties": cat_props}],
                "valueAxis": [{"properties": val_props}],
                "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.0), "showTitle": lit_bool(False)}}],
            },
            "visualContainerObjects": vco_card(title, pad=8),
            "drillFilterOtherVisuals": True,
        },
    }


def make_table(
    page_id: str,
    key: str,
    title: str,
    x: int,
    y: int,
    w: int,
    h: int,
    projections: list[dict],
    sort_desc_proj: dict | None = None,
    show_totals: bool = True,
    data_bars: list[tuple[str, str]] | None = None,
    gradients: list[tuple[str, str, str]] | None = None,
    cv_icon_qref: str | None = None,
    tab: int = 100,
) -> dict:
    """Enterprise tableEx with stylePreset='None', optional Data Bars, FillRule gradients, and Traffic-Light CV icons."""
    query: dict = {"queryState": {"Values": {"projections": projections}}}
    if sort_desc_proj:
        query["sortDefinition"] = {
            "sort": [{"field": sort_desc_proj["field"], "direction": "Descending"}],
            "isDefaultSort": True,
        }
    values_entries: list[dict] = [{
        "properties": {
            "backColorPrimary": solid_color("#FFFFFF"),
            "backColorSecondary": solid_color("#F8FAFC"),
            "fontColorPrimary": solid_color(C_TEXT),
            "fontColorSecondary": solid_color(C_TEXT),
            "fontSize": lit_num(9),
        }
    }]
    if gradients:
        for qref, min_hex, max_hex in gradients:
            # Official conditional-formatting-part-04.md: stop colors use Literal directly (no extra expr wrapper!)
            values_entries.append({
                "properties": {
                    "backColor": {
                        "solid": {
                            "color": {
                                "expr": {
                                    "FillRule": {
                                        "Input": {"SelectRef": {"ExpressionName": qref}},
                                        "FillRule": {
                                            "linearGradient2": {
                                                "min": {"color": {"Literal": {"Value": f"'{min_hex}'"}}},
                                                "max": {"color": {"Literal": {"Value": f"'{max_hex}'"}}},
                                                "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'noColor'"}}},
                                            }
                                        },
                                    }
                                }
                            }
                        }
                    }
                },
                "selector": {
                    "data": [{"dataViewWildcard": {"matchingOption": 1}}],
                    "metadata": qref,
                },
            })
    if cv_icon_qref:
        # Official conditional-formatting-part-06.md: CircleHigh (< 2%), CircleMedium (2-5%), CircleLow (>= 5%)
        values_entries.append({
            "properties": {
                "icon": {
                    "kind": "Icon",
                    "layout": lit_str("Before"),
                    "verticalAlignment": lit_str("Middle"),
                    "value": {
                        "expr": {
                            "Conditional": {
                                "Cases": [
                                    {
                                        "Condition": {
                                            "Comparison": {
                                                "ComparisonKind": 3,
                                                "Left": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": "CV Trung vi"}},
                                                "Right": {"Literal": {"Value": "2D"}},
                                            }
                                        },
                                        "Value": {"Literal": {"Value": "'CircleHigh'"}},
                                    },
                                    {
                                        "Condition": {
                                            "Comparison": {
                                                "ComparisonKind": 3,
                                                "Left": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": "CV Trung vi"}},
                                                "Right": {"Literal": {"Value": "5D"}},
                                            }
                                        },
                                        "Value": {"Literal": {"Value": "'CircleMedium'"}},
                                    },
                                    {
                                        "Condition": {
                                            "Comparison": {
                                                "ComparisonKind": 2,
                                                "Left": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": "CV Trung vi"}},
                                                "Right": {"Literal": {"Value": "5D"}},
                                            }
                                        },
                                        "Value": {"Literal": {"Value": "'CircleLow'"}},
                                    },
                                ]
                            }
                        }
                    },
                }
            },
            "selector": {
                "data": [{"dataViewWildcard": {"matchingOption": 1}}],
                "metadata": cv_icon_qref,
            },
        })

    objs: dict = {
        "columnHeaders": [{"properties": {
            "columnAdjustment": lit_str("growToFit"),
            "autoSizeColumnWidth": lit_bool(True),
            "fontColor": solid_color(C_NAVY_DARK),
            "backColor": solid_color("#EBF1F8"),
            "bold": lit_bool(True),
            "fontSize": lit_num(9),
        }}],
        "values": values_entries,
        "total": [{"properties": {
            "totals": lit_bool(show_totals),
            "fontColor": solid_color(C_NAVY_DARK),
            "backColor": solid_color("#EEF2F7"),
            "bold": lit_bool(True),
        }}],
    }
    if data_bars:
        # Official conditional-formatting-part-06.md: dataBars in columnFormatting with metadata-only selector!
        objs["columnFormatting"] = [
            {
                "properties": {
                    "dataBars": {
                        "positiveColor": solid_color(bar_hex),
                        "negativeColor": solid_color(C_RED),
                        "axisColor": solid_color("#CBD5E1"),
                        "reverseDirection": lit_bool(False),
                        "hideText": lit_bool(False),
                    }
                },
                "selector": {"metadata": qref},
            }
            for qref, bar_hex in data_bars
        ]

    vco = vco_card(title, pad=8)
    vco["stylePreset"] = [{"properties": {"name": lit_str("None")}}]
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_{key}"),
        "position": {"x": x, "y": y, "z": 200, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": "tableEx",
            "query": query,
            "objects": objs,
            "visualContainerObjects": vco,
        },
    }


def make_python_visual(page_id: str, key: str, title: str, x: int, y: int, w: int, h: int, cols: list[tuple[str, str]], script: str, tab: int = 200) -> dict:
    """Python Visual: Power BI truyền các cột vào DataFrame `dataset`, script vẽ bằng matplotlib/seaborn."""
    return {
        "$schema": VISUAL_SCHEMA,
        "name": vid(f"{page_id}_{key}"),
        "position": {"x": x, "y": y, "z": 200, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": "pythonVisual",
            "query": {"queryState": {"Values": {"projections": [col_proj(e, c) for e, c in cols]}}},
            "objects": {"script": [{"properties": {"source": lit_str(script), "provider": lit_str("Python")}}]},
            "visualContainerObjects": vco_card(title, pad=8),
            "drillFilterOtherVisuals": True,
        },
    }


def write_page(pages_dir: Path, page_id: str, display_name: str, visuals: list[dict]) -> None:
    pdir = pages_dir / page_id
    write_json(pdir / "page.json", {
        "$schema": PAGE_SCHEMA,
        "name": page_id,
        "displayName": display_name,
        "displayOption": "FitToPage",
        "height": 720,
        "width": 1280,
        "objects": {
            "background": [{"properties": {"color": solid_color(C_CANVAS), "transparency": lit_num(0)}}],
        },
    })
    for v in visuals:
        write_json(pdir / "visuals" / v["name"] / "visual.json", v)


# =============================================================================
# 5. BUILD COMPLETE 6-PAGE EXECUTIVE REPORT (PBIR v4.0)
# =============================================================================

def build_report() -> None:
    write_json(REPORT_DIR / "definition.pbir", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": f"../{PROJ_NAME}.SemanticModel"}},
    })

    theme_obj = {
        "name": THEME_FILENAME,
        "dataColors": [
            "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac",
            "#1F3A5F", "#0D9488", "#64748B",
        ],
        "background": "#FFFFFF",
        "foreground": C_TEXT,
        "tableAccent": C_NAVY,
        "good": C_GREEN,
        "neutral": "#F9A825",
        "bad": C_RED,
        "maximum": "#08519C",
        "center": "#9ECAE1",
        "minimum": "#DEEBF7",
        "null": "#CBD5E1",
        "textClasses": {
            "callout": {"fontSize": 20, "fontFace": "Segoe UI Semibold", "color": C_NAVY_DARK},
            "title":   {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": C_NAVY_DARK},
            "header":  {"fontSize": 9.5, "fontFace": "Segoe UI Semibold", "color": C_NAVY_DARK},
            "label":   {"fontSize": 9,   "fontFace": "Segoe UI",          "color": C_MUTED},
        },
        "visualStyles": {
            "cardVisual": {
                "*": {"value": [{"$id": "default", "labelDisplayUnits": 1}]}
            },
            "tableEx": {
                "*": {"columnHeaders": [{"autoSizeColumnWidth": True, "columnAdjustment": "growToFit"}]}
            },
            "page": {
                "*": {"background": [{"color": {"solid": {"color": C_CANVAS}}, "transparency": 0}]}
            },
        },
    }
    write_json(REPORT_DIR / "StaticResources" / "RegisteredResources" / THEME_FILENAME, theme_obj)
    write_json(PBI_ROOT / "ds111_theme.json", theme_obj)

    def_dir = REPORT_DIR / "definition"
    write_json(def_dir / "version.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0",
    })
    write_json(def_dir / "report.json", {
        "$schema": REPORT_SCHEMA,
        "themeCollection": {
            "customTheme": {
                "name": THEME_FILENAME,
                "reportVersionAtImport": {"visual": "2.9.0", "report": "3.0.0", "page": "2.0.0"},
                "type": "RegisteredResources",
            }
        },
        "resourcePackages": [{
            "name": "RegisteredResources",
            "type": "RegisteredResources",
            "items": [{"name": THEME_FILENAME, "path": THEME_FILENAME, "type": "CustomTheme"}],
        }],
        "settings": {
            "useStylableVisualContainerHeader": True,
            "defaultDrillFilterOtherVisuals": True,
        },
    })

    pages_dir = def_dir / "pages"
    page_ids = [p[0] for p in NAV_PAGES]
    write_json(pages_dir / "pages.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": page_ids,
        "activePageName": page_ids[0],
    })

    wh_med = meas_proj("_Measures", "Wh Trung vi", "Wh/truy vấn")
    vnd_med = meas_proj("_Measures", "VND 1M Trung vi", "VND / 1M")
    ms_med = meas_proj("_Measures", "ms per Query", "GPU ms / truy vấn")

    # -------------------------------------------------------------------------
    # PAGE 1: Mục tiêu -> 3 Key Result -> chỉ số -> biểu đồ
    # -------------------------------------------------------------------------
    pid = "page1_tong_quan"
    p1 = [
        *make_frame(pid, "Tổng quan Điện năng & Chi phí Suy luận Mô hình AI"),
        # Goal và Key Result không đổi theo bộ lọc; mức mục tiêu nằm ở GOAL_/KR_ đầu file
        *goal_panel(pid, 208, 64, 1056, 88),
        *kr_card(pid, "kr1", "KR1 Batch", "KR1 · Tăng batch từ 1 lên 8", "điện mỗi truy vấn", f"Mục tiêu: ít nhất {KR_BATCH_MIN:g} lần", 200, 208, 160, 344, 104, 102),
        *kr_card(pid, "kr2", "KR2 Output", "KR2 · Rút output từ 100 xuống 20 token", "điện mỗi truy vấn", f"Mục tiêu: ít nhất {KR_OUTPUT_MIN:g} lần", 200, 564, 160, 344, 104, 109),
        *kr_card(pid, "kr3", "KR3 Sai so", "KR3 · Dự đoán điện bằng hồi quy đa thức", "so với số đo (trung vị)", f"Mục tiêu: không quá {KR_PRED_ERR_MAX:g}%", 140, 920, 160, 344, 104, 116),
        *metric_strip(pid, 208, 272, 1056, 44, [
            ("wh", "Wh Trung vi", "Trung vị Wh / truy vấn"),
            ("vnd", "VND 1M Trung vi", "Chi phí / 1 triệu truy vấn"),
            ("co2", "kgCO2 1M Trung vi", "Phát thải / 1 triệu truy vấn"),
        ]),
        make_bar_chart(
            pid, "wh_task", "Điện năng tiêu thụ theo từng tác vụ",
            208, 324, 522, 200,
            "DimTask", "task", [wh_med],
            visual_type="clusteredBarChart",
            log_y=True, val_start=0.00001,
            cat_font_size=8.5, max_margin_factor=32,
            sort_desc_proj=wh_med, single_color=C_NAVY, tab=200,
        ),
        make_bar_chart(
            pid, "power_share", "Cơ cấu điện CodeCarbon theo task",
            742, 324, 522, 200,
            "DimTask", "task",
            [
                meas_proj("_Measures", "GPU Share", "GPU %"),
                meas_proj("_Measures", "RAM Share", "RAM %"),
                meas_proj("_Measures", "CPU Share", "CPU %"),
            ],
            visual_type="hundredPercentStackedBarChart", show_val_axis=False,
            cat_font_size=8.5, max_margin_factor=32,
            series_colors=[
                ("_Measures.GPU Share", C_NAVY),
                ("_Measures.RAM Share", "#2E86AB"),
                ("_Measures.CPU Share", "#94A3B8"),
            ],
            tab=201,
        ),
        make_combo_chart(
            pid, "vnd_latency_combo", "Chi phí / 1M truy vấn (cột, VND) & thời gian GPU / truy vấn (đường)",
            208, 532, 522, 180,
            "DimTask", "task",
            vnd_med, ms_med,
            col_color=C_AMBER, line_color=C_NAVY, tab=202,
        ),
        make_table(
            pid, "task_summary_tbl", "Bảng tổng hợp 5 Task: Điện năng, Chi phí 1M & Hiệu quả tăng batch",
            742, 532, 522, 180,
            [
                col_proj("DimTask", "task", display_name="Task"),
                col_proj("DimTask", "task_group", display_name="Nhóm"),
                meas_proj("_Measures", "Wh Trung vi", "Wh/Q"),
                meas_proj("_Measures", "VND 1M Trung vi", "VND / 1M"),
                meas_proj("_Measures", "He so giam Batch 1-8", "Batch 1→8"),
            ],
            sort_desc_proj=meas_proj("_Measures", "He so giam Batch 1-8", "Batch 1→8"),
            show_totals=True,
            data_bars=[("_Measures.Wh Trung vi", "#93C5FD")],
            gradients=[("_Measures.VND 1M Trung vi", "#FFF7ED", "#FDBA74")],
            tab=203,
        ),
    ]
    write_page(pages_dir, pid, "1. Tổng quan", p1)

    # -------------------------------------------------------------------------
    # PAGE 2: 2. Batch & Độ dài (Configuration Drivers + Visual-Filtered Output Scaling!)
    # -------------------------------------------------------------------------
    output_gt_zero_filter = {
        "filters": [{
            "name": "FilterOutputGt0",
            "field": {"Column": {"Expression": {"SourceRef": {"Entity": "FactByConfig"}}, "Property": "output_len"}},
            "type": "Advanced",
            "filter": {
                "Version": 2,
                "From": [{"Name": "f", "Entity": "FactByConfig", "Type": 0}],
                "Where": [{
                    "Condition": {
                        "Comparison": {
                            "ComparisonKind": 1,
                            "Left": {"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": "output_len"}},
                            "Right": {"Literal": {"Value": "0L"}},
                        }
                    }
                }],
            },
            "howCreated": "User",
        }]
    }

    p2 = [
        *make_frame("page2_cau_hinh", "Tác động của Batch size, Độ dài Input/Output & Kích thước Mô hình"),
        make_kpi_card("page2_cau_hinh", "b_gen", "Giam Batch 1-8 Sinh", "Giảm Batch 1 → 8 (Task sinh)", 208, 64, 255, 76, 18, 100),
        make_kpi_card("page2_cau_hinh", "b_non", "Giam Batch 1-8 Khong sinh", "Giảm Batch 1 → 8 (Không sinh)", 475, 64, 255, 76, 18, 101),
        make_kpi_card("page2_cau_hinh", "out", "Tang Output 20-100", "Tăng điện khi Output 20 → 100", 742, 64, 255, 76, 18, 102),
        make_kpi_card("page2_cau_hinh", "ratio", "Bien do Dat Re", "Biên độ Đắt nhất / Rẻ nhất", 1009, 64, 255, 76, 18, 103),

        make_line_chart(
            "page2_cau_hinh", "batch_line",
            "Tác động của giảm batch lên điện năng tiêu thụ",
            208, 150, 522, 274,
            "DimBatch", "batch_size", "DimTask", "task",
            wh_med, log_y=True, tab=200,
        ),
        # Visual-filtered to output_len > 0 AND broken down by 5 generative models so every slope is crystal clear!
        make_line_chart(
            "page2_cau_hinh", "output_model_line",
            "Tác động của tăng token output lên điện năng tiêu thụ",
            742, 150, 522, 274,
            "FactByConfig", "output_len", "DimModel", "model_short",
            wh_med, log_y=True, filter_config=output_gt_zero_filter, tab=201,
        ),
        make_bar_chart(
            "page2_cau_hinh", "input_bar",
            "Tác động của độ dài input lên điện năng tiêu thụ",
            208, 434, 522, 274,
            "FactByConfig", "input_len", [wh_med],
            visual_type="clusteredColumnChart",
            series_proj=col_proj("DimTask", "task"),
            log_y=True, val_start=0.00001, cat_axis_type="Categorical", show_labels=False, tab=202,
        ),
        make_scatter_chart(
            "page2_cau_hinh", "params_scatter",
            "Tác động của số lượng tham số mô hình lên điện năng tiêu thụ",
            742, 434, 522, 274,
            "DimModel", "model_short", "DimTask", "task",
            meas_proj("_Measures", "Params M", "Tham số (M)"),
            wh_med, log_x=True, log_y=True,
            x_title="Tham số (M)", y_title="Wh / truy vấn", tab=203,
        ),
    ]
    write_page(pages_dir, "page2_cau_hinh", "2. Batch & Độ dài", p2)

    # -------------------------------------------------------------------------
    # PAGE 3: 3. Đo lường & Bài 5 (Luccioni, Telemetry Quality & ML Benchmark Gradients)
    # -------------------------------------------------------------------------
    p3 = [
        *make_frame("page3_do_luong", "Đối chiếu Luccioni (2024), Chất lượng Phép đo & Kết quả Bài 5", source_note=True),
        make_kpi_card("page3_do_luong", "cv", "CV Trung vi", "CV % lặp lại (Trung vị)", 208, 64, 255, 76, 18, 100),
        make_kpi_card("page3_do_luong", "cc", "Ti so CC NVML", "Tỉ số CodeCarbon / NVML", 475, 64, 255, 76, 18, 101),
        make_kpi_card("page3_do_luong", "watt", "GPU NVML W", "Công suất GPU NVML", 742, 64, 255, 76, 18, 102),
        make_kpi_card("page3_do_luong", "poly", "Poly2 B Sai TV", "Poly2 Cách B (Sai TV cân bằng)", 1009, 64, 255, 76, 18, 103),

        make_bar_chart(
            "page3_do_luong", "luccioni_cmp",
            "Nhóm đo T4 (xanh) thấp hơn Luccioni A100 (cam) 6–36× (kWh/1.000q, log)",
            208, 150, 522, 362,
            "DimTask", "task",
            [
                meas_proj("_Measures", "T4 kWh 1000q", "Nhóm đo T4"),
                meas_proj("_Measures", "Luccioni kWh 1000q", "Luccioni 2024 A100"),
            ],
            visual_type="clusteredBarChart",
            log_y=True, val_start=0.00005,
            cat_font_size=8.5, max_margin_factor=32,
            series_colors=[
                ("_Measures.T4 kWh 1000q", C_NAVY),
                ("_Measures.Luccioni kWh 1000q", C_AMBER),
            ],
            tab=200,
        ),
        make_scatter_chart(
            "page3_do_luong", "cc_nvml_scatter",
            "Lệch cộng CodeCarbon (+10,1 W) giảm dần khi GPU NVML tăng tải (93 cấu hình)",
            742, 150, 522, 362,
            "FactByConfig", "config_key", "DimTask", "task",
            meas_proj("_Measures", "GPU NVML W", "GPU NVML (W)"),
            meas_proj("_Measures", "Ti so CC NVML", "CC / NVML"),
            log_x=False, log_y=False,
            x_title="GPU NVML (W)", y_title="CC / NVML", tab=201,
        ),
        make_table(
            "page3_do_luong", "model_bench_tbl",
            "Bảng so sánh 5 mô hình dự đoán",
            208, 522, 1056, 168,
            [
                col_proj("ModelBenchmark", "model_name", display_name="Mô hình"),
                agg_proj("ModelBenchmark", "A_R2", 1, "Average of", "A R²"),
                agg_proj("ModelBenchmark", "A_med_pct", 1, "Average of", "A Sai TV (%)"),
                agg_proj("ModelBenchmark", "B_R2", 1, "Average of", "B R² (CB 12MH)"),
                agg_proj("ModelBenchmark", "B_med_pct", 1, "Average of", "B Sai TV (%)"),
                agg_proj("ModelBenchmark", "B_p90_pct", 1, "Average of", "B p90 (%)"),
                agg_proj("ModelBenchmark", "B_macro_model_pct", 1, "Average of", "B Macro 12MH (%)"),
                agg_proj("ModelBenchmark", "B_macro_task_pct", 1, "Average of", "B Macro 5T (%)"),
                agg_proj("ModelBenchmark", "C_R2", 1, "Average of", "C R²"),
                agg_proj("ModelBenchmark", "C_med_pct", 1, "Average of", "C Sai TV (%)"),
            ],
            sort_desc_proj=agg_proj("ModelBenchmark", "B_med_pct", 1, "Average of", "B Sai TV (%)"),
            show_totals=False,
            gradients=[
                ("Avg(ModelBenchmark.B_R2)", "#FEE2E2", "#BBF7D0"),
                ("Avg(ModelBenchmark.B_med_pct)", "#DCFCE7", "#FECACA"),
            ],
            tab=202,
        ),
    ]
    write_page(pages_dir, "page3_do_luong", "3. Đo lường & Kiểm chứng", p3)

    # -------------------------------------------------------------------------
    # PAGE 4: 4. Chi tiết mô hình (Full 12-Model Bar + 93-Config Audit Table with Data Bars & Traffic Lights!)
    # -------------------------------------------------------------------------
    p4 = [
        *make_frame("page4_chi_tiet", "Xếp hạng 12 Mô hình AI & Bảng tra cứu 93 Cấu hình đo", source_note=True),
        make_bar_chart(
            "page4_chi_tiet", "rank_models",
            "Xếp hạng đầy đủ 12 mô hình AI theo trung vị Wh / truy vấn (thang log)",
            208, 64, 1056, 340,
            "DimModel", "model_short", [wh_med],
            visual_type="clusteredBarChart",
            log_y=True, val_start=0.00001,
            cat_font_size=8.0, inner_padding=2, max_margin_factor=20,
            sort_desc_proj=wh_med, single_color=C_NAVY, tab=200,
        ),
        make_table(
            "page4_chi_tiet", "cfg_detail_tbl",
            "Bảng tra cứu chi tiết 93 cấu hình đo",
            208, 414, 1056, 276,
            [
                col_proj("FactByConfig", "model_short", display_name="Mô hình"),
                col_proj("FactByConfig", "task", display_name="Task"),
                col_proj("FactByConfig", "architecture", display_name="Kiến trúc"),
                col_proj("FactByConfig", "params_million", display_name="Params (M)"),
                col_proj("FactByConfig", "batch_size", display_name="Batch"),
                col_proj("FactByConfig", "input_len", display_name="Input"),
                col_proj("FactByConfig", "output_len", display_name="Output"),
                meas_proj("_Measures", "Wh Trung vi", "Wh / Q"),
                meas_proj("_Measures", "VND 1M Trung vi", "VND / 1M"),
                meas_proj("_Measures", "kgCO2 1M Trung vi", "kgCO₂ / 1M"),
                meas_proj("_Measures", "GPU NVML W", "NVML (W)"),
                meas_proj("_Measures", "CV Trung vi", "CV %"),
            ],
            sort_desc_proj=wh_med,
            show_totals=True,
            data_bars=[
                ("_Measures.Wh Trung vi", "#93C5FD"),
                ("_Measures.VND 1M Trung vi", "#FDBA74"),
            ],
            cv_icon_qref="_Measures.CV Trung vi",
            tab=201,
        ),
    ]
    write_page(pages_dir, "page4_chi_tiet", "4. Chi tiết mô hình", p4)

    # -------------------------------------------------------------------------
    # PAGE 5: 5. Mô phỏng Poly2 (100% NATIVE POWER BI WHAT-IF ML PREDICTOR!)
    # -------------------------------------------------------------------------
    # 7 ô chọn, mở sẵn đúng giá trị mặc định trong các measure Sim_*
    p5_slicers = [
        ("sim_task", "Sim_Task", "task", "1. Loại task", "'text generation'"),
        ("sim_params", "Sim_Params", "params_m", "2. Tham số (M)", f"{sim_default_params()}D"),
        ("sim_batch", "Sim_Batch", "batch_size", "3. Batch size", "1L"),
        ("sim_in", "Sim_InputLen", "input_len", "4. Input token", "128L"),
        ("sim_out", "Sim_OutputLen", "output_len", "5. Output token", "100L"),
        ("sim_vol", "Sim_VolumeM", "queries_m", "6. Triệu Q/tháng", "10L"),
        ("sim_pue", "Sim_PUE", "pue_label", "7. Hệ số PUE", "'1.20 (Cloud tối ưu)'"),
    ]
    p5 = [
        *make_frame(
            "page5_mo_phong", "Mô phỏng Dự đoán Điện năng & Chi phí",
            slicers=[
                make_slicer("page5_mo_phong", k, ent, col, lbl, 208 + i * 152, 64, 144, 78, pad=6, z=400 + i, default=dflt)
                for i, (k, ent, col, lbl, dflt) in enumerate(p5_slicers)
            ],
            source_note=True,
        ),
        # Chỉ hiện chữ khi tham số đang chọn nằm ngoài vùng đã đo
        make_value("page5_mo_phong", "sim_dom", "Sim Canh bao mien", 844, 14, 420, 26, 10.5, C_MISS, align="right", z=30),
        make_kpi_card("page5_mo_phong", "sim_wh", "Sim Wh Du doan", "Dự đoán Wh / truy vấn (Poly2)", 208, 152, 255, 76, 17, 100),
        make_kpi_card("page5_mo_phong", "sim_vnd", "Sim Chi phi Thang VND", "Chi phí điện / tháng (có PUE)", 475, 152, 255, 76, 17, 101),
        make_kpi_card("page5_mo_phong", "sim_co2", "Sim CO2 Thang kg", "Phát thải CO₂ / tháng", 742, 152, 255, 76, 17, 102),
        make_kpi_card("page5_mo_phong", "sim_sav", "Sim Tiet kiem Batch 8 VND", "Tiết kiệm / tháng nếu Batch = 8", 1009, 152, 255, 76, 17, 103),

        make_bar_chart(
            "page5_mo_phong", "sim_batch_chart",
            "Chi phí điện / tháng theo Batch (VND)",
            208, 238, 522, 452,
            "Sim_BatchAxis", "batch_label",
            [meas_proj("_Measures", "Sim Chi phi theo Batch", "Chi phí / tháng (VND)")],
            visual_type="clusteredColumnChart",
            cat_font_size=9.5, single_color=C_NAVY, show_val_axis=False, label_display_units=1, tab=200,
        ),
        make_bar_chart(
            "page5_mo_phong", "sim_pue_chart",
            "Tác động hạ tầng triển khai (PUE): Chi phí điện 1 năm (VND, Poly2 DAX)",
            742, 238, 522, 452,
            "Sim_PUEAxis", "pue_label",
            [meas_proj("_Measures", "Sim Chi phi Nam theo PUE", "Chi phí / năm (VND)")],
            visual_type="clusteredColumnChart",
            cat_font_size=9.0, single_color=C_AMBER, show_val_axis=False, label_display_units=1, tab=201,
        ),
    ]
    write_page(pages_dir, "page5_mo_phong", "5. Mô phỏng Poly2", p5)

    # -------------------------------------------------------------------------
    # PAGE 6: 6. Phân bố (Python Visual: histogram + KDE, violin + box)
    # -------------------------------------------------------------------------
    py_cols = [("FactByConfig", c) for c in ("config_key", "task", "task_group", "wh_per_query_mean")]
    read = lambda name: (Path(__file__).resolve().parent / "python_visuals" / name).read_text(encoding="utf-8")
    # Hai hình xếp dọc, dùng chung thang ngang nên so được theo cột
    p6 = [
        *make_frame("page6_phan_bo", "Phân bố Điện năng của 93 Cấu hình"),
        make_python_visual(
            "page6_phan_bo", "hist_kde",
            "Histogram + KDE: hai nhóm task tách thành hai cụm (trục log)",
            208, 64, 1056, 306, py_cols, read("histogram_kde.py"), tab=200,
        ),
        make_python_visual(
            "page6_phan_bo", "violin_box",
            "Violin + Box plot theo task: task sinh cao hơn và trải rộng hơn (trục log)",
            208, 380, 1056, 328, py_cols, read("violin_box.py"), tab=201,
        ),
    ]
    write_page(pages_dir, "page6_phan_bo", "6. Phân bố Điện năng", p6)


def main() -> None:
    evn_price, grid_co2 = export_star_schema_csvs()

    if PROJ_DIR.exists():
        shutil.rmtree(PROJ_DIR)
    PROJ_DIR.mkdir(parents=True, exist_ok=True)

    write_json(PROJ_DIR / f"{PROJ_NAME}.pbip", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{PROJ_NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True},
    })

    build_semantic_model(evn_price, grid_co2)
    build_report()

    all_files = sorted(p for p in PROJ_DIR.rglob("*") if p.is_file())
    print(f"Generated Standalone Executive Power BI Project: {PROJ_DIR / (PROJ_NAME + '.pbip')}")
    print(f"EVN={evn_price} VND/kWh | Grid={grid_co2} gCO2/kWh | Total project files: {len(all_files)}")


if __name__ == "__main__":
    main()
