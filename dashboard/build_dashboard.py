"""Build script for DS111 Dashboard (Bài 3).

Reads processed data and the trained Poly2 model to generate:
1. dashboard/powerbi/: Star Schema CSVs, Corporate Navy Theme JSON, and DAX measures for Power BI Desktop.
2. dashboard/index.html: Self-contained, offline-capable interactive 5-page executive dashboard
   with synced slicers, cross-filtering, native SVG charts, and live Poly2 prediction simulator.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
REF = ROOT / "data" / "reference"
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"
DASH_DIR = ROOT / "dashboard"
PBI_DIR = DASH_DIR / "powerbi"

TASKS = [
    "text classification",
    "question answering",
    "image classification",
    "text generation",
    "summarization",
]
GEN_TASKS = {"text generation", "summarization"}
TASK_META = {
    "text classification":  {"vi": "Phân loại văn bản", "group": "Không sinh",    "color": "#257de0", "order": 1},
    "question answering":   {"vi": "Hỏi đáp trích xuất", "group": "Không sinh",    "color": "#f47230", "order": 2},
    "image classification": {"vi": "Phân loại ảnh",      "group": "Không sinh",    "color": "#00b894", "order": 3},
    "text generation":      {"vi": "Sinh văn bản",       "group": "Sinh nội dung", "color": "#f2a600", "order": 4},
    "summarization":        {"vi": "Tóm tắt văn bản",    "group": "Sinh nội dung", "color": "#ee7fac", "order": 5},
}
MODEL_META = {
    "distilbert-base-uncased-finetuned-sst-2-english": {"short": "DistilBERT-SST2",  "arch": "Encoder-only (BERT)"},
    "textattack/bert-base-uncased-SST-2":              {"short": "BERT-base-SST2",   "arch": "Encoder-only (BERT)"},
    "distilbert-base-cased-distilled-squad":           {"short": "DistilBERT-SQuAD", "arch": "Encoder-only (BERT)"},
    "deepset/roberta-base-squad2":                     {"short": "RoBERTa-SQuAD2",   "arch": "Encoder-only (BERT)"},
    "microsoft/resnet-18":                             {"short": "ResNet-18",        "arch": "CNN"},
    "microsoft/resnet-50":                             {"short": "ResNet-50",        "arch": "CNN"},
    "google/vit-base-patch16-224":                     {"short": "ViT-base-224",     "arch": "Vision Transformer"},
    "distilgpt2":                                      {"short": "DistilGPT-2",      "arch": "Decoder-only (GPT)"},
    "gpt2":                                            {"short": "GPT-2",            "arch": "Decoder-only (GPT)"},
    "gpt2-medium":                                     {"short": "GPT-2 Medium",     "arch": "Decoder-only (GPT)"},
    "t5-small":                                        {"short": "T5-small",         "arch": "Encoder-Decoder"},
    "sshleifer/distilbart-cnn-12-6":                   {"short": "DistilBART-CNN",   "arch": "Encoder-Decoder"},
}


def load_inputs():
    d = pd.read_csv(PROC / "dataset_clean.csv")
    cfg = pd.read_csv(PROC / "dataset_by_config.csv")
    luc = pd.read_csv(REF / "luccioni_table2.csv")
    const = pd.read_csv(REF / "constants.csv")
    kq = pd.read_csv(REPORTS / "ket_qua_mo_hinh.csv")
    poly_mdl = joblib.load(MODELS / "poly2_log10_wh.joblib")
    poly_meta = json.loads((MODELS / "poly2_log10_wh.json").read_text(encoding="utf-8"))
    return d, cfg, luc, const, kq, poly_mdl, poly_meta


def export_powerbi_kit(d: pd.DataFrame, cfg: pd.DataFrame, luc: pd.DataFrame, const: pd.DataFrame):
    PBI_DIR.mkdir(parents=True, exist_ok=True)
    const_map = const.set_index("name")["value"].to_dict()
    price = float(const_map["evn_price_vnd_per_kwh"])
    emission = float(const_map["grid_emission_g_per_kwh"])

    # 1. DimTask
    luc_sub = luc[luc["task"].isin(TASKS)][["task", "luccioni_kwh_per_1000q", "luccioni_std"]].copy()
    dim_task_rows = []
    for t in TASKS:
        m = TASK_META[t]
        r = luc_sub[luc_sub["task"] == t].iloc[0]
        dim_task_rows.append({
            "task": t,
            "task_vi": m["vi"],
            "task_group": m["group"],
            "is_generative": int(t in GEN_TASKS),
            "sort_order": m["order"],
            "color_hex": m["color"],
            "luccioni_kwh_per_1000q": float(r["luccioni_kwh_per_1000q"]),
            "luccioni_std": float(r["luccioni_std"]),
        })
    dim_task = pd.DataFrame(dim_task_rows)
    dim_task.to_csv(PBI_DIR / "DimTask.csv", index=False, encoding="utf-8-sig")

    # 2. DimModel
    dim_model = (
        d.groupby(["model", "task"], as_index=False)["params_million"]
        .first()
        .assign(
            model_short=lambda df: df["model"].map(lambda x: MODEL_META[x]["short"]),
            architecture=lambda df: df["model"].map(lambda x: MODEL_META[x]["arch"]),
            task_group=lambda df: df["task"].map(lambda x: TASK_META[x]["group"]),
        )
        .sort_values(["task", "params_million"])
    )
    dim_model.to_csv(PBI_DIR / "DimModel.csv", index=False, encoding="utf-8-sig")

    # 3. FactByConfig (93 rows enriched with NVML, power breakdown, cost per 1M)
    config_cols = ["task", "model", "batch_size", "input_len", "output_len"]
    extra = (
        d.assign(
            gpu_wh_nvml=d["gpu_kwh_nvml"] * 1000 / d["n_queries"],
            gpu_w_cc=d["gpu_kwh"] * 3.6e6 / d["seconds"],
            gpu_w_nvml=d["gpu_kwh_nvml"] * 3.6e6 / d["seconds"],
            cpu_w=d["cpu_kwh"] * 3.6e6 / d["seconds"],
            ram_w=d["ram_kwh"] * 3.6e6 / d["seconds"],
            cc_nvml_ratio=d["gpu_kwh"] / d["gpu_kwh_nvml"],
            gpu_share_pct=d["gpu_kwh"] / d["kwh"] * 100,
            ram_share_pct=d["ram_kwh"] / d["kwh"] * 100,
            cpu_share_pct=d["cpu_kwh"] / d["kwh"] * 100,
        )
        .groupby(config_cols, as_index=False)
        .agg(
            seconds_mean=("seconds", "mean"),
            gpu_wh_nvml_mean=("gpu_wh_nvml", "mean"),
            gpu_w_cc_mean=("gpu_w_cc", "mean"),
            gpu_w_nvml_mean=("gpu_w_nvml", "mean"),
            cpu_w_mean=("cpu_w", "mean"),
            ram_w_mean=("ram_w", "mean"),
            cc_nvml_ratio_med=("cc_nvml_ratio", "median"),
            gpu_share_pct=("gpu_share_pct", "mean"),
            ram_share_pct=("ram_share_pct", "mean"),
            cpu_share_pct=("cpu_share_pct", "mean"),
            is_short_cfg=("flag_short", lambda s: int(s.mean() > 0.5)),
        )
    )
    fact_cfg = cfg.merge(extra, on=config_cols, how="left")
    fact_cfg["model_short"] = fact_cfg["model"].map(lambda x: MODEL_META[x]["short"])
    fact_cfg["architecture"] = fact_cfg["model"].map(lambda x: MODEL_META[x]["arch"])
    fact_cfg["task_group"] = fact_cfg["task"].map(lambda x: TASK_META[x]["group"])
    fact_cfg["vnd_per_1m"] = fact_cfg["wh_per_query_mean"] * 1000.0 * price
    fact_cfg["kgco2_per_1m"] = fact_cfg["wh_per_query_mean"] * emission
    fact_cfg["config_key"] = (
        fact_cfg["model_short"]
        + " | B" + fact_cfg["batch_size"].astype(str)
        + " | In" + fact_cfg["input_len"].astype(str)
        + " | Out" + fact_cfg["output_len"].astype(str)
    )
    keep_cfg_cols = [
        "config_key", "task", "task_group", "model", "model_short", "architecture",
        "params_million", "batch_size", "input_len", "output_len", "n_runs",
        "wh_per_query_mean", "wh_per_query_std", "gpu_wh_nvml_mean", "cv_pct",
        "ms_per_query_mean", "seconds_mean", "power_w_mean", "gpu_w_cc_mean",
        "gpu_w_nvml_mean", "ram_w_mean", "cpu_w_mean", "cc_nvml_ratio_med",
        "gpu_share_pct", "ram_share_pct", "cpu_share_pct",
        "vnd_per_1000q_mean", "vnd_per_1m", "co2_g_per_1000q_mean", "kgco2_per_1m",
        "log10_wh_per_query", "is_short_cfg",
    ]
    fact_cfg = fact_cfg[keep_cfg_cols]
    fact_cfg.to_csv(PBI_DIR / "FactByConfig.csv", index=False, encoding="utf-8-sig")

    # 4. FactRuns (1,019 clean rows)
    fact_runs_cols = [
        "task", "model", "params_million", "batch_size", "input_len", "output_len",
        "n_queries", "run_id", "seconds", "kwh", "gpu_kwh", "cpu_kwh", "ram_kwh",
        "gpu_kwh_nvml", "wh_per_query", "log10_wh_per_query", "vnd_per_1000q",
        "co2_g_per_1000q", "power_w", "ms_per_query", "flag_short",
    ]
    d[fact_runs_cols].to_csv(PBI_DIR / "FactRuns.csv", index=False, encoding="utf-8-sig")

    # 5. DimConstants
    const.to_csv(PBI_DIR / "DimConstants.csv", index=False, encoding="utf-8-sig")

    # 6. Power BI Theme JSON (Corporate Navy + DS111 fixed 5-task colors)
    theme = {
        "name": "DS111 Corporate Navy",
        "dataColors": [
            "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac",
            "#1F3A5F", "#64748B", "#C62828",
        ],
        "background": "#FFFFFF",
        "foreground": "#1E293B",
        "tableAccent": "#1F3A5F",
        "good": "#2E7D32",
        "neutral": "#F9A825",
        "bad": "#C62828",
        "maximum": "#08519C",
        "center": "#9ECAE1",
        "minimum": "#DEEBF7",
        "null": "#CBD5E1",
        "textClasses": {
            "callout": {"fontSize": 26, "fontFace": "Segoe UI Semibold", "color": "#1E293B"},
            "title":   {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": "#1E293B"},
            "header":  {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": "#1E293B"},
            "label":   {"fontSize": 10, "fontFace": "Segoe UI",          "color": "#64748B"},
        },
        "visualStyles": {
            "*": {
                "*": {
                    "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                    "border": [{"show": True, "color": {"solid": {"color": "#E2E8F0"}}, "radius": 6}],
                    "dropShadow": [{"show": False}],
                }
            },
            "page": {
                "*": {
                    "background": [{"color": {"solid": {"color": "#F5F7FA"}}, "transparency": 0}]
                }
            },
        },
    }
    (PBI_DIR / "ds111_theme.json").write_text(
        json.dumps(theme, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 7. DAX Measures tailored 100% to DS111 Star Schema
    dax = f"""-- ============================================================================
-- DS111 · Bộ Measures DAX cho Dashboard Điện năng & Chi phí Suy luận AI
-- Nạp dữ liệu từ dashboard/powerbi/: DimTask, DimModel, FactByConfig, FactRuns
-- Quan hệ 1-nhiều (Single direction):
--   DimTask[task]  1 -> * FactByConfig[task]  (và FactRuns[task])
--   DimModel[model] 1 -> * FactByConfig[model] (và FactRuns[model])
-- ============================================================================

-- 1. KPI Nền tảng (trên 93 cấu hình độc lập, tránh giả lặp 11 lần đo)
Số cấu hình = COUNTROWS ( FactByConfig )

Số lần đo sạch = COUNTROWS ( FactRuns )

Wh/truy vấn (Trung vị) =
MEDIAN ( FactByConfig[wh_per_query_mean] )

Wh/truy vấn (Trung bình) =
AVERAGE ( FactByConfig[wh_per_query_mean] )

Wh/truy vấn NVML (Trung vị) =
MEDIAN ( FactByConfig[gpu_wh_nvml_mean] )

-- 2. Chi phí điện (EVN bình quân chưa VAT: {price:.4f} VND/kWh) & CO2 ({emission:.1f} gCO2/kWh)
VND / 1.000 truy vấn (Trung vị) =
MEDIAN ( FactByConfig[vnd_per_1000q_mean] )

VND / 1 triệu truy vấn (Trung vị) =
MEDIAN ( FactByConfig[vnd_per_1m] )

kgCO2 / 1 triệu truy vấn (Trung vị) =
MEDIAN ( FactByConfig[kgco2_per_1m] )

Tỉ số Đắt nhất / Rẻ nhất =
DIVIDE (
    MAX ( FactByConfig[wh_per_query_mean] ),
    MIN ( FactByConfig[wh_per_query_mean] )
)

-- 3. Hiệu quả tối ưu Batch 1 -> Batch 8 (so trung vị cùng bộ lọc)
Wh Batch 1 =
CALCULATE ( [Wh/truy vấn (Trung vị)], FactByConfig[batch_size] = 1 )

Wh Batch 8 =
CALCULATE ( [Wh/truy vấn (Trung vị)], FactByConfig[batch_size] = 8 )

Hệ số giảm Batch 1 -> 8 =
DIVIDE ( [Wh Batch 1], [Wh Batch 8] )

Tiết kiệm VND / 1M (Batch 1 -> 8) =
CALCULATE ( [VND / 1 triệu truy vấn (Trung vị)], FactByConfig[batch_size] = 1 )
    - CALCULATE ( [VND / 1 triệu truy vấn (Trung vị)], FactByConfig[batch_size] = 8 )

Nhãn tiết kiệm Batch 1 -> 8 =
VAR Ratio = [Hệ số giảm Batch 1 -> 8]
RETURN
    IF (
        ISBLANK ( Ratio ),
        "–",
        "▼ Giảm " & FORMAT ( Ratio, "0.0" ) & "×"
    )

