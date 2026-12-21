"""Tạo dashboard/du_toan_dien_ai.html: dashboard dự toán điện cho truy vấn AI (một file, chạy offline).

Đọc cùng bộ Star Schema với Power BI (dashboard/powerbi/*.csv), mô hình đa thức bậc 2
(models/) và bảng sai số Bài 5 (reports/), rồi nhúng dữ liệu, CSS và JS vào một file HTML.

    python dashboard/build_dashboard.py   # nếu chưa có CSV trong dashboard/powerbi/
    python dashboard/build_web.py
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

ROOT = Path(__file__).resolve().parent.parent
PBI = ROOT / "dashboard" / "powerbi"
WEB = ROOT / "dashboard" / "web"
OUT = ROOT / "dashboard" / "du_toan_dien_ai.html"
CONFIG = ["task", "model", "batch_size", "input_len", "output_len"]


def read_pbi(name: str) -> pd.DataFrame:
    return pd.read_csv(PBI / f"{name}.csv", encoding="utf-8-sig")


def weighted_quantile(values, q, weights):
    order = np.argsort(values)
    v, w = np.asarray(values, float)[order], np.asarray(weights, float)[order]
    return np.interp(q, (np.cumsum(w) - 0.5 * w) / w.sum(), v)


def calibration_error() -> dict:
    """Sai số của cách trang web dùng khi có một số đo: dịch dự đoán (log10) theo số đo đó.

    Cùng cách chia và cùng trọng số cân bằng 12 mô hình với cách B ở notebook 05, mục 5.
    Khác notebook ở một điểm: không huấn luyện lại, chỉ cộng độ lệch của cấu hình đo trước.
    """
    X = pd.read_csv(ROOT / "data/processed/X.csv")
    y = pd.read_csv(ROOT / "data/processed/y.csv")["log10_wh_per_query"].to_numpy()
    d = pd.read_csv(ROOT / "data/processed/dataset_clean.csv")
    model = d["model"].to_numpy()
    cfg = d.groupby(CONFIG).ngroup().to_numpy()
    n_rep = np.bincount(cfg)
    factor, weight = [], []
    for m in np.unique(model):
        is_m = model == m
        base = make_pipeline(StandardScaler(), PolynomialFeatures(2, include_bias=False), LinearRegression())
        pred = np.full(len(y), np.nan)
        pred[is_m] = base.fit(X[~is_m], y[~is_m]).predict(X[is_m])
        refs = np.unique(cfg[is_m])
        for ref in refs:
            test = is_m & (cfg != ref)
            offset = (y[cfg == ref] - pred[cfg == ref]).mean()
            factor.append(10 ** np.abs(y[test] - pred[test] - offset))
            weight.append(1.0 / (len(refs) * (len(refs) - 1) * n_rep[cfg[test]]))
    med, p90 = weighted_quantile(np.concatenate(factor), [0.5, 0.9], np.concatenate(weight))
    return {"median_pct": (med - 1) * 100, "factor_p90": float(p90)}


def poly2_export() -> dict:
    pipe = joblib.load(ROOT / "models/poly2_log10_wh.joblib")
    meta = json.loads((ROOT / "models/poly2_log10_wh.json").read_text(encoding="utf-8"))
    scaler, poly, lr = (pipe.named_steps[k] for k in ("standardscaler", "polynomialfeatures", "linearregression"))
    out = {
        "domain": meta["domain"],
        "mean": scaler.mean_.tolist(),
        "scale": scaler.scale_.tolist(),
        "powers": poly.powers_.astype(int).tolist(),
        "coef": lr.coef_.tolist(),
        "intercept": float(lr.intercept_),
    }
    # Công thức viết lại trong app.js phải khớp scikit-learn
    X = pd.read_csv(ROOT / "data/processed/X.csv")
    z = (X.to_numpy(float) - scaler.mean_) / scaler.scale_
    mine = np.prod(z[:, None, :] ** poly.powers_[None], axis=2) @ lr.coef_ + lr.intercept_
    diff = float(np.abs(mine - pipe.predict(X)).max())
    assert diff < 1e-10, f"Trọng số xuất ra lệch scikit-learn: {diff}"
    print(f"Đa thức bậc 2: lệch tối đa so với scikit-learn {diff:.1e}")
    return out


def build() -> None:
    fact, tasks, models = read_pbi("FactByConfig"), read_pbi("DimTask"), read_pbi("DimModel")
    runs, const, bench = read_pbi("FactRuns"), read_pbi("DimConstants"), read_pbi("ModelBenchmark")
    theme = json.loads((PBI / "ds111_theme.json").read_text(encoding="utf-8"))
    kq = pd.read_csv(ROOT / "reports/ket_qua_mo_hinh.csv", encoding="utf-8-sig").set_index("mô hình")
    main = kq.loc["Đa thức bậc 2 (mô hình chính)"]
    c = const.set_index("name")["value"]
    assert len(fact) == 93 and len(runs) == 1019 and len(models) == 12

    cal = calibration_error()
    print(f"Hiệu chỉnh bằng 1 số đo: sai trung vị {cal['median_pct']:.1f}%, 90% trong ÷/×{cal['factor_p90']:.2f}")

    ours = fact.groupby("task")["wh_per_query_mean"].mean()
    luc = tasks.set_index("task")["luccioni_kwh_per_1000q"]
    kwh = runs[["gpu_kwh", "ram_kwh", "cpu_kwh"]].sum()

    data = {
        "price": float(c["evn_price_vnd_per_kwh"]),
        "co2": float(c["grid_emission_g_per_kwh"]),
        "nRuns": len(runs),
        "tasks": [
            {"id": r.task, "vi": r.task_vi, "gen": bool(r.is_generative), "color": r.color_hex,
             "luc": r.luccioni_kwh_per_1000q, "ours": float(ours[r.task])}
            for r in tasks.sort_values("sort_order").itertuples()
        ],
        "models": [
            {"id": r.model, "name": r.model_short, "task": r.task, "arch": r.architecture, "params": r.params_million}
            for r in models.sort_values(["task", "params_million"]).itertuples()
        ],
        "configs": [
            {"t": r.task, "m": r.model, "b": r.batch_size, "i": r.input_len, "o": r.output_len,
             "wh": r.wh_per_query_mean, "cv": round(r.cv_pct, 3), "n": r.n_runs,
             "lot": round(r.ms_per_query_mean * r.batch_size, 3),
             "gpuW": round(r.gpu_w_nvml_mean, 2), "ratio": round(r.cc_nvml_ratio_med, 4)}
            for r in fact.sort_values(["task", "params_million", "batch_size", "input_len", "output_len"]).itertuples()
        ],
        "bench": [
            {"name": r.model_name, "A": r.A_med_pct, "B": r.B_med_pct, "C": r.C_med_pct}
            for r in bench.sort_values("sort_order").itertuples()
        ],
        "err": {
            "A": {"med": float(main["A sai_trung_vi_%"]), "f": 1 + float(main["A sai_p90_%"]) / 100},
            "B": {"med": cal["median_pct"], "f": cal["factor_p90"]},
            "C": {"med": float(main["C sai_trung_vi_%"]), "f": 1 + float(main["C sai_p90_%"]) / 100},
        },
        "share": {k.split("_")[0]: float(v / kwh.sum()) for k, v in kwh.items()},
        "ccOffsetW": float(((runs["gpu_kwh"] - runs["gpu_kwh_nvml"]) * 3.6e6 / runs["seconds"]).median()),
        "ccRatio": float(fact["cc_nvml_ratio_med"].median()),
        "spearman": float(ours.corr(luc, method="spearman")),
        "poly": poly2_export(),
    }

    css = (WEB / "style.css").read_text(encoding="utf-8")
    for token, value in {
        "--page": theme["visualStyles"]["page"]["*"]["background"][0]["color"]["solid"]["color"],
        "--card": theme["background"], "--ink": theme["foreground"], "--navy": theme["tableAccent"],
        "--muted": theme["textClasses"]["label"]["color"], "--good": theme["good"], "--bad": theme["bad"],
        "--line": theme["visualStyles"]["*"]["*"]["border"][0]["color"]["solid"]["color"],
    }.items():
        assert f"{token}: {value};" in css, f"style.css lệch theme Power BI: {token} phải là {value}"

    html = (WEB / "template.html").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    for mark, text in (("/*CSS*/", css), ("/*DATA*/", payload), ("/*JS*/", (WEB / "app.js").read_text(encoding="utf-8"))):
        assert html.count(mark) == 1, mark
        html = html.replace(mark, text)
    OUT.write_text(html, encoding="utf-8", newline="\n")
    print(f"Đã ghi {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    build()