-- 4. So sánh với mốc Luccioni (2024) - Bảng 2
Luccioni kWh / 1.000 truy vấn =
AVERAGE ( DimTask[luccioni_kwh_per_1000q] )

Tỉ số Luccioni / Nhóm đo =
DIVIDE ( [Luccioni kWh / 1.000 truy vấn], [Wh/truy vấn (Trung bình)] )

-- 5. Chất lượng phép đo (CodeCarbon vs NVML & Độ lặp lại CV%)
Tỉ số CodeCarbon / NVML =
MEDIAN ( FactByConfig[cc_nvml_ratio_med] )

CV % lặp lại (Trung vị) =
MEDIAN ( FactByConfig[cv_pct] )

Công suất GPU NVML (W) =
MEDIAN ( FactByConfig[gpu_w_nvml_mean] )

-- 6. Màu động theo Task & Ngữ nghĩa (thân thiện người mù màu)
Màu theo Task =
SELECTEDVALUE ( DimTask[color_hex], "#1F3A5F" )

Màu cảnh báo CV % =
SWITCH (
    TRUE (),
    ISBLANK ( [CV % lặp lại (Trung vị)] ), "#94A3B8",
    [CV % lặp lại (Trung vị)] <= 2.0,      "#2E7D32",
    [CV % lặp lại (Trung vị)] <= 3.5,      "#F9A825",
                                           "#C62828"
)
"""
    (PBI_DIR / "measures.dax").write_text(dax, encoding="utf-8")
    return fact_cfg, dim_task, dim_model


def build_payload(d, fact_cfg, dim_task, dim_model, const, kq, poly_mdl, poly_meta):
    const_map = const.set_index("name")["value"].to_dict()
    price = float(const_map["evn_price_vnd_per_kwh"])
    emission = float(const_map["grid_emission_g_per_kwh"])

    # Paired ratios from fact_cfg (exact match to 04_eda.ipynb)
    keys = ["model", "batch_size", "input_len", "output_len"]

    def pair_ratio(factor, hi, lo):
        others = [k for k in keys if k != factor]
        p = fact_cfg.pivot_table(index=["task", "task_group"] + others, columns=factor, values="wh_per_query_mean")
        if hi not in p.columns or lo not in p.columns:
            return pd.DataFrame(columns=["task", "task_group", "ratio"])
        return (p[hi] / p[lo]).dropna().rename("ratio").reset_index()

    r_b1_8 = pair_ratio("batch_size", 1, 8)
    r_b8_32 = pair_ratio("batch_size", 8, 32)
    r_o100 = pair_ratio("output_len", 100, 20)
    r_o50 = pair_ratio("output_len", 50, 20)
    r_in = pair_ratio("input_len", 128, 32)

    paired_effects = [
        {"label": "Batch 1 → 8 (Task sinh)",       "group": "Sinh nội dung", "median": float(r_b1_8[r_b1_8["task_group"] == "Sinh nội dung"]["ratio"].median()), "n": int((r_b1_8["task_group"] == "Sinh nội dung").sum()), "dir": "down"},
        {"label": "Output 20 → 100 (Task sinh)",   "group": "Sinh nội dung", "median": float(r_o100["ratio"].median()), "n": int(len(r_o100)), "dir": "up"},
        {"label": "Input 32 → 128 (TC, QA)",       "group": "Không sinh",    "median": float(r_in[r_in["task_group"] == "Không sinh"]["ratio"].median()), "n": int((r_in["task_group"] == "Không sinh").sum()), "dir": "up"},
        {"label": "Output 20 → 50 (Task sinh)",    "group": "Sinh nội dung", "median": float(r_o50["ratio"].median()), "n": int(len(r_o50)), "dir": "up"},
        {"label": "Batch 1 → 8 (Task không sinh)", "group": "Không sinh",    "median": float(r_b1_8[r_b1_8["task_group"] == "Không sinh"]["ratio"].median()), "n": int((r_b1_8["task_group"] == "Không sinh").sum()), "dir": "down"},
        {"label": "Batch 8 → 32 (Task không sinh)","group": "Không sinh",    "median": float(r_b8_32["ratio"].median()), "n": int(len(r_b8_32)), "dir": "down"},
        {"label": "Input 32 → 128 (Task sinh)",    "group": "Sinh nội dung", "median": float(r_in[r_in["task_group"] == "Sinh nội dung"]["ratio"].median()), "n": int((r_in["task_group"] == "Sinh nội dung").sum()), "dir": "up"},
    ]

    # Power share by task (exact match to 04_eda.ipynb cell 54)
    share = d.groupby("task")[["gpu_kwh", "cpu_kwh", "ram_kwh"]].sum().reindex(TASKS)
    share = share.div(share.sum(axis=1), axis=0) * 100
    power_share = [
        {
            "task": t,
            "gpu": round(float(share.loc[t, "gpu_kwh"]), 1),
            "ram": round(float(share.loc[t, "ram_kwh"]), 1),
            "cpu": round(float(share.loc[t, "cpu_kwh"]), 1),
        }
        for t in TASKS
    ]

    # Exact Poly2 model parameters for live JS inference
    scaler = poly_mdl.named_steps["standardscaler"]
    poly = poly_mdl.named_steps["polynomialfeatures"]
    lr = poly_mdl.named_steps["linearregression"]
    poly_export = {
        "features": poly_meta["features"],
        "domain": poly_meta["domain"],
        "factor_p90_one_shot": float(poly_meta["factor_p90_one_shot"]),
        "factor_p90_zero_shot": float(poly_meta["factor_p90_zero_shot"]),
        "mean": [float(v) for v in scaler.mean_],
        "scale": [float(v) for v in scaler.scale_],
        "powers": [[int(x) for x in row] for row in poly.powers_],
        "coef": [float(v) for v in lr.coef_],
        "intercept": float(lr.intercept_),
    }

    # Verify JS math equivalence in Python right here
    X_check = pd.read_csv(PROC / "X.csv").to_numpy(dtype=float)
    z = (X_check - np.array(poly_export["mean"])) / np.array(poly_export["scale"])
    powers = np.array(poly_export["powers"])
    # compute monomials identically to JS loop
    poly_feats = np.prod(z[:, None, :] ** powers[None, :, :], axis=2)
    y_js = poly_feats @ np.array(poly_export["coef"]) + poly_export["intercept"]
    y_sk = poly_mdl.predict(pd.read_csv(PROC / "X.csv"))
    max_diff = float(np.max(np.abs(y_js - y_sk)))
    assert max_diff < 1e-11, f"Poly2 JS export mismatch: {max_diff}"
    print(f"Verified Poly2 exact export: max |y_js - y_sklearn| = {max_diff:.2e}")

    # Clean records for frontend
    cfg_records = []
    for r in fact_cfg.itertuples(index=False):
        cfg_records.append({
            "k": r.config_key,
            "t": r.task,
            "g": r.task_group,
            "m": r.model,
            "ms": r.model_short,
            "ar": r.architecture,
            "p": round(float(r.params_million), 2),
            "b": int(r.batch_size),
            "in": int(r.input_len),
            "out": int(r.output_len),
            "nr": int(r.n_runs),
            "wh": float(r.wh_per_query_mean),
            "wh_nvml": float(r.gpu_wh_nvml_mean),
            "cv": round(float(r.cv_pct), 2),
            "msq": round(float(r.ms_per_query_mean), 3),
            "sec": round(float(r.seconds_mean), 2),
            "pw": round(float(r.power_w_mean), 2),
            "pw_cc": round(float(r.gpu_w_cc_mean), 2),
            "pw_nv": round(float(r.gpu_w_nvml_mean), 2),
            "cc_nv": round(float(r.cc_nvml_ratio_med), 3),
            "vnd1m": round(float(r.vnd_per_1m), 2),
            "co2_1m": round(float(r.kgco2_per_1m), 4),
            "short": int(r.is_short_cfg),
        })

    model_bench = []
    for r in kq.itertuples(index=False):
        model_bench.append({
            "name": r[0],
            "A_R2": round(float(r[1]), 3),
            "A_med": round(float(r[4]), 1),
            "B_R2": round(float(r[6]), 3),
            "B_med": round(float(r[9]), 1),
            "B_p90": round(float(r[10]), 1),
            "B_gop_med": round(float(r[12]), 1),
            "B_mac12": round(float(r[14]), 1),
            "B_mac5": round(float(r[15]), 1),
            "C_R2": round(float(r[17]), 3),
            "C_med": round(float(r[20]), 1),
        })

    return {
        "constants": {
            "price_vnd_kwh": price,
            "emission_g_kwh": emission,
            "total_runs": int(len(d)),
            "total_configs": int(len(fact_cfg)),
            "total_models": int(dim_model["model"].nunique()),
            "gpu": "NVIDIA Tesla T4 (TDP 70 W)",
            "measured_date": "10/11/2026",
            "cc_nvml_r": round(float(d["gpu_kwh"].corr(d["gpu_kwh_nvml"])), 4),
            "cc_nvml_offset_w": round(float(((d["gpu_kwh"] - d["gpu_kwh_nvml"]) * 3.6e6 / d["seconds"]).median()), 2),
            "cc_over_tdp_pct": round(float((d["gpu_kwh"] * 3.6e6 / d["seconds"] > 70).mean() * 100), 1),
            "cv_median_pct": round(float(fact_cfg["cv_pct"].median()), 2),
        },
        "tasks": dim_task.to_dict(orient="records"),
        "models": dim_model.to_dict(orient="records"),
        "configs": cfg_records,
        "paired_effects": paired_effects,
        "power_share": power_share,
        "model_bench": model_bench,
        "poly2": poly_export,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>DS111 · Dashboard Điện năng & Chi phí Suy luận AI</title>
<style>
  :root {
    --bg: #F5F7FA;
    --surface: #FFFFFF;
    --navy: #1F3A5F;
    --navy-dark: #152945;
    --navy-soft: #EBF1F8;
    --ink: #1E293B;
    --muted: #64748B;
    --border: #E2E8F0;
    --accent: #F18F01;
    --good: #2E7D32;
    --good-bg: #ECFDF3;
    --warn: #B45309;
    --warn-bg: #FFFBEB;
    --bad: #C62828;
    --bad-bg: #FEF2F2;
    --radius: 8px;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: "Segoe UI", system-ui, -apple-system, Roboto, Arial, sans-serif;
    font-size: 14px;
    line-height: 1.45;
    -webkit-font-smoothing: antialiased;
  }
  .num { font-variant-numeric: tabular-nums; }

  /* Top Corporate Navy Header */
  .topbar {
    background: var(--navy);
    color: #FFFFFF;
    border-bottom: 1px solid var(--navy-dark);
    position: sticky; top: 0; z-index: 40;
  }
  .topbar-inner {
    max-width: 1440px; margin: 0 auto;
    padding: 0 20px;
    display: flex; align-items: center; justify-content: space-between;
    gap: 16px; min-height: 56px; flex-wrap: wrap;
  }
  .brand {
    display: flex; align-items: center; gap: 10px;
  }
  .brand-mark {
    width: 30px; height: 30px; border-radius: 6px;
    background: var(--accent); color: #FFFFFF;
    display: grid; place-items: center;
    font-weight: 800; font-size: 13px; letter-spacing: -0.02em;
    flex-shrink: 0;
  }
  .brand-title { font-size: 15px; font-weight: 700; letter-spacing: -0.01em; }
  .brand-sub { font-size: 11.5px; color: #CBD5E1; }

  .tabs {
    display: flex; align-items: center; gap: 4px; flex-wrap: wrap;
  }
  .tab-btn {
    background: transparent; color: #CBD5E1; border: none;
    padding: 7px 10px; border-radius: 6px;
    font-size: 12.5px; font-weight: 600; cursor: pointer;
    transition: background .15s, color .15s;
    white-space: nowrap;
  }
  .tab-btn:hover { background: rgba(255,255,255,0.10); color: #FFFFFF; }
  .tab-btn.active { background: #FFFFFF; color: var(--navy); }

  /* Synced Slicer Strip */
  .slicer-bar {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
  }
  .slicer-inner {
    max-width: 1440px; margin: 0 auto;
    padding: 10px 20px;
    display: flex; align-items: center; justify-content: space-between;
    gap: 12px; flex-wrap: wrap;
  }
  .slicers {
    display: flex; align-items: center; gap: 14px; flex-wrap: wrap;
  }
  .slicer-item { display: flex; align-items: center; gap: 6px; }
  .slicer-label { font-size: 12px; font-weight: 600; color: var(--muted); white-space: nowrap; }
  select.slicer-select {
    background: var(--bg);
    border: 1px solid var(--border); border-radius: 6px;
    padding: 5px 10px; font-size: 12.5px; font-weight: 500;
    color: var(--ink); cursor: pointer; font-family: inherit;
  }
  select.slicer-select:focus { outline: 2px solid #257de0; outline-offset: 1px; }
  .slicer-right { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .status-pill {
    font-size: 12px; font-weight: 600; color: var(--navy);
    background: var(--navy-soft); padding: 4px 10px; border-radius: 999px;
  }
  .btn-reset {
    background: #FFFFFF; border: 1px solid var(--border); color: var(--ink);
    padding: 5px 11px; border-radius: 6px; font-size: 12px; font-weight: 600;
    cursor: pointer; font-family: inherit;
  }
  .btn-reset:hover { background: var(--bg); border-color: #CBD5E1; }

  /* Main Container */
  .wrap {
    max-width: 1440px; margin: 0 auto;
    padding: 16px 20px 32px;
  }
  .page { display: none; }
  .page.active { display: block; }

  /* KPI Grid */
  .kpi-grid {
    display: grid; grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 12px; margin-bottom: 14px;
  }
  .kpi-card {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: var(--radius); padding: 13px 15px;
    display: flex; flex-direction: column; justify-content: space-between;
    border-top: 3px solid var(--navy);
  }
  .kpi-card.accent { border-top-color: var(--accent); }
  .kpi-card.good { border-top-color: var(--good); }
  .kpi-label { font-size: 11.5px; font-weight: 600; color: var(--muted); }
  .kpi-value {
    font-size: 22px; font-weight: 700; color: var(--ink);
    margin: 5px 0 3px; letter-spacing: -0.02em;
  }
  .kpi-sub { font-size: 11.5px; color: var(--muted); }
  .badge-good { color: var(--good); font-weight: 700; }
  .badge-warn { color: var(--warn); font-weight: 700; }
  .badge-bad  { color: var(--bad); font-weight: 700; }

  /* Visual Grid */
  .grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin-bottom: 14px; }
  .grid-12 { display: grid; grid-template-columns: 1.35fr 1fr; gap: 14px; margin-bottom: 14px; }
  .grid-sim { display: grid; grid-template-columns: 390px 1fr; gap: 16px; align-items: start; }

  .card {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: var(--radius); padding: 15px 17px;
  }
  .card-head {
    display: flex; align-items: flex-start; justify-content: space-between;
    gap: 12px; margin-bottom: 10px;
  }
  .card-title { font-size: 13.5px; font-weight: 700; color: var(--ink); margin: 0; }
  .card-sub { font-size: 11.5px; color: var(--muted); margin-top: 2px; }
  .chart-box { width: 100%; position: relative; }
  .chart-box svg { display: block; width: 100%; height: auto; }

  /* Legend */
  .legend {
    display: flex; align-items: center; gap: 12px; flex-wrap: wrap;
    font-size: 11.5px; color: var(--muted); margin-top: 6px;
  }
  .legend-item { display: inline-flex; align-items: center; gap: 5px; cursor: pointer; }
  .legend-swatch { width: 10px; height: 10px; border-radius: 2px; display: inline-block; flex-shrink: 0; }

  /* Tables */
  .table-controls {
    display: flex; align-items: center; justify-content: space-between;
    gap: 10px; margin-bottom: 10px; flex-wrap: wrap;
  }
  .search-input {
    border: 1px solid var(--border); border-radius: 6px;
    padding: 6px 10px; font-size: 12.5px; width: 260px; font-family: inherit;
  }
  .search-input:focus { outline: 2px solid #257de0; outline-offset: 1px; }
  .table-wrap { overflow-x: auto; max-height: 470px; overflow-y: auto; border: 1px solid var(--border); border-radius: 6px; }
  table.data-table { width: 100%; border-collapse: collapse; font-size: 11.8px; }
  table.data-table th {
    position: sticky; top: 0; z-index: 5;
    background: var(--navy-soft); color: var(--navy);
    font-weight: 700; text-align: left; padding: 7px 7px;
    border-bottom: 1px solid var(--border); cursor: pointer; white-space: nowrap;
    user-select: none;
  }
  table.data-table th:hover { background: #DDE7F3; }
  table.data-table th.num-col, table.data-table td.num-col { text-align: right; }
  table.data-table td {
    padding: 6px 7px; border-bottom: 1px solid #F1F5F9; white-space: nowrap;
  }
  table.data-table tr:hover td { background: #F8FAFC; }
  .task-pill {
    display: inline-flex; align-items: center; gap: 5px;
    font-size: 11px; font-weight: 600; padding: 2px 6px; border-radius: 999px;
    background: var(--bg); color: var(--ink); border: 1px solid var(--border);
  }
  .dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; flex-shrink: 0; }
  .bar-cell { display: inline-flex; align-items: center; gap: 5px; justify-content: flex-end; min-width: 96px; }
  .mini-bar-track { width: 38px; height: 6px; background: #E2E8F0; border-radius: 3px; overflow: hidden; }
  .mini-bar-fill { height: 100%; border-radius: 3px; }

  /* Insight / Callout List */
  .kr-list { display: flex; flex-direction: column; gap: 10px; }
  .kr-item {
    border-left: 3px solid var(--navy); background: #F8FAFC;
    padding: 9px 12px; border-radius: 0 6px 6px 0;
  }
  .kr-item.accent { border-left-color: var(--accent); }
  .kr-item.good { border-left-color: var(--good); }
  .kr-title { font-size: 12.5px; font-weight: 700; color: var(--ink); }
  .kr-desc { font-size: 12px; color: var(--muted); margin-top: 2px; }

  /* Simulator Controls */
  .form-group { margin-bottom: 13px; }
  .form-label {
    display: flex; justify-content: space-between; align-items: baseline;
    font-size: 12.5px; font-weight: 600; color: var(--ink); margin-bottom: 5px;
  }
  .form-hint { font-size: 11px; color: var(--muted); font-weight: 500; }
  .form-input, .form-select {
    width: 100%; padding: 7px 10px; border: 1px solid var(--border);
    border-radius: 6px; font-size: 13px; font-family: inherit; color: var(--ink); background: #FFFFFF;
  }
  .form-input:disabled { background: #F1F5F9; color: #94A3B8; cursor: not-allowed; }
  .range-row { display: flex; align-items: center; gap: 10px; }
  .range-row input[type="range"] { flex: 1; accent-color: var(--navy); }
  .range-row input[type="number"] { width: 86px; }
  .seg-group { display: flex; gap: 6px; flex-wrap: wrap; }
  .seg-btn {
    flex: 1; min-width: 56px; padding: 6px 8px; border: 1px solid var(--border);
    border-radius: 6px; background: #FFFFFF; color: var(--ink);
    font-size: 12.5px; font-weight: 600; cursor: pointer; font-family: inherit;
  }
  .seg-btn.active { background: var(--navy); color: #FFFFFF; border-color: var(--navy); }
  .seg-btn:disabled { opacity: 0.4; cursor: not-allowed; }
  .preset-row { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 6px; }
  .preset-btn {
    background: var(--navy-soft); border: 1px solid #CBD5E1; color: var(--navy);
    font-size: 11.5px; font-weight: 600; padding: 4px 8px; border-radius: 6px; cursor: pointer;
  }
  .preset-btn:hover { background: #DDE7F3; }
  .preset-btn.warn { background: var(--warn-bg); color: var(--warn); border-color: #FCD34D; }

  .alert {
    padding: 10px 13px; border-radius: 6px; font-size: 12.5px; margin-bottom: 12px;
    border: 1px solid transparent;
  }
  .alert.ok   { background: var(--good-bg); border-color: #BBF7D0; color: #166534; }
  .alert.warn { background: var(--bad-bg); border-color: #FECACA; color: #991B1B; font-weight: 600; }

  /* Floating SVG Tooltip */
  .tooltip {
    position: fixed; pointer-events: none; z-index: 100;
    background: rgba(15, 23, 42, 0.95); color: #F8FAFC;
    padding: 8px 11px; border-radius: 6px; font-size: 12px;
    box-shadow: 0 8px 20px rgba(15,23,42,0.22);
    max-width: 290px; display: none; line-height: 1.45;
  }
  .tooltip strong { color: #FFFFFF; }
  .tooltip .tt-muted { color: #CBD5E1; font-size: 11px; }

  .footer-bar {
    max-width: 1440px; margin: 4px auto 0; padding: 12px 20px;
    border-top: 1px solid var(--border); color: var(--muted); font-size: 11.5px;
    display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px;
  }

  @media (max-width: 1100px) {
    .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .grid-2, .grid-12, .grid-sim { grid-template-columns: 1fr; }
  }
</style>
</head>
<body>

<header class="topbar">
  <div class="topbar-inner">
    <div class="brand">
      <div class="brand-mark">DS</div>
      <div>
        <div class="brand-title">DS111 · Điện năng Suy luận AI</div>
        <div class="brand-sub" id="hdr-meta">Tesla T4 · 12 mô hình · 93 cấu hình · 1.019 lần đo</div>
      </div>
    </div>
    <nav class="tabs" role="tablist">
      <button class="tab-btn active" data-page="p1">1. Tổng quan KPI</button>
      <button class="tab-btn" data-page="p2">2. Batch & Độ dài</button>
      <button class="tab-btn" data-page="p3">3. Luccioni & Đo lường</button>
      <button class="tab-btn" data-page="p4">4. Chi tiết Mô hình</button>
      <button class="tab-btn" data-page="p5">5. Mô phỏng Dự đoán</button>
    </nav>
  </div>
</header>

<section class="slicer-bar" id="slicer-bar">
  <div class="slicer-inner">
    <div class="slicers">
      <div class="slicer-item">
        <span class="slicer-label">Nhóm task:</span>
        <select id="sl-group" class="slicer-select">
          <option value="ALL">Tất cả (2 nhóm)</option>
          <option value="Sinh nội dung">Sinh nội dung (TG, SUM)</option>
          <option value="Không sinh">Không sinh (TC, QA, IC)</option>
        </select>
      </div>
      <div class="slicer-item">
        <span class="slicer-label">Task:</span>
        <select id="sl-task" class="slicer-select">
          <option value="ALL">Tất cả 5 task</option>
        </select>
      </div>
      <div class="slicer-item">
        <span class="slicer-label">Batch size:</span>
        <select id="sl-batch" class="slicer-select">
          <option value="ALL">Tất cả (1, 8, 32)</option>
          <option value="1">Batch 1</option>
          <option value="8">Batch 8</option>
          <option value="32">Batch 32</option>
        </select>
      </div>
      <div class="slicer-item">
        <span class="slicer-label">Kiến trúc:</span>
        <select id="sl-arch" class="slicer-select">
          <option value="ALL">Tất cả kiến trúc</option>
        </select>
      </div>
    </div>
    <div class="slicer-right">
      <span class="status-pill num" id="filter-status">93 / 93 cấu hình · 1.019 lần đo</span>
      <button class="btn-reset" id="btn-reset">Đặt lại bộ lọc</button>
    </div>
  </div>
</section>

<main class="wrap">
  <!-- PAGE 1: TỔNG QUAN KPI -->
  <section id="p1" class="page active">
    <div class="kpi-grid" id="p1-kpis"></div>

    <div class="grid-12">
      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Hai task sinh nội dung tốn điện gấp 22–39 lần nhóm không sinh</h2>
            <div class="card-sub">Trung vị Wh/truy vấn theo task (thang log, đoạn mờ = khoảng min–max giữa các cấu hình). Bấm vào thanh task để lọc.</div>
          </div>
        </div>
        <div class="chart-box" id="chart-p1-task"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Cơ cấu điện năng: GPU ~77%, RAM ước lượng ~21%, CPU ~2%</h2>
            <div class="card-sub">Tỉ trọng thành phần trong tổng điện CodeCarbon theo từng task (tỉ trọng RAM tăng lên 24% ở summarization do t5-small chạy dưới tải GPU).</div>
          </div>
        </div>
        <div class="chart-box" id="chart-p1-share"></div>
        <div class="legend">
          <span class="legend-item"><span class="legend-swatch" style="background:#1F3A5F"></span>GPU (đo trực tiếp)</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#2E86AB"></span>RAM (ước lượng)</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#94A3B8"></span>CPU (ước lượng)</span>
        </div>
      </div>
    </div>

    <div class="grid-12">
      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Chi phí điện cho 1 triệu truy vấn: ~242 VND (không sinh) vs 6.596–7.780 VND (sinh)</h2>
            <div class="card-sub">Phân bố 93 cấu hình trên thang log (chấm đậm = trung vị cấu hình; giá điện EVN 2.159,9 VND/kWh, chưa VAT, chưa tính PUE).</div>
          </div>
        </div>
        <div class="chart-box" id="chart-p1-cost"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Mục tiêu & Kết quả then chốt (Goal · Metric · Key Result)</h2>
            <div class="card-sub">Khung ra quyết định triển khai mô hình AI tiết kiệm điện năng (DS111 Bài 3 → Bài 5).</div>
          </div>
        </div>
        <div class="kr-list">
          <div class="kr-item">
            <div class="kr-title">Goal · Giảm chi phí điện trên 1.000 / 1 triệu truy vấn AI</div>
            <div class="kr-desc">Định lượng tác động của task, batch size, độ dài input/output và kích thước mô hình trên GPU Tesla T4.</div>
          </div>
          <div class="kr-item good">
            <div class="kr-title">KR 1 · Gộp batch 1 → 8 giảm trung vị 6,14× ở task sinh nội dung</div>
            <div class="kr-desc">Text generation tiết kiệm trung vị 17.397 VND và 5,31 kg CO₂ mỗi triệu truy vấn (tối đa 78.023 VND & 23,81 kg CO₂).</div>
          </div>
          <div class="kr-item accent">
            <div class="kr-title">KR 2 · Giới hạn độ dài output giảm điện gần tỉ lệ thuận</div>
            <div class="kr-desc">Output tăng 5× (20 → 100 token) làm điện tăng 4,75× (độ co giãn 0,93–1,02). Cấu hình đắt nhất gấp 1.474× cấu hình rẻ nhất.</div>
          </div>
          <div class="kr-item">
            <div class="kr-title">KR 3 · Đo trước 1 cấu hình giúp dự đoán mô hình mới sai ~15,6%</div>
            <div class="kr-desc">Đa thức bậc 2 (Cách B cân bằng 12 MH: R² = 0,988, macro 16,4%) giảm mạnh sai số so với không đo gì (51,3%).</div>
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- PAGE 2: BATCH & ĐỘ DÀI -->
  <section id="p2" class="page">
    <div class="grid-2">
      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Batch 1 → 8 giảm mạnh nhất ở task sinh (5,9–6,9×); 8 → 32 chỉ giảm thêm 1,1×</h2>
            <div class="card-sub">Trung bình nhân Wh/truy vấn theo batch size (trục tung log; đường nét đứt cho TC để không bị QA che khuất).</div>
          </div>
        </div>
        <div class="chart-box" id="chart-p2-batch"></div>
        <div class="legend" id="legend-p2-batch"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Điện năng tăng gần tỉ lệ thuận với số token sinh ra (20 → 50 → 100)</h2>
            <div class="card-sub">Trung bình nhân Wh/truy vấn trên hai task sinh nội dung (nét liền = Batch 1, nét đứt = Batch 8).</div>
          </div>
        </div>
        <div class="chart-box" id="chart-p2-output"></div>
        <div class="legend">
          <span class="legend-item"><span class="legend-swatch" style="background:#f2a600"></span>text generation (B1 liền / B8 đứt)</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#ee7fac"></span>summarization (B1 liền / B8 đứt)</span>
        </div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Tương tác yếu tố × task: Input quan trọng ở TC/QA (3,6×), không đáng kể ở task sinh (1,08×)</h2>
            <div class="card-sub">Trung vị tỉ số giữa các cặp cấu hình chỉ khác nhau đúng 1 yếu tố (cùng mô hình, cố định các mức còn lại).</div>
          </div>
        </div>
        <div class="chart-box" id="chart-p2-pairs"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Mô hình nhiều tham số hơn tốn điện hơn, ngoại trừ t5-small chạy dưới tải GPU</h2>
            <div class="card-sub">So sánh ở mức chuẩn (batch 1, input 32 hoặc 0, output 20 hoặc 0; trục log-log). Di chuột vào điểm để xem công suất GPU.</div>
          </div>
        </div>
        <div class="chart-box" id="chart-p2-params"></div>
      </div>
    </div>
  </section>

  <!-- PAGE 3: LUCCIONI & CHẤT LƯỢNG ĐO -->
  <section id="p3" class="page">
    <div class="grid-2">
      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Thứ hạng 5 task khớp Luccioni (Spearman 0,80), số tuyệt đối thấp hơn 6–36 lần</h2>
            <div class="card-sub">kWh / 1.000 truy vấn (thang log): chấm đặc = Nhóm đo (T4, trung bình cấu hình), chấm rỗng = Luccioni (2024, A100). Chỉ so thứ hạng.</div>
          </div>
        </div>
        <div class="chart-box" id="chart-p3-luccioni"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">CodeCarbon cao hơn NVML một độ lệch cộng cố định ~10,1 W (tương quan r = 0,9997)</h2>
            <div class="card-sub">Tỉ số CodeCarbon/NVML theo công suất GPU NVML trên 93 cấu hình. Đường đứt nét: đường cong lý thuyết 1 + 10,1 / P_NVML.</div>
          </div>
        </div>
        <div class="chart-box" id="chart-p3-ccnvml"></div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">So sánh mô hình dự đoán (Bài 5): Đa thức bậc 2 ổn định nhất trên 3 cách chia</h2>
            <div class="card-sub">Sai trung vị (%) càng thấp càng tốt. Cách B cân bằng 12 mô hình (trọng số nghịch đảo) đi kèm Macro 12 MH và Cách C.</div>
          </div>
        </div>
        <div class="chart-box" id="chart-p3-models"></div>
        <div class="legend">
          <span class="legend-item"><span class="legend-swatch" style="background:#2E86AB"></span>Cách A (cấu hình mới)</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#1F3A5F"></span>Cách B cân bằng 12 MH</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#F18F01"></span>Cách B Macro 12 MH</span>
          <span class="legend-item"><span class="legend-swatch" style="background:#94A3B8"></span>Cách C (không đo trước)</span>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Kiểm định chất lượng & Hạn chế đo lường cần lưu ý</h2>
            <div class="card-sub">Tổng hợp từ bước tiền xử lý (Bài 2) và phân tích chất lượng đo (Bài 4 mục 7).</div>
          </div>
        </div>
        <div class="kr-list" id="p3-quality-notes"></div>
      </div>
    </div>
  </section>

  <!-- PAGE 4: CHI TIẾT 12 MÔ HÌNH & 93 CẤU HÌNH -->
  <section id="p4" class="page">
    <div class="card" style="margin-bottom:14px;">
      <div class="card-head">
        <div>
          <h2 class="card-title">Xếp hạng 12 mô hình AI theo trung vị Wh/truy vấn (thang log)</h2>
          <div class="card-sub">Hiển thị trung vị và khoảng min–max cấu hình trong vùng lọc hiện tại.</div>
        </div>
      </div>
      <div class="chart-box" id="chart-p4-models"></div>
    </div>

    <div class="card">
      <div class="table-controls">
        <div>
          <h2 class="card-title">Bảng tra cứu chi tiết 93 cấu hình đo (đã gộp 10–11 lần lặp)</h2>
          <div class="card-sub">Bấm vào tiêu đề cột để sắp xếp tăng/giảm dần. Dữ liệu khớp 100% với <code>FactByConfig.csv</code>.</div>
        </div>
        <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
          <input type="text" id="tbl-search" class="search-input" placeholder="Tìm mô hình, task, kiến trúc..." />
          <button class="btn-reset" id="btn-export-csv">Xuất CSV đang lọc</button>
        </div>
      </div>
      <div class="table-wrap">
        <table class="data-table" id="cfg-table">
          <thead>
            <tr>
              <th data-col="ms">Mô hình</th>
              <th data-col="t">Task</th>
              <th data-col="ar">Kiến trúc</th>
              <th data-col="p" class="num-col">Params (M)</th>
              <th data-col="b" class="num-col">Batch</th>
              <th data-col="in" class="num-col">In</th>
              <th data-col="out" class="num-col">Out</th>
              <th data-col="wh" class="num-col">Wh / query</th>
              <th data-col="vnd1m" class="num-col">VND / 1M</th>
              <th data-col="co2_1m" class="num-col">kgCO₂ / 1M</th>
              <th data-col="msq" class="num-col">ms / q</th>
              <th data-col="pw_nv" class="num-col">NVML (W)</th>
              <th data-col="cv" class="num-col">CV %</th>
            </tr>
          </thead>
          <tbody id="cfg-tbody"></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- PAGE 5: MÔ PHỎNG DỰ ĐOÁN (POLY2 LIVE) -->
  <section id="p5" class="page">
    <div class="grid-sim">
      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Thông số mô phỏng (Mô hình Poly2 đã huấn luyện)</h2>
            <div class="card-sub">Chạy trực tiếp bộ trọng số trích xuất từ <code>models/poly2_log10_wh.joblib</code>.</div>
          </div>
        </div>

        <div class="form-group">
          <label class="form-label">Cấu hình mẫu nhanh</label>
          <div class="preset-row">
            <button class="preset-btn" data-preset="sst2">DistilBERT (TC)</button>
            <button class="preset-btn" data-preset="resnet">ResNet-50 (IC)</button>
            <button class="preset-btn" data-preset="gpt2">GPT-2 (TG)</button>
            <button class="preset-btn" data-preset="gpt2m">GPT-2 Medium</button>
            <button class="preset-btn warn" data-preset="llm7b">Thử LLM 7B (ngoại suy)</button>
          </div>
        </div>

        <div class="form-group">
          <label class="form-label" for="sim-task">Loại task <span class="form-hint" id="sim-task-hint"></span></label>
          <select id="sim-task" class="form-select"></select>
        </div>

        <div class="form-group">
          <label class="form-label" for="sim-params">Số tham số (triệu) <span class="form-hint" id="sim-params-dom"></span></label>
          <div class="range-row">
            <input type="range" id="sim-params-range" min="10" max="400" step="0.5" value="124.44" />
            <input type="number" id="sim-params" class="form-input num" step="0.1" value="124.44" />
          </div>
        </div>

        <div class="form-group">
          <label class="form-label">Batch size <span class="form-hint" id="sim-batch-dom"></span></label>
          <div class="seg-group" id="sim-batch-group">
            <button class="seg-btn" data-batch="1">1</button>
            <button class="seg-btn active" data-batch="8">8</button>
            <button class="seg-btn" data-batch="32">32</button>
          </div>
        </div>

        <div class="form-group">
          <label class="form-label" for="sim-in">Độ dài Input (token) <span class="form-hint" id="sim-in-dom"></span></label>
          <div class="range-row">
            <input type="range" id="sim-in-range" min="32" max="128" step="16" value="128" />
            <input type="number" id="sim-in" class="form-input num" min="0" max="512" value="128" />
          </div>
        </div>

        <div class="form-group">
          <label class="form-label" for="sim-out">Độ dài Output (token) <span class="form-hint" id="sim-out-dom"></span></label>
          <div class="range-row">
            <input type="range" id="sim-out-range" min="20" max="100" step="5" value="50" />
            <input type="number" id="sim-out" class="form-input num" min="0" max="500" value="50" />
          </div>
        </div>

        <div class="form-group">
          <label class="form-label">Tình huống đo trước (chọn khoảng sai số 90%)</label>
          <div class="seg-group" id="sim-mode-group">
            <button class="seg-btn active" data-mode="one_shot">Đã đo 1 cấu hình (÷/×1,39)</button>
            <button class="seg-btn" data-mode="zero_shot">Chưa đo trước (÷/×2,30)</button>
          </div>
        </div>

        <div class="grid-2" style="margin-bottom:0; gap:10px;">
          <div class="form-group" style="margin-bottom:0;">
            <label class="form-label" for="sim-vol">Số truy vấn</label>
            <select id="sim-vol" class="form-select num">
              <option value="1000">1.000 truy vấn</option>
              <option value="100000">100.000 truy vấn</option>
              <option value="1000000" selected>1.000.000 truy vấn</option>
              <option value="10000000">10.000.000 truy vấn</option>
            </select>
          </div>
          <div class="form-group" style="margin-bottom:0;">
            <label class="form-label" for="sim-pue">Hệ số PUE <span class="form-hint">1,0 = chỉ IT</span></label>
            <input type="number" id="sim-pue" class="form-input num" min="1.0" max="2.0" step="0.1" value="1.0" />
          </div>
        </div>
      </div>

      <div>
        <div id="sim-domain-alert" class="alert ok"></div>

        <div class="kpi-grid" style="grid-template-columns: repeat(3, minmax(0, 1fr));" id="sim-kpis"></div>

        <div class="card" style="margin-bottom:14px;">
          <div class="card-head">
            <div>
              <h2 class="card-title">So sánh kịch bản Batch cho đúng cấu hình bạn đang chọn</h2>
              <div class="card-sub">Ước tính chi phí điện & phát thải khi thay đổi batch size (giữ nguyên task, số tham số, input, output).</div>
            </div>
          </div>
          <div class="chart-box" id="chart-sim-batch"></div>
        </div>

        <div class="card">
          <div class="card-head">
            <div>
              <h2 class="card-title">Đối chiếu với 3 cấu hình đo thật gần nhất trong dataset</h2>
              <div class="card-sub">Giúp kiểm chứng dự đoán của Poly2 so với số đo thực tế trên Tesla T4.</div>
            </div>
          </div>
          <div id="sim-nearest"></div>
        </div>
      </div>
    </div>
  </section>
</main>

<footer class="footer-bar">
  <div>Đồ án DS111 · UIT · Dữ liệu tự đo trên Google Colab Tesla T4 (10/11/2026) · Mốc so sánh: Luccioni và cộng sự (2024)</div>
  <div>Giá điện EVN bình quân: 2.159,9037 VND/kWh (chưa VAT) · Hệ số phát thải lưới điện VN 2023: 659,2 gCO₂/kWh</div>
</footer>

<div class="tooltip" id="tooltip"></div>

<script>
const DATA = __DATA_JSON__;

// Helpers (normalize color property from DimTask color_hex)
DATA.tasks.forEach(t => { t.color = t.color_hex; });
const TASK_MAP = Object.fromEntries(DATA.tasks.map(t => [t.task, t]));
const fmtNum = (n, d=0) => Number(n).toLocaleString("vi-VN", { minimumFractionDigits: d, maximumFractionDigits: d });
const fmtSci = (v) => {
  if (v === 0) return "0";
  if (v >= 0.01) return fmtNum(v, 4);
  if (v >= 0.001) return fmtNum(v, 5);
  return v.toExponential(2).replace(".", ",");
};
const median = (arr) => {
  if (!arr.length) return NaN;
  const s = [...arr].sort((a,b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m-1] + s[m]) / 2;
};
const geomean = (arr) => arr.length ? Math.pow(10, arr.reduce((a,b) => a + Math.log10(b), 0) / arr.length) : NaN;
const mean = (arr) => arr.length ? arr.reduce((a,b) => a + b, 0) / arr.length : NaN;

// Tooltip engine
const ttEl = document.getElementById("tooltip");
function showTT(ev, html) {
  ttEl.innerHTML = html;
  ttEl.style.display = "block";
  const pad = 14;
  let x = ev.clientX + pad, y = ev.clientY + pad;
  const r = ttEl.getBoundingClientRect();
  if (x + r.width > window.innerWidth - 10) x = ev.clientX - r.width - pad;
  if (y + r.height > window.innerHeight - 10) y = ev.clientY - r.height - pad;
  ttEl.style.left = x + "px";
  ttEl.style.top = y + "px";
}
function hideTT() { ttEl.style.display = "none"; }

// SVG builder helper
function svgEl(tag, attrs={}, text=null) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  if (text !== null) el.textContent = text;
  return el;
}

// Global Filter State
const state = { page: "p1", group: "ALL", task: "ALL", batch: "ALL", arch: "ALL", search: "", sortCol: "wh", sortDir: -1 };

function filteredConfigs() {
  return DATA.configs.filter(c => {
    if (state.group !== "ALL" && c.g !== state.group) return false;
    if (state.task !== "ALL" && c.t !== state.task) return false;
    if (state.batch !== "ALL" && c.b !== Number(state.batch)) return false;
    if (state.arch !== "ALL" && c.ar !== state.arch) return false;
    return true;
  });
}

// Initialize slicers
function initSlicers() {
  const slTask = document.getElementById("sl-task");
  DATA.tasks.forEach(t => {
    const opt = document.createElement("option");
    opt.value = t.task;
    opt.textContent = `${t.task} (${t.task_vi})`;
    slTask.appendChild(opt);
  });
  const slArch = document.getElementById("sl-arch");
  [...new Set(DATA.models.map(m => m.architecture))].forEach(ar => {
    const opt = document.createElement("option");
    opt.value = ar; opt.textContent = ar;
    slArch.appendChild(opt);
  });

  document.getElementById("sl-group").addEventListener("change", e => { state.group = e.target.value; renderAll(); });
  slTask.addEventListener("change", e => { state.task = e.target.value; renderAll(); });
  document.getElementById("sl-batch").addEventListener("change", e => { state.batch = e.target.value; renderAll(); });
  slArch.addEventListener("change", e => { state.arch = e.target.value; renderAll(); });
  document.getElementById("btn-reset").addEventListener("click", () => {
    state.group = state.task = state.batch = state.arch = "ALL";
    state.search = "";
    document.getElementById("sl-group").value = "ALL";
    document.getElementById("sl-task").value = "ALL";
    document.getElementById("sl-batch").value = "ALL";
    document.getElementById("sl-arch").value = "ALL";
    document.getElementById("tbl-search").value = "";
    renderAll();
  });

  // Tabs
  document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
      document.querySelectorAll(".page").forEach(p => p.classList.remove("active"));
      btn.classList.add("active");
      state.page = btn.dataset.page;
      document.getElementById(state.page).classList.add("active");
      document.getElementById("slicer-bar").style.display = state.page === "p5" ? "none" : "block";
      renderAll();
    });
  });

  // Table search & sorting
  document.getElementById("tbl-search").addEventListener("input", e => { state.search = e.target.value.toLowerCase(); renderTable(); });
  document.querySelectorAll("#cfg-table th").forEach(th => {
    th.addEventListener("click", () => {
      const col = th.dataset.col;
      if (state.sortCol === col) state.sortDir *= -1;
      else { state.sortCol = col; state.sortDir = ["ms","t","ar"].includes(col) ? 1 : -1; }
      renderTable();
    });
  });
  document.getElementById("btn-export-csv").addEventListener("click", exportFilteredCSV);
}

function toggleTaskFilter(taskName) {
  state.task = (state.task === taskName) ? "ALL" : taskName;
  document.getElementById("sl-task").value = state.task;
  renderAll();
}

// =========================================================================
// PAGE 1 RENDERING
// =========================================================================
function renderPage1(cfgs) {
  const kpiWrap = document.getElementById("p1-kpis");
  if (!cfgs.length) {
    kpiWrap.innerHTML = `<div class="kpi-card" style="grid-column:1/-1;"><div class="kpi-label">Không có cấu hình khớp bộ lọc</div><div class="kpi-sub">Bấm "Đặt lại bộ lọc" để xem toàn bộ 93 cấu hình.</div></div>`;
    ["chart-p1-task","chart-p1-cost"].forEach(id => document.getElementById(id).innerHTML = "");
    return;
  }
  const whs = cfgs.map(c => c.wh);
  const vnds = cfgs.map(c => c.vnd1m);
  const co2s = cfgs.map(c => c.co2_1m);
  const medWh = median(whs), medVnd = median(vnds), medCo2 = median(co2s);
  const spread = Math.max(...whs) / Math.min(...whs);

  // Paired batch 1 vs batch 8 inside filtered configs
  const byKey = new Map();
  cfgs.forEach(c => {
    const k = `${c.m}|${c.in}|${c.out}`;
    if (!byKey.has(k)) byKey.set(k, {});
    byKey.get(k)[c.b] = c.wh;
  });
  const b18Ratios = [];
  byKey.forEach(obj => { if (obj[1] && obj[8]) b18Ratios.push(obj[1] / obj[8]); });
  const b18Med = b18Ratios.length ? median(b18Ratios) : NaN;

  kpiWrap.innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">Trung vị điện / truy vấn</div>
      <div class="kpi-value num">${fmtSci(medWh)} Wh</div>
      <div class="kpi-sub num">Khoảng: ${fmtSci(Math.min(...whs))} – ${fmtSci(Math.max(...whs))} Wh</div>
    </div>
    <div class="kpi-card accent">
      <div class="kpi-label">Chi phí điện / 1 triệu truy vấn</div>
      <div class="kpi-value num">${fmtNum(medVnd, 0)} VND</div>
      <div class="kpi-sub num">Min ${fmtNum(Math.min(...vnds), 0)} · Max ${fmtNum(Math.max(...vnds), 0)} VND</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Phát thải / 1 triệu truy vấn</div>
      <div class="kpi-value num">${fmtNum(medCo2, 2)} kg CO₂</div>
      <div class="kpi-sub num">Lưới điện VN 2023 (659,2 g/kWh)</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Biên độ Đắt nhất / Rẻ nhất</div>
      <div class="kpi-value num">${fmtNum(spread, 0)}×</div>
      <div class="kpi-sub num">Trên ${cfgs.length} cấu hình đang lọc</div>
    </div>
    <div class="kpi-card good">
      <div class="kpi-label">Hiệu quả gộp Batch 1 → 8</div>
      <div class="kpi-value num">${isNaN(b18Med) ? "–" : `<span class="badge-good">▼ ${fmtNum(b18Med, 2)}×</span>`}</div>
      <div class="kpi-sub">${b18Ratios.length ? `Trung vị trên ${b18Ratios.length} cặp cùng mô hình` : "Chọn cả Batch 1 & 8 để so"}</div>
    </div>
  `;

  // Chart 1A: Task Horizontal Log Bar + Min-Max Range
  const box = document.getElementById("chart-p1-task");
  box.innerHTML = "";
  const W = 680, H = 235, mL = 152, mR = 82, mT = 10, mB = 34;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
  const rows = DATA.tasks.map(t => {
    const arr = cfgs.filter(c => c.t === t.task).map(c => c.wh);
    return { ...t, n: arr.length, med: median(arr), min: Math.min(...arr), max: Math.max(...arr) };
  }).filter(r => r.n > 0).sort((a,b) => b.med - a.med);

  const minLog = -5, maxLog = -1;
  const xScale = v => mL + ((Math.log10(v) - minLog) / (maxLog - minLog)) * (W - mL - mR);
  // Grid
  for (let p = -5; p <= -1; p++) {
    const x = xScale(Math.pow(10, p));
    svg.appendChild(svgEl("line", { x1: x, x2: x, y1: mT, y2: H - mB, stroke: "#E2E8F0", "stroke-width": 1 }));
    svg.appendChild(svgEl("text", { x, y: H - mB + 16, "text-anchor": "middle", fill: "#64748B", "font-size": 10.5 }, `10^${p}`));
  }
  svg.appendChild(svgEl("text", { x: (mL + W - mR) / 2, y: H - 4, "text-anchor": "middle", fill: "#64748B", "font-size": 10.5 }, "Wh / truy vấn (thang log10)"));

  const rowH = (H - mT - mB) / Math.max(rows.length, 1);
  rows.forEach((r, i) => {
    const cy = mT + i * rowH + rowH / 2;
    const x0 = xScale(1e-5), xm = xScale(r.med), xlo = xScale(r.min), xhi = xScale(r.max);
    const g = svgEl("g", { style: "cursor:pointer;" });
    g.appendChild(svgEl("rect", { x: mL, y: cy - 11, width: Math.max(2, xm - mL), height: 22, rx: 3, fill: r.color, opacity: 0.25 }));
    g.appendChild(svgEl("line", { x1: xlo, x2: xhi, y1: cy, y2: cy, stroke: r.color, "stroke-width": 2.5, opacity: 0.85 }));
    g.appendChild(svgEl("circle", { cx: xm, cy, r: 5.5, fill: r.color, stroke: "#1E293B", "stroke-width": 1.2 }));
    g.appendChild(svgEl("text", { x: mL - 8, y: cy + 4, "text-anchor": "end", fill: "#1E293B", "font-size": 11.5, "font-weight": 600 }, r.task));
    g.appendChild(svgEl("text", { x: xhi + 7, y: cy + 4, fill: "#334155", "font-size": 11, "font-weight": 600 }, `${fmtSci(r.med)} Wh`));
    g.addEventListener("mousemove", ev => showTT(ev, `<strong>${r.task}</strong> (${r.task_vi})<br>Nhóm: ${r.group} · ${r.n} cấu hình<br>Trung vị: <strong>${fmtSci(r.med)} Wh/truy vấn</strong><br>Min–Max: ${fmtSci(r.min)} – ${fmtSci(r.max)} Wh<br><span class="tt-muted">Bấm để lọc theo task này</span>`));
    g.addEventListener("mouseleave", hideTT);
    g.addEventListener("click", () => toggleTaskFilter(r.task));
    svg.appendChild(g);
  });
  box.appendChild(svg);

  // Chart 1B: Power Share Stacked Bar (always 5 tasks for clarity, highlights filtered)
  const shareBox = document.getElementById("chart-p1-share");
  shareBox.innerHTML = "";
  const Ws = 500, Hs = 205, sL = 136, sR = 16, sT = 8, sB = 26;
  const sSvg = svgEl("svg", { viewBox: `0 0 ${Ws} ${Hs}` });
  const bw = Ws - sL - sR;
  const shH = (Hs - sT - sB) / DATA.power_share.length;
  DATA.power_share.forEach((ps, i) => {
    const cy = sT + i * shH + shH / 2;
    const isDim = state.task !== "ALL" && state.task !== ps.task;
    const g = svgEl("g", { opacity: isDim ? 0.32 : 1 });
    let cur = sL;
    [
      { val: ps.gpu, col: "#1F3A5F", lab: "GPU" },
      { val: ps.ram, col: "#2E86AB", lab: "RAM" },
      { val: ps.cpu, col: "#94A3B8", lab: "CPU" },
    ].forEach(seg => {
      const w = (seg.val / 100) * bw;
      g.appendChild(svgEl("rect", { x: cur, y: cy - 10, width: Math.max(1, w), height: 20, fill: seg.col }));
      if (seg.val >= 15) {
        g.appendChild(svgEl("text", { x: cur + w / 2, y: cy + 4, "text-anchor": "middle", fill: "#FFFFFF", "font-size": 10, "font-weight": 600 }, `${fmtNum(seg.val, 1)}%`));
      }
      cur += w;
    });
    g.appendChild(svgEl("text", { x: sL - 8, y: cy + 4, "text-anchor": "end", fill: "#1E293B", "font-size": 11, "font-weight": 600 }, ps.task));
    g.addEventListener("mousemove", ev => showTT(ev, `<strong>${ps.task}</strong><br>GPU: <strong>${fmtNum(ps.gpu, 1)}%</strong> · RAM: <strong>${fmtNum(ps.ram, 1)}%</strong> · CPU: ${fmtNum(ps.cpu, 1)}%`));
    g.addEventListener("mouseleave", hideTT);
    sSvg.appendChild(g);
  });
  [0, 25, 50, 75, 100].forEach(v => {
    const x = sL + (v / 100) * bw;
    sSvg.appendChild(svgEl("text", { x, y: Hs - 6, "text-anchor": "middle", fill: "#64748B", "font-size": 10 }, `${v}%`));
  });
  shareBox.appendChild(sSvg);

  // Chart 1C: Cost VND per 1M queries dot/strip plot
  const costBox = document.getElementById("chart-p1-cost");
  costBox.innerHTML = "";
  const Wc = 680, Hc = 235, cL = 152, cR = 92, cT = 10, cB = 34;
  const cSvg = svgEl("svg", { viewBox: `0 0 ${Wc} ${Hc}` });
  const cMin = Math.log10(40), cMax = Math.log10(150000);
  const cxScale = v => cL + ((Math.log10(Math.max(v, 40)) - cMin) / (cMax - cMin)) * (Wc - cL - cR);
  [100, 1000, 10000, 100000].forEach(v => {
    const x = cxScale(v);
    cSvg.appendChild(svgEl("line", { x1: x, x2: x, y1: cT, y2: Hc - cB, stroke: "#E2E8F0" }));
    cSvg.appendChild(svgEl("text", { x, y: Hc - cB + 16, "text-anchor": "middle", fill: "#64748B", "font-size": 10.5 }, fmtNum(v, 0)));
  });
  cSvg.appendChild(svgEl("text", { x: (cL + Wc - cR) / 2, y: Hc - 4, "text-anchor": "middle", fill: "#64748B", "font-size": 10.5 }, "VND / 1 triệu truy vấn (thang log)"));

  const cRows = rows;
  const crH = (Hc - cT - cB) / Math.max(cRows.length, 1);
  cRows.forEach((r, i) => {
    const cy = cT + i * crH + crH / 2;
    const pts = cfgs.filter(c => c.t === r.task);
    const medV = median(pts.map(p => p.vnd1m));
    const minV = Math.min(...pts.map(p => p.vnd1m)), maxV = Math.max(...pts.map(p => p.vnd1m));
    cSvg.appendChild(svgEl("line", { x1: cxScale(minV), x2: cxScale(maxV), y1: cy, y2: cy, stroke: r.color, "stroke-width": 2, opacity: 0.35 }));
    pts.forEach(p => {
      const dot = svgEl("circle", { cx: cxScale(p.vnd1m), cy, r: 3.3, fill: r.color, opacity: 0.65 });
      dot.addEventListener("mousemove", ev => showTT(ev, `<strong>${p.ms}</strong> (${p.t})<br>Batch ${p.b} · In ${p.in} · Out ${p.out}<br>Chi phí: <strong>${fmtNum(p.vnd1m, 0)} VND / 1M</strong><br>CO₂: ${fmtNum(p.co2_1m, 2)} kg / 1M`));
      dot.addEventListener("mouseleave", hideTT);
      cSvg.appendChild(dot);
    });
    const mDot = svgEl("circle", { cx: cxScale(medV), cy, r: 5.5, fill: r.color, stroke: "#1E293B", "stroke-width": 1.4 });
    mDot.addEventListener("mousemove", ev => showTT(ev, `<strong>Trung vị ${r.task}</strong><br><strong>${fmtNum(medV, 0)} VND / 1M truy vấn</strong><br>Khoảng: ${fmtNum(minV, 0)} – ${fmtNum(maxV, 0)} VND`));
    mDot.addEventListener("mouseleave", hideTT);
    cSvg.appendChild(mDot);
    cSvg.appendChild(svgEl("text", { x: cL - 8, y: cy + 4, "text-anchor": "end", fill: "#1E293B", "font-size": 11.5, "font-weight": 600 }, r.task));
    cSvg.appendChild(svgEl("text", { x: cxScale(maxV) + 7, y: cy + 4, fill: "#334155", "font-size": 10.5, "font-weight": 600 }, `${fmtNum(medV, 0)} đ`));
  });
  costBox.appendChild(cSvg);
}

// =========================================================================
// PAGE 2 RENDERING
// =========================================================================
function renderPage2(cfgs) {
  // 2A: Batch effect by task (log y, discrete x = 1, 8, 32)
  const bBox = document.getElementById("chart-p2-batch");
  bBox.innerHTML = "";
  const W = 580, H = 260, mL = 62, mR = 24, mT = 16, mB = 38;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
  const xPos = { 1: mL + 40, 8: mL + (W - mL - mR) * 0.52, 32: W - mR - 40 };
  const yMin = -4.6, yMax = -1.6;
  const yS = v => mT + (1 - (Math.log10(v) - yMin) / (yMax - yMin)) * (H - mT - mB);
  [-4, -3, -2].forEach(p => {
    const y = yS(Math.pow(10, p));
    svg.appendChild(svgEl("line", { x1: mL, x2: W - mR, y1: y, y2: y, stroke: "#E2E8F0" }));
    svg.appendChild(svgEl("text", { x: mL - 8, y: y + 4, "text-anchor": "end", fill: "#64748B", "font-size": 10.5 }, `10^${p}`));
  });
  [1, 8, 32].forEach(b => {
    svg.appendChild(svgEl("line", { x1: xPos[b], x2: xPos[b], y1: mT, y2: H - mB, stroke: "#F1F5F9" }));
    svg.appendChild(svgEl("text", { x: xPos[b], y: H - mB + 18, "text-anchor": "middle", fill: "#334155", "font-size": 11.5, "font-weight": 600 }, `Batch ${b}`));
  });
  svg.appendChild(svgEl("text", { x: 14, y: (H - mB + mT) / 2, transform: `rotate(-90 14 ${(H - mB + mT) / 2})`, "text-anchor": "middle", fill: "#64748B", "font-size": 10.5 }, "Wh / truy vấn (TB nhân, log)"));

  const leg = document.getElementById("legend-p2-batch");
  leg.innerHTML = "";
  DATA.tasks.forEach(t => {
    const pts = [1, 8, 32].map(b => {
      const arr = cfgs.filter(c => c.t === t.task && c.b === b).map(c => c.wh);
      return arr.length ? { b, v: geomean(arr), n: arr.length } : null;
    }).filter(Boolean);
    if (!pts.length) return;
    const isTC = t.task === "text classification";
    if (pts.length > 1) {
      const dPath = pts.map((p, idx) => `${idx ? "L" : "M"} ${xPos[p.b]} ${yS(p.v)}`).join(" ");
      svg.appendChild(svgEl("path", { d: dPath, fill: "none", stroke: t.color, "stroke-width": 2.4, "stroke-dasharray": isTC ? "6,4" : "none" }));
    }
    pts.forEach(p => {
      const c = svgEl("circle", { cx: xPos[p.b], cy: yS(p.v), r: 5, fill: t.color, stroke: "#FFFFFF", "stroke-width": 1.5, style: "cursor:pointer;" });
      c.addEventListener("mousemove", ev => showTT(ev, `<strong>${t.task}</strong> · Batch ${p.b}<br>TB nhân: <strong>${fmtSci(p.v)} Wh/truy vấn</strong><br>(${p.n} cấu hình)`));
      c.addEventListener("mouseleave", hideTT);
      svg.appendChild(c);
    });
    leg.innerHTML += `<span class="legend-item" onclick="toggleTaskFilter('${t.task}')"><span class="legend-swatch" style="background:${t.color}"></span>${t.task}${isTC ? " (nét đứt)" : ""}</span>`;
  });
  bBox.appendChild(svg);

  // 2B: Output length effect (generative tasks)
  const oBox = document.getElementById("chart-p2-output");
  oBox.innerHTML = "";
  const oSvg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
  const oxPos = { 20: mL + 45, 50: mL + (W - mL - mR) * 0.5, 100: W - mR - 45 };
  const oyMin = -3.4, oyMax = -1.6;
  const oyS = v => mT + (1 - (Math.log10(v) - oyMin) / (oyMax - oyMin)) * (H - mT - mB);
  [-3, -2].forEach(p => {
    const y = oyS(Math.pow(10, p));
    oSvg.appendChild(svgEl("line", { x1: mL, x2: W - mR, y1: y, y2: y, stroke: "#E2E8F0" }));
    oSvg.appendChild(svgEl("text", { x: mL - 8, y: y + 4, "text-anchor": "end", fill: "#64748B", "font-size": 10.5 }, `10^${p}`));
  });
  [20, 50, 100].forEach(o => {
    oSvg.appendChild(svgEl("line", { x1: oxPos[o], x2: oxPos[o], y1: mT, y2: H - mB, stroke: "#F1F5F9" }));
    oSvg.appendChild(svgEl("text", { x: oxPos[o], y: H - mB + 18, "text-anchor": "middle", fill: "#334155", "font-size": 11.5, "font-weight": 600 }, `${o} token`));
  });
  ["text generation", "summarization"].forEach(tk => {
    const col = TASK_MAP[tk].color;
    [1, 8].forEach(b => {
      const pts = [20, 50, 100].map(o => {
        const arr = cfgs.filter(c => c.t === tk && c.b === b && c.out === o).map(c => c.wh);
        return arr.length ? { o, v: geomean(arr), n: arr.length } : null;
      }).filter(Boolean);
      if (!pts.length) return;
      if (pts.length > 1) {
        const dp = pts.map((p, i) => `${i ? "L" : "M"} ${oxPos[p.o]} ${oyS(p.v)}`).join(" ");
        oSvg.appendChild(svgEl("path", { d: dp, fill: "none", stroke: col, "stroke-width": 2.4, "stroke-dasharray": b === 8 ? "6,4" : "none" }));
      }
      pts.forEach(p => {
        const c = svgEl("circle", { cx: oxPos[p.o], cy: oyS(p.v), r: 5, fill: col, stroke: "#FFFFFF", "stroke-width": 1.5 });
        c.addEventListener("mousemove", ev => showTT(ev, `<strong>${tk}</strong> · Batch ${b} · Output ${p.o}<br>TB nhân: <strong>${fmtSci(p.v)} Wh/truy vấn</strong>`));
        c.addEventListener("mouseleave", hideTT);
        oSvg.appendChild(c);
      });
    });
  });
  oBox.appendChild(oSvg);

  // 2C: Paired Factor Effects Horizontal Bar
  const pBox = document.getElementById("chart-p2-pairs");
  pBox.innerHTML = "";
  const Wp = 580, Hp = 250, pL = 205, pR = 64, pT = 10, pB = 30;
  const pSvg = svgEl("svg", { viewBox: `0 0 ${Wp} ${Hp}` });
  const maxR = 7.0;
  const pxS = v => pL + (v / maxR) * (Wp - pL - pR);
  [1, 2, 4, 6].forEach(v => {
    const x = pxS(v);
    pSvg.appendChild(svgEl("line", { x1: x, x2: x, y1: pT, y2: Hp - pB, stroke: v === 1 ? "#94A3B8" : "#E2E8F0", "stroke-dasharray": v === 1 ? "3,3" : "none" }));
    pSvg.appendChild(svgEl("text", { x, y: Hp - pB + 16, "text-anchor": "middle", fill: "#64748B", "font-size": 10.5 }, `${v}×`));
  });
  const prH = (Hp - pT - pB) / DATA.paired_effects.length;
  DATA.paired_effects.forEach((ef, i) => {
    const cy = pT + i * prH + prH / 2;
    const col = ef.dir === "down" ? "#2E7D32" : "#1F3A5F";
    const g = svgEl("g");
    g.appendChild(svgEl("rect", { x: pL, y: cy - 9, width: Math.max(2, pxS(ef.median) - pL), height: 18, rx: 3, fill: col, opacity: 0.85 }));
    g.appendChild(svgEl("text", { x: pL - 8, y: cy + 4, "text-anchor": "end", fill: "#1E293B", "font-size": 11, "font-weight": 600 }, ef.label));
    g.appendChild(svgEl("text", { x: pxS(ef.median) + 6, y: cy + 4, fill: col, "font-size": 11, "font-weight": 700 }, `${ef.dir === "down" ? "▼" : "▲"} ${fmtNum(ef.median, 2)}×`));
    g.addEventListener("mousemove", ev => showTT(ev, `<strong>${ef.label}</strong><br>Trung vị tỉ số: <strong>${fmtNum(ef.median, 2)}×</strong> (${ef.dir === "down" ? "giảm điện" : "tăng điện"})<br>Số cặp đối chứng: ${ef.n} cặp`));
    g.addEventListener("mouseleave", hideTT);
    pSvg.appendChild(g);
  });
  pBox.appendChild(pSvg);

  // 2D: Params vs Wh (base config: batch 1, in 0/32, out 0/20)
  const mBox = document.getElementById("chart-p2-params");
  mBox.innerHTML = "";
  const mSvg = svgEl("svg", { viewBox: `0 0 ${W} ${Hp}` });
  const base = DATA.configs.filter(c => c.b === 1 && (c.in === 0 || c.in === 32) && (c.out === 0 || c.out === 20));
  const mxMin = Math.log10(8), mxMax = Math.log10(450);
  const myMin = -4.3, myMax = -1.8;
  const mxS = v => mL + ((Math.log10(v) - mxMin) / (mxMax - mxMin)) * (W - mL - mR);
  const myS = v => pT + (1 - (Math.log10(v) - myMin) / (myMax - myMin)) * (Hp - pT - 34);
  [10, 30, 100, 300].forEach(p => {
    const x = mxS(p);
    mSvg.appendChild(svgEl("line", { x1: x, x2: x, y1: pT, y2: Hp - 34, stroke: "#E2E8F0" }));
    mSvg.appendChild(svgEl("text", { x, y: Hp - 18, "text-anchor": "middle", fill: "#64748B", "font-size": 10.5 }, `${p}M`));
  });
  [-4, -3, -2].forEach(p => {
    const y = myS(Math.pow(10, p));
    mSvg.appendChild(svgEl("line", { x1: mL, x2: W - mR, y1: y, y2: y, stroke: "#E2E8F0" }));
    mSvg.appendChild(svgEl("text", { x: mL - 8, y: y + 4, "text-anchor": "end", fill: "#64748B", "font-size": 10.5 }, `10^${p}`));
  });
  mSvg.appendChild(svgEl("text", { x: (mL + W - mR) / 2, y: Hp - 3, "text-anchor": "middle", fill: "#64748B", "font-size": 10.5 }, "Số tham số (triệu, thang log)"));

  DATA.tasks.forEach(t => {
    const pts = base.filter(c => c.t === t.task).sort((a,b) => a.p - b.p);
    if (!pts.length) return;
    const isDim = state.task !== "ALL" && state.task !== t.task;
    const g = svgEl("g", { opacity: isDim ? 0.25 : 1 });
    if (pts.length > 1) {
      g.appendChild(svgEl("path", { d: pts.map((p,i) => `${i?"L":"M"} ${mxS(p.p)} ${myS(p.wh)}`).join(" "), fill: "none", stroke: t.color, "stroke-width": 2 }));
    }
    pts.forEach(p => {
      const dot = svgEl("circle", { cx: mxS(p.p), cy: myS(p.wh), r: 5, fill: t.color, stroke: "#FFFFFF", "stroke-width": 1.3 });
      dot.addEventListener("mousemove", ev => showTT(ev, `<strong>${p.ms}</strong> (${p.t})<br>Tham số: <strong>${fmtNum(p.p, 1)}M</strong> · Kiến trúc: ${p.ar}<br>Wh/truy vấn: <strong>${fmtSci(p.wh)}</strong><br>GPU NVML: ${fmtNum(p.pw_nv, 1)} W`));
      dot.addEventListener("mouseleave", hideTT);
      g.appendChild(dot);
      if (["T5-small", "DistilBART-CNN", "GPT-2 Medium", "ResNet-18", "ViT-base-224"].includes(p.ms)) {
        g.appendChild(svgEl("text", { x: mxS(p.p) + (p.ms === "GPT-2 Medium" ? -8 : 7), y: myS(p.wh) + (p.ms === "T5-small" ? -7 : 4), "text-anchor": p.ms === "GPT-2 Medium" ? "end" : "start", fill: "#334155", "font-size": 9.8, "font-weight": 600 }, p.ms));
      }
    });
    mSvg.appendChild(g);
  });
  mBox.appendChild(mSvg);
}

// =========================================================================
// PAGE 3 RENDERING
// =========================================================================
function renderPage3() {
  // 3A: Dumbbell chart vs Luccioni
  const lBox = document.getElementById("chart-p3-luccioni");
  lBox.innerHTML = "";
  const W = 580, H = 245, mL = 148, mR = 66, mT = 14, mB = 34;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
  const rows = DATA.tasks.map(t => {
    const arr = DATA.configs.filter(c => c.t === t.task).map(c => c.wh);
    return { ...t, ours: mean(arr), med: median(arr), luc: t.luccioni_kwh_per_1000q, ratio: t.luccioni_kwh_per_1000q / mean(arr) };
  }).sort((a,b) => b.ours - a.ours);

  const xMin = -4.2, xMax = -1.0;
  const xS = v => mL + ((Math.log10(v) - xMin) / (xMax - xMin)) * (W - mL - mR);
  [-4, -3, -2, -1].forEach(p => {
    const x = xS(Math.pow(10, p));
    svg.appendChild(svgEl("line", { x1: x, x2: x, y1: mT, y2: H - mB, stroke: "#E2E8F0" }));
    svg.appendChild(svgEl("text", { x, y: H - mB + 16, "text-anchor": "middle", fill: "#64748B", "font-size": 10.5 }, `10^${p}`));
  });
  svg.appendChild(svgEl("text", { x: (mL + W - mR) / 2, y: H - 4, "text-anchor": "middle", fill: "#64748B", "font-size": 10.5 }, "kWh / 1.000 truy vấn (thang log)"));

  const rH = (H - mT - mB) / rows.length;
  rows.forEach((r, i) => {
    const cy = mT + i * rH + rH / 2;
    const xa = xS(r.ours), xb = xS(r.luc);
    const g = svgEl("g");
    g.appendChild(svgEl("line", { x1: xa, x2: xb, y1: cy, y2: cy, stroke: "#CBD5E1", "stroke-width": 4, "stroke-linecap": "round" }));
    g.appendChild(svgEl("circle", { cx: xa, cy, r: 6, fill: r.color }));
    g.appendChild(svgEl("circle", { cx: xb, cy, r: 6, fill: "#FFFFFF", stroke: r.color, "stroke-width": 2.2 }));
    g.appendChild(svgEl("text", { x: mL - 8, y: cy + 4, "text-anchor": "end", fill: "#1E293B", "font-size": 11.5, "font-weight": 600 }, r.task));
    g.appendChild(svgEl("text", { x: xb + 10, y: cy + 4, fill: "#475569", "font-size": 11, "font-weight": 700 }, `${fmtNum(r.ratio, 0)}×`));
    g.addEventListener("mousemove", ev => showTT(ev, `<strong>${r.task}</strong><br>Nhóm đo (T4, mean): <strong>${fmtSci(r.ours)} kWh/1.000q</strong><br>Luccioni (A100, Bảng 2): <strong>${fmtNum(r.luc, 3)} ± ${fmtNum(r.luccioni_std, 3)}</strong><br>Tỉ số Luccioni/nhóm: <strong>${fmtNum(r.ratio, 1)}×</strong>`));
    g.addEventListener("mouseleave", hideTT);
    svg.appendChild(g);
  });
  lBox.appendChild(svg);

  // 3B: CodeCarbon / NVML vs GPU NVML Power (93 configs)
  const nBox = document.getElementById("chart-p3-ccnvml");
  nBox.innerHTML = "";
  const nSvg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
  const nL = 56, nR = 24;
  const nxS = p => nL + ((p - 30) / (74 - 30)) * (W - nL - nR);
  const nyS = r => mT + (1 - (r - 1.08) / (1.34 - 1.08)) * (H - mT - mB);
  [35, 45, 55, 65, 70].forEach(p => {
    const x = nxS(p);
    nSvg.appendChild(svgEl("line", { x1: x, x2: x, y1: mT, y2: H - mB, stroke: p === 70 ? "#EF4444" : "#E2E8F0", "stroke-dasharray": p === 70 ? "4,3" : "none" }));
    nSvg.appendChild(svgEl("text", { x, y: H - mB + 16, "text-anchor": "middle", fill: p === 70 ? "#C62828" : "#64748B", "font-size": 10.5, "font-weight": p === 70 ? 700 : 400 }, p === 70 ? "70W TDP" : `${p}W`));
  });
  [1.10, 1.15, 1.20, 1.25, 1.30].forEach(v => {
    const y = nyS(v);
    nSvg.appendChild(svgEl("line", { x1: nL, x2: W - nR, y1: y, y2: y, stroke: "#E2E8F0" }));
    nSvg.appendChild(svgEl("text", { x: nL - 7, y: y + 4, "text-anchor": "end", fill: "#64748B", "font-size": 10.5 }, fmtNum(v, 2)));
  });
  // Theoretical curve 1 + offset / P_nvml
  const off = DATA.constants.cc_nvml_offset_w;
  const curvePts = [];
  for (let p = 34; p <= 69; p += 1) curvePts.push(`${p === 34 ? "M" : "L"} ${nxS(p)} ${nyS(1 + off / p)}`);
  nSvg.appendChild(svgEl("path", { d: curvePts.join(" "), fill: "none", stroke: "#1F3A5F", "stroke-width": 1.8, "stroke-dasharray": "5,4" }));
  nSvg.appendChild(svgEl("text", { x: nxS(44), y: nyS(1 + off / 44) - 8, fill: "#1F3A5F", "font-size": 10.5, "font-weight": 700 }, `1 + ${fmtNum(off, 1)}W / P_NVML`));

  DATA.configs.forEach(c => {
    const dot = svgEl("circle", { cx: nxS(c.pw_nv), cy: nyS(c.cc_nv), r: 3.8, fill: TASK_MAP[c.t].color, opacity: 0.8 });
    dot.addEventListener("mousemove", ev => showTT(ev, `<strong>${c.ms}</strong> (B${c.b}, In${c.in}, Out${c.out})<br>NVML GPU: <strong>${fmtNum(c.pw_nv, 1)} W</strong> · CodeCarbon GPU: <strong>${fmtNum(c.pw_cc, 1)} W</strong><br>Chênh lệch: <strong>+${fmtNum(c.pw_cc - c.pw_nv, 1)} W</strong> (tỉ số ${fmtNum(c.cc_nv, 3)}×)`));
    dot.addEventListener("mouseleave", hideTT);
    nSvg.appendChild(dot);
  });
  nSvg.appendChild(svgEl("text", { x: (nL + W - nR) / 2, y: H - 4, "text-anchor": "middle", fill: "#64748B", "font-size": 10.5 }, "Công suất GPU đo trực tiếp bằng NVML (W)"));
  nBox.appendChild(nSvg);

  // 3C: ML Model Comparison (A, B cân bằng, B Macro 12M, C)
  const mBox = document.getElementById("chart-p3-models");
  mBox.innerHTML = "";
  const mSvg = svgEl("svg", { viewBox: `0 0 ${W} 245` });
  const bModels = DATA.model_bench.filter(m => !m.name.startsWith("Dummy"));
  const bL = 178, bR = 46, bT = 10, bB = 30;
  const maxE = 160;
  const bxS = v => bL + (Math.min(v, maxE) / maxE) * (W - bL - bR);
  [0, 25, 50, 100, 150].forEach(v => {
    const x = bxS(v);
    mSvg.appendChild(svgEl("line", { x1: x, x2: x, y1: bT, y2: 245 - bB, stroke: "#E2E8F0" }));
    mSvg.appendChild(svgEl("text", { x, y: 245 - bB + 16, "text-anchor": "middle", fill: "#64748B", "font-size": 10.5 }, `${v}%`));
  });
  const grpH = (245 - bT - bB) / bModels.length;
  bModels.forEach((mb, i) => {
    const y0 = bT + i * grpH + 6;
    const shortName = mb.name.replace(" (baseline)", "").replace(" (mô hình chính)", " ★").replace(" (đối chứng)", "");
    mSvg.appendChild(svgEl("text", { x: bL - 8, y: y0 + 21, "text-anchor": "end", fill: "#1E293B", "font-size": 11, "font-weight": mb.name.includes("bậc 2") ? 700 : 600 }, shortName));
    const bars = [
      { v: mb.A_med, col: "#2E86AB", lbl: "Cách A" },
      { v: mb.B_med, col: "#1F3A5F", lbl: "Cách B cân bằng 12 MH" },
      { v: mb.B_mac12, col: "#F18F01", lbl: "Cách B Macro 12 MH" },
      { v: mb.C_med, col: "#94A3B8", lbl: "Cách C (không đo)" },
    ];
    bars.forEach((bar, j) => {
      const y = y0 + j * 9.5;
      const rect = svgEl("rect", { x: bL, y, width: Math.max(2, bxS(bar.v) - bL), height: 7.5, rx: 2, fill: bar.col });
      rect.addEventListener("mousemove", ev => showTT(ev, `<strong>${mb.name}</strong><br>${bar.lbl}: sai trung vị <strong>${fmtNum(bar.v, 1)}%</strong><br>R²: A=${fmtNum(mb.A_R2,3)} · B=${fmtNum(mb.B_R2,3)} · C=${fmtNum(mb.C_R2,3)}`));
      rect.addEventListener("mouseleave", hideTT);
      mSvg.appendChild(rect);
      if (j === 1 || mb.name.includes("bậc 2")) {
        mSvg.appendChild(svgEl("text", { x: bxS(bar.v) + 4, y: y + 6.5, fill: "#334155", "font-size": 9.3, "font-weight": j === 1 ? 700 : 500 }, `${fmtNum(bar.v, 1)}%`));
      }
    });
  });
  mBox.appendChild(mSvg);

  // 3D: Quality Notes
  const qBox = document.getElementById("p3-quality-notes");
  const c = DATA.constants;
  qBox.innerHTML = `
    <div class="kr-item good">
      <div class="kr-title">Độ lặp lại rất cao (CV trung vị ${fmtNum(c.cv_median_pct, 2)}%)</div>
      <div class="kr-desc">1.019 / 1.023 lần đo vượt qua ngưỡng lọc ±10% quanh median cấu hình (chỉ loại 4 ngoại lệ, giữ đủ 93/93 cấu hình).</div>
    </div>
    <div class="kr-item">
      <div class="kr-title">Hai dụng cụ độc lập khớp thứ tự hoàn hảo (r = ${fmtNum(c.cc_nvml_r, 4)})</div>
      <div class="kr-desc">CodeCarbon GPU cao hơn NVML một độ lệch cộng đều ~+${fmtNum(c.cc_nvml_offset_w, 1)} W (${fmtNum(c.cc_over_tdp_pct, 1)}% dòng vượt TDP 70 W của T4), cần nêu rõ trong báo cáo.</div>
    </div>
    <div class="kr-item accent">
      <div class="kr-title">Phạm vi áp dụng của dữ liệu & mô hình</div>
      <div class="kr-desc">Đo ở độ chính xác FP32 trên 1 GPU Tesla T4, 12 mô hình nhỏ (11,7–354,8M tham số), chưa tính PUE trung tâm dữ liệu (1,2–1,6×) và chưa bao gồm image generation.</div>
    </div>
  `;
}

// =========================================================================
// PAGE 4 RENDERING (12 MODELS + 93 CONFIGS TABLE)
// =========================================================================
function renderPage4(cfgs) {
  const mBox = document.getElementById("chart-p4-models");
  mBox.innerHTML = "";
  const groups = {};
  cfgs.forEach(c => {
    if (!groups[c.m]) groups[c.m] = { ms: c.ms, t: c.t, ar: c.ar, p: c.p, whs: [], vnds: [] };
    groups[c.m].whs.push(c.wh);
    groups[c.m].vnds.push(c.vnd1m);
  });
  const rows = Object.values(groups).map(g => ({
    ...g, med: median(g.whs), min: Math.min(...g.whs), max: Math.max(...g.whs), medVnd: median(g.vnds), n: g.whs.length
  })).sort((a,b) => b.med - a.med);

  if (!rows.length) {
    mBox.innerHTML = `<div style="color:#64748B;font-size:12.5px;padding:12px 0;">Không có mô hình nào khớp bộ lọc.</div>`;
  } else {
    const W = 1200, H = Math.max(120, rows.length * 25 + 42), mL = 170, mR = 165, mT = 8, mB = 30;
    const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
    const xMin = -5, xMax = -1.2;
    const xS = v => mL + ((Math.log10(v) - xMin) / (xMax - xMin)) * (W - mL - mR);
    [-5, -4, -3, -2].forEach(p => {
      const x = xS(Math.pow(10, p));
      svg.appendChild(svgEl("line", { x1: x, x2: x, y1: mT, y2: H - mB, stroke: "#E2E8F0" }));
      svg.appendChild(svgEl("text", { x, y: H - mB + 15, "text-anchor": "middle", fill: "#64748B", "font-size": 10.5 }, `10^${p} Wh`));
    });
    const rH = (H - mT - mB) / rows.length;
    rows.forEach((r, i) => {
      const cy = mT + i * rH + rH / 2;
      const col = TASK_MAP[r.t].color;
      const xm = xS(r.med), xlo = xS(r.min), xhi = xS(r.max);
      const g = svgEl("g");
      g.appendChild(svgEl("rect", { x: mL, y: cy - 8, width: Math.max(2, xm - mL), height: 16, rx: 3, fill: col, opacity: 0.25 }));
      g.appendChild(svgEl("line", { x1: xlo, x2: xhi, y1: cy, y2: cy, stroke: col, "stroke-width": 2.4 }));
      g.appendChild(svgEl("circle", { cx: xm, cy, r: 4.8, fill: col, stroke: "#1E293B", "stroke-width": 1.1 }));
      g.appendChild(svgEl("text", { x: mL - 8, y: cy + 4, "text-anchor": "end", fill: "#1E293B", "font-size": 11.5, "font-weight": 600 }, `${r.ms} (${fmtNum(r.p, 0)}M)`));
      g.appendChild(svgEl("text", { x: xhi + 8, y: cy + 4, fill: "#334155", "font-size": 10.8, "font-weight": 600 }, `${fmtSci(r.med)} Wh · ${fmtNum(r.medVnd, 0)} đ/1M`));
      g.addEventListener("mousemove", ev => showTT(ev, `<strong>${r.ms}</strong> · ${r.ar}<br>Task: ${r.t} · Tham số: ${fmtNum(r.p, 2)}M<br>Trung vị: <strong>${fmtSci(r.med)} Wh</strong> (${fmtNum(r.medVnd, 0)} VND/1M)<br>Số cấu hình đang lọc: ${r.n}`));
      g.addEventListener("mouseleave", hideTT);
      svg.appendChild(g);
    });
    mBox.appendChild(svg);
  }
  renderTable();
}

function renderTable() {
  let rows = filteredConfigs();
  if (state.search) {
    rows = rows.filter(c => `${c.ms} ${c.m} ${c.t} ${c.ar} batch ${c.b}`.toLowerCase().includes(state.search));
  }
  const col = state.sortCol, dir = state.sortDir;
  rows.sort((a, b) => {
    const va = a[col], vb = b[col];
    return typeof va === "string" ? va.localeCompare(vb) * dir : (va - vb) * dir;
  });
  const maxLog = Math.log10(0.043), minLog = Math.log10(0.000025);
  const tbody = document.getElementById("cfg-tbody");
  tbody.innerHTML = rows.map(c => {
    const colHex = TASK_MAP[c.t].color;
    const pct = Math.max(4, Math.min(100, ((Math.log10(c.wh) - minLog) / (maxLog - minLog)) * 100));
    const cvCls = c.cv <= 2 ? "badge-good" : (c.cv <= 3.5 ? "badge-warn" : "badge-bad");
    return `<tr>
      <td><strong>${c.ms}</strong></td>
      <td><span class="task-pill"><span class="dot" style="background:${colHex}"></span>${c.t}</span></td>
      <td style="color:#64748B;">${c.ar}</td>
      <td class="num-col num">${fmtNum(c.p, 1)}</td>
      <td class="num-col num">${c.b}</td>
      <td class="num-col num">${c.in || "–"}</td>
      <td class="num-col num">${c.out || "–"}</td>
      <td class="num-col num"><div class="bar-cell"><span>${fmtSci(c.wh)}</span><div class="mini-bar-track"><div class="mini-bar-fill" style="width:${pct}%;background:${colHex};"></div></div></div></td>
      <td class="num-col num">${fmtNum(c.vnd1m, 0)}</td>
      <td class="num-col num">${fmtNum(c.co2_1m, 3)}</td>
      <td class="num-col num">${fmtNum(c.msq, 1)}</td>
      <td class="num-col num">${fmtNum(c.pw_nv, 1)}</td>
      <td class="num-col num"><span class="${cvCls}">${fmtNum(c.cv, 2)}%</span></td>
    </tr>`;
  }).join("");
}

function exportFilteredCSV() {
  const rows = filteredConfigs();
  const cols = ["ms","t","ar","p","b","in","out","wh","vnd1m","co2_1m","msq","pw_nv","cv"];
  const hdr = ["model_short","task","architecture","params_million","batch_size","input_len","output_len","wh_per_query","vnd_per_1m","kgco2_per_1m","ms_per_query","gpu_w_nvml","cv_pct"];
  const lines = [hdr.join(","), ...rows.map(r => cols.map(k => `"${r[k]}"`).join(","))];
  const blob = new Blob(["\uFEFF" + lines.join("\n")], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "ds111_configs_filtered.csv";
  a.click();
}

// =========================================================================
// PAGE 5: LIVE POLY2 SIMULATOR (EXACT SCIKIT-LEARN EQUIVALENCE)
// =========================================================================
const sim = { task: "text generation", params: 124.44, batch: 8, inLen: 128, outLen: 50, mode: "one_shot", vol: 1000000, pue: 1.0 };

function predictPoly2(taskName, paramsM, batch, inLen, outLen) {
  const P = DATA.poly2;
  const x = [
    taskName === "text classification" ? 1 : 0,
    taskName === "question answering" ? 1 : 0,
    taskName === "image classification" ? 1 : 0,
    taskName === "text generation" ? 1 : 0,
    taskName === "summarization" ? 1 : 0,
    Math.log10(Math.max(paramsM, 1e-6)),
    Math.log2(Math.max(batch, 1)),
    inLen,
    outLen,
  ];
  const z = x.map((v, i) => (v - P.mean[i]) / P.scale[i]);
  let yhat = P.intercept;
  for (let j = 0; j < P.powers.length; j++) {
    const pw = P.powers[j];
    let term = 1.0;
    for (let k = 0; k < 9; k++) {
      if (pw[k] === 1) term *= z[k];
      else if (pw[k] === 2) term *= z[k] * z[k];
    }
    yhat += P.coef[j] * term;
  }
  return Math.pow(10, yhat);
}

function checkDomain(taskName, paramsM, batch, inLen, outLen) {
  const dm = DATA.poly2.domain[taskName];
  const warns = [];
  [["params", paramsM, "Số tham số (M)"], ["batch", batch, "Batch"], ["input", inLen, "Input (token)"], ["output", outLen, "Output (token)"]].forEach(([k, v, lbl]) => {
    const [lo, hi] = dm[k];
    if (v < lo || v > hi) warns.push(`${lbl} = ${v} nằm ngoài khoảng đã đo [${lo}, ${hi}] → ngoại suy, không đáng tin`);
  });
  return warns;
}

function syncSimUI() {
  const dm = DATA.poly2.domain[sim.task];
  document.getElementById("sim-task").value = sim.task;
  document.getElementById("sim-task-hint").textContent = TASK_MAP[sim.task].group;
  document.getElementById("sim-params-dom").textContent = `Đã đo: ${dm.params[0]}–${dm.params[1]}M`;
  document.getElementById("sim-params").value = sim.params;
  document.getElementById("sim-params-range").value = Math.min(400, Math.max(10, sim.params));
  document.getElementById("sim-batch-dom").textContent = `Đã đo: ${dm.batch[0]}–${dm.batch[1]}`;

  document.querySelectorAll("#sim-batch-group .seg-btn").forEach(b => {
    const bv = Number(b.dataset.batch);
    b.classList.toggle("active", bv === sim.batch);
  });

  const isImg = sim.task === "image classification";
  const isGen = sim.task === "text generation" || sim.task === "summarization";
  if (isImg) sim.inLen = 0;
  else if (sim.inLen === 0) sim.inLen = 128;
  if (!isGen) sim.outLen = 0;
  else if (sim.outLen === 0) sim.outLen = 50;

  document.getElementById("sim-in").disabled = isImg;
  document.getElementById("sim-in-range").disabled = isImg;
  document.getElementById("sim-in").value = sim.inLen;
  document.getElementById("sim-in-range").value = sim.inLen;
  document.getElementById("sim-in-dom").textContent = isImg ? "Không áp dụng (ảnh)" : `Đã đo: ${dm.input[0]}–${dm.input[1]}`;

  document.getElementById("sim-out").disabled = !isGen;
  document.getElementById("sim-out-range").disabled = !isGen;
  document.getElementById("sim-out").value = sim.outLen;
  document.getElementById("sim-out-range").value = sim.outLen;
  document.getElementById("sim-out-dom").textContent = !isGen ? "Không áp dụng (không sinh)" : `Đã đo: ${dm.output[0]}–${dm.output[1]}`;

  renderSimResults();
}

function renderSimResults() {
  const wh = predictPoly2(sim.task, sim.params, sim.batch, sim.inLen, sim.outLen) * sim.pue;
  const F = sim.mode === "one_shot" ? DATA.poly2.factor_p90_one_shot : DATA.poly2.factor_p90_zero_shot;
  const kwhTotal = wh * sim.vol / 1000.0;
  const vndTotal = kwhTotal * DATA.constants.price_vnd_kwh;
  const kgCo2 = kwhTotal * DATA.constants.emission_g_kwh / 1000.0;

  const warns = checkDomain(sim.task, sim.params, sim.batch, sim.inLen, sim.outLen);
  const alEl = document.getElementById("sim-domain-alert");
  if (warns.length) {
    alEl.className = "alert warn";
    alEl.innerHTML = `CẢNH BÁO NGOẠI SUY:<br>• ${warns.join("<br>• ")}`;
  } else {
    alEl.className = "alert ok";
    alEl.innerHTML = `✔ Đầu vào nằm trong vùng dữ liệu đã đo trên GPU Tesla T4 (${sim.task}). Khoảng tin cậy 90%: chia/nhân <strong>${fmtNum(F, 2)}×</strong>.`;
  }

  document.getElementById("sim-kpis").innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">Dự đoán điện / truy vấn</div>
      <div class="kpi-value num">${fmtSci(wh)} Wh</div>
      <div class="kpi-sub num">Khoảng 90%: ${fmtSci(wh / F)} – ${fmtSci(wh * F)} Wh</div>
    </div>
    <div class="kpi-card accent">
      <div class="kpi-label">Chi phí điện (${fmtNum(sim.vol, 0)} truy vấn)</div>
      <div class="kpi-value num">${fmtNum(vndTotal, 0)} VND</div>
      <div class="kpi-sub num">${fmtNum(vndTotal / F, 0)} – ${fmtNum(vndTotal * F, 0)} VND (PUE ${fmtNum(sim.pue, 1)})</div>
    </div>
    <div class="kpi-card good">
      <div class="kpi-label">Phát thải CO₂ (${fmtNum(sim.vol, 0)} truy vấn)</div>
      <div class="kpi-value num">${fmtNum(kgCo2, 2)} kg CO₂</div>
      <div class="kpi-sub num">Tương đương ${fmtNum(kwhTotal, 2)} kWh điện</div>
    </div>
  `;

  // What-if Batch Comparison Chart
  const bChart = document.getElementById("chart-sim-batch");
  bChart.innerHTML = "";
  const isGen = sim.task === "text generation" || sim.task === "summarization";
  const bOpts = isGen ? [1, 8] : [1, 8, 32];
  const bData = bOpts.map(b => {
    const w = predictPoly2(sim.task, sim.params, b, sim.inLen, sim.outLen) * sim.pue;
    const vnd = (w * sim.vol / 1000.0) * DATA.constants.price_vnd_kwh;
    return { b, wh: w, vnd };
  });
  const W = 620, H = bOpts.length * 46 + 24, mL = 86, mR = 148;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
  const maxV = Math.max(...bData.map(x => x.vnd), 1);
  const b1Vnd = bData[0].vnd;
  bData.forEach((d, i) => {
    const y = 12 + i * 44;
    const bw = Math.max(4, (d.vnd / maxV) * (W - mL - mR));
    const active = d.b === sim.batch;
    const col = active ? "#1F3A5F" : "#94A3B8";
    svg.appendChild(svgEl("text", { x: mL - 10, y: y + 19, "text-anchor": "end", fill: "#1E293B", "font-size": 12.5, "font-weight": active ? 700 : 500 }, `Batch ${d.b}${active ? " ★" : ""}`));
    svg.appendChild(svgEl("rect", { x: mL, y: y + 4, width: bw, height: 22, rx: 4, fill: col }));
    const saveTxt = d.b === 1 ? "" : ` (▼ ${fmtNum(b1Vnd / d.vnd, 1)}×)`;
    svg.appendChild(svgEl("text", { x: mL + bw + 8, y: y + 19, fill: active ? "#1F3A5F" : "#475569", "font-size": 11.5, "font-weight": 700 }, `${fmtNum(d.vnd, 0)} VND${saveTxt}`));
  });
  bChart.appendChild(svg);

  // 3 Nearest measured configs in same task
  const sameTask = DATA.configs.filter(c => c.t === sim.task);
  const scored = sameTask.map(c => {
    const dist = Math.abs(Math.log10(c.p) - Math.log10(Math.max(sim.params, 1))) * 3
               + Math.abs(Math.log2(c.b) - Math.log2(sim.batch))
               + Math.abs(c.in - sim.inLen) / 96
               + Math.abs(c.out - sim.outLen) / 80;
    return { ...c, dist };
  }).sort((a,b) => a.dist - b.dist).slice(0, 3);

  document.getElementById("sim-nearest").innerHTML = `
    <table class="data-table">
      <thead><tr><th>Mô hình đo thật</th><th class="num-col">Tham số</th><th class="num-col">B / In / Out</th><th class="num-col">Đo thật (Wh)</th><th class="num-col">VND / 1M thật</th></tr></thead>
      <tbody>
        ${scored.map(c => `<tr>
          <td><strong>${c.ms}</strong></td>
          <td class="num-col num">${fmtNum(c.p, 1)}M</td>
          <td class="num-col num">${c.b} / ${c.in} / ${c.out}</td>
          <td class="num-col num"><strong>${fmtSci(c.wh)}</strong></td>
          <td class="num-col num">${fmtNum(c.vnd1m, 0)} đ</td>
        </tr>`).join("")}
      </tbody>
    </table>
  `;
}

function initSimulator() {
  const sl = document.getElementById("sim-task");
  DATA.tasks.forEach(t => {
    const opt = document.createElement("option");
    opt.value = t.task; opt.textContent = `${t.task} (${t.task_vi})`;
    sl.appendChild(opt);
  });
  sl.addEventListener("change", e => { sim.task = e.target.value; syncSimUI(); });

  const pIn = document.getElementById("sim-params"), pRng = document.getElementById("sim-params-range");
  pIn.addEventListener("input", () => { sim.params = Number(pIn.value) || 1; pRng.value = Math.min(400, Math.max(10, sim.params)); renderSimResults(); });
  pRng.addEventListener("input", () => { sim.params = Number(pRng.value); pIn.value = sim.params; renderSimResults(); });

  document.querySelectorAll("#sim-batch-group .seg-btn").forEach(b => {
    b.addEventListener("click", () => { sim.batch = Number(b.dataset.batch); syncSimUI(); });
  });
  const iIn = document.getElementById("sim-in"), iRng = document.getElementById("sim-in-range");
  iIn.addEventListener("input", () => { sim.inLen = Number(iIn.value) || 0; iRng.value = sim.inLen; renderSimResults(); });
  iRng.addEventListener("input", () => { sim.inLen = Number(iRng.value); iIn.value = sim.inLen; renderSimResults(); });

  const oIn = document.getElementById("sim-out"), oRng = document.getElementById("sim-out-range");
  oIn.addEventListener("input", () => { sim.outLen = Number(oIn.value) || 0; oRng.value = sim.outLen; renderSimResults(); });
  oRng.addEventListener("input", () => { sim.outLen = Number(oRng.value); oIn.value = sim.outLen; renderSimResults(); });

  document.querySelectorAll("#sim-mode-group .seg-btn").forEach(b => {
    b.addEventListener("click", () => {
      sim.mode = b.dataset.mode;
      document.querySelectorAll("#sim-mode-group .seg-btn").forEach(x => x.classList.toggle("active", x === b));
      renderSimResults();
    });
  });
  document.getElementById("sim-vol").addEventListener("change", e => { sim.vol = Number(e.target.value); renderSimResults(); });
  document.getElementById("sim-pue").addEventListener("input", e => { sim.pue = Math.max(1.0, Number(e.target.value) || 1.0); renderSimResults(); });

  const PRESETS = {
    sst2:   { task: "text classification",  params: 66.96,  batch: 32, inLen: 128, outLen: 0 },
    resnet: { task: "image classification", params: 25.56,  batch: 8,  inLen: 0,   outLen: 0 },
    gpt2:   { task: "text generation",      params: 124.44, batch: 8,  inLen: 128, outLen: 50 },
    gpt2m:  { task: "text generation",      params: 354.82, batch: 1,  inLen: 128, outLen: 100 },
    llm7b:  { task: "text generation",      params: 7000,   batch: 1,  inLen: 128, outLen: 100 },
  };
  document.querySelectorAll(".preset-btn").forEach(b => {
    b.addEventListener("click", () => { Object.assign(sim, PRESETS[b.dataset.preset]); syncSimUI(); });
  });
  syncSimUI();
}

function renderAll() {
  const cfgs = filteredConfigs();
  const runs = cfgs.reduce((s, c) => s + c.nr, 0);
  document.getElementById("filter-status").textContent = `${cfgs.length} / ${DATA.constants.total_configs} cấu hình · ${fmtNum(runs, 0)} lần đo`;
  if (state.page === "p1") renderPage1(cfgs);
  if (state.page === "p2") renderPage2(cfgs);
  if (state.page === "p3") renderPage3();
  if (state.page === "p4") renderPage4(cfgs);
  if (state.page === "p5") renderSimResults();
}

initSlicers();
initSimulator();
renderAll();
</script>
</body>
</html>
"""


def main():
    d, cfg, luc, const, kq, poly_mdl, poly_meta = load_inputs()
    fact_cfg, dim_task, dim_model = export_powerbi_kit(d, cfg, luc, const)
    payload = build_payload(d, fact_cfg, dim_task, dim_model, const, kq, poly_mdl, poly_meta)

    DASH_DIR.mkdir(parents=True, exist_ok=True)
    html = HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(payload, ensure_ascii=False))
    out_html = DASH_DIR / "index.html"
    out_html.write_text(html, encoding="utf-8")

    print(f"Generated interactive dashboard: {out_html} ({out_html.stat().st_size:,} bytes)")
    print("Generated Power BI Star Schema & assets in dashboard/powerbi/:")
    for f in sorted(PBI_DIR.iterdir()):
        print(f"  - {f.name:20s} ({f.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
