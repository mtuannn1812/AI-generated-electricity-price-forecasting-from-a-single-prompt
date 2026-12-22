"""Vẽ các hình dùng chung cho báo cáo Word và slide Typst.

Chạy: python reports/ve_hinh_bao_cao.py
Vào : data/processed/, reports/ket_qua_mo_hinh.csv
Ra  : reports/figures/bc_01 … bc_04, bc_06 (bc_05 là ảnh chụp dashboard); hình dùng trong slide được chép thêm vào slides/assets/
Phần mô hình được fit lại theo đúng 3 cách chia của notebook 05 và đối chiếu với ket_qua_mo_hinh.csv.
"""
import shutil
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

ROOT = Path(__file__).resolve().parent.parent
PROC, FIG = ROOT / "data" / "processed", ROOT / "reports" / "figures"
SLIDE = ROOT / "slides" / "assets"   # thư mục slides/ tự đủ hình để tải thẳng lên typst.app
CM = 1 / 2.54
TASKS = ["text generation", "summarization", "text classification", "question answering", "image classification"]
GEN = TASKS[:2]
COLOR = dict(zip(TASKS, ["#f2a600", "#ee7fac", "#257de0", "#f47230", "#00b894"]))
INK, INK2, GRID, NAVY = "#17212b", "#53616e", "#e3e7eb", "#1F3A5F"
mpl.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 9, "axes.titlesize": 9.5, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": INK2,
    "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK2, "ytick.color": INK, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False, "savefig.dpi": 240,
})


def vn(x: float, nd: int) -> str:
    """Số kiểu Việt Nam: 7.780 và 0,00125."""
    return f"{x:,.{nd}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def save(fig, name: str) -> None:
    fig.savefig(FIG / name)
    plt.close(fig)
    if name != "bc_01_quy_trinh.png":
        SLIDE.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(FIG / name, SLIDE / name)
    print("Đã lưu", name)


def hinh_quy_trinh() -> None:
    steps = [
        ("1. Bài toán", "Một truy vấn AI tốn\nbao nhiêu Wh, do\nyếu tố nào?"),
        ("2. Thu thập", "Tự đo trên Colab T4\n93 cấu hình × 11 lần\n= 1.023 lần đo"),
        ("3. Tiền xử lý", "Bỏ 4 lần lệch >10%\nLấy log, mã hoá task\n9 đặc trưng"),
        ("4. EDA", "So cặp cấu hình\nKiểm định trên\n93 cấu hình"),
        ("5. Dự đoán", "Hồi quy đơn, bội,\nđa thức bậc 1–4\nBa cách chia"),
        ("6. Ứng dụng", "Dashboard Power BI\nMô phỏng chi phí\nKhuyến nghị"),
    ]
    fig = plt.figure(figsize=(16 * CM, 4.7 * CM))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set(xlim=(0, 160), ylim=(0, 47)); ax.axis("off")
    w, gap = 23.4, 3.6
    for i, (t, s) in enumerate(steps):
        x = 0.8 + i * (w + gap)
        ax.add_patch(FancyBboxPatch((x, 13), w, 32, boxstyle="round,pad=0,rounding_size=1.6", fc="#f6f7f9", ec="#cfd6dc", lw=0.8))
        ax.add_patch(FancyBboxPatch((x, 35.5), w, 9.5, boxstyle="round,pad=0,rounding_size=1.6", fc=NAVY, ec=NAVY, lw=0.8))
        ax.text(x + w / 2, 40, t, ha="center", va="center", color="white", weight="bold", fontsize=8)
        ax.text(x + w / 2, 24.2, s, ha="center", va="center", fontsize=6.6, linespacing=1.35)
        if i < len(steps) - 1:
            ax.add_patch(FancyArrowPatch((x + w + 0.3, 29), (x + w + gap - 0.3, 29), arrowstyle="-|>", mutation_scale=7, color=INK2, lw=1))
    c = lambda i: 0.8 + i * (w + gap) + w / 2
    ax.add_patch(FancyArrowPatch((c(4), 12.4), (c(2), 12.4), connectionstyle="arc3,rad=-0.14", arrowstyle="-|>", mutation_scale=7, color=INK2, lw=0.9, ls="--"))
    ax.text(c(3), 3, "Thử lần đầu: R² 0,508 (cách C) → quay lại lấy log₁₀(số tham số), log₂(batch) → R² 0,933", ha="center", va="center", fontsize=6.6, color=INK2)
    save(fig, "bc_01_quy_trinh.png")


def hinh_theo_task(run: pd.DataFrame, cfg: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(16 * CM, 6.2 * CM), layout="constrained")
    rng = np.random.default_rng(0)
    for k, t in enumerate(reversed(TASKS)):
        v = run.loc[run.task == t, "wh_per_query"]
        ax.scatter(v, k + rng.uniform(-0.2, 0.2, len(v)), s=5, color=COLOR[t], alpha=0.35, lw=0)
        ax.boxplot(v, positions=[k], vert=False, widths=0.5, showfliers=False, whis=(0, 100),
                   medianprops=dict(color=INK, lw=1.8), boxprops=dict(color=INK2), whiskerprops=dict(color=INK2), capprops=dict(color=INK2))
        med = cfg.loc[cfg.task == t, "wh_per_query_mean"].median()
        ax.text(0.2, k, vn(med, 5), va="center", ha="right", fontsize=8.5, weight="bold")
    ax.text(0.2, len(TASKS) - 0.42, "trung vị (Wh)", va="bottom", ha="right", fontsize=7.5, color=INK2)
    ax.set(xscale="log", xlim=(2e-5, 0.22), yticks=range(5), yticklabels=list(reversed(TASKS)), xlabel="Wh / truy vấn (thang log)")
    ax.grid(axis="y", visible=False)
    save(fig, "bc_02_wh_theo_task.png")


def hinh_yeu_to(cfg: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(16 * CM, 6.6 * CM), sharey=True, layout="constrained")
    g = lambda d, col: d.groupby(col)["wh_per_query_mean"].apply(lambda s: 10 ** np.log10(s).mean())
    for t in TASKS:
        d = cfg[cfg.task == t]
        day = dict(lw=4.5, ms=8.5) if t == "text classification" else dict(lw=2, ms=5)   # TC trùng QA nên vẽ dày hơn, nằm dưới
        s = g(d, "batch_size")
        axes[0].plot(range(len(s)), s.values, "o-", color=COLOR[t], label=t, **day)
        if t in GEN:
            s = g(d, "output_len"); axes[1].plot(s.index, s.values, "o-", color=COLOR[t], lw=2, ms=5)
        if t != "image classification":
            s = g(d, "input_len"); axes[2].plot([0, 1], s.values, "o-", color=COLOR[t], **day)
    axes[0].set(xticks=[0, 1, 2], xticklabels=["1", "8", "32"], xlabel="batch size", ylabel="Wh / truy vấn (thang log)", title="(a) Batch")
    axes[1].set(xticks=[20, 50, 100], xlabel="số token output", title="(b) Độ dài output")
    axes[2].set(xticks=[0, 1], xticklabels=["32", "128"], xlim=(-0.25, 1.25), xlabel="số token input", title="(c) Độ dài input")
    axes[0].set_yscale("log")
    note = dict(fontsize=7.8, color=INK2, ha="center")
    axes[0].text(1.45, 4.2e-3, "sinh nội dung\ngiảm 6,1×", **note); axes[0].text(1.45, 2.6e-4, "không sinh\ngiảm 1,6×", **note)
    axes[1].text(68, 8e-4, "20 → 100 token\ntăng 4,75×", **note)
    axes[2].text(0.5, 1.4e-3, "sinh nội dung\ntăng 1,08×", **note); axes[2].text(0.3, 2.6e-4, "TC, QA\ntăng 3,6×", **note)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncol=5, fontsize=7.6, handlelength=1.4, columnspacing=1.1)
    save(fig, "bc_03_yeu_to.png")


def hinh_phan_phoi(run: pd.DataFrame) -> None:
    w = run["wh_per_query"]
    fig, (a, b) = plt.subplots(2, 1, figsize=(9.5 * CM, 8.6 * CM), layout="constrained")
    a.hist(w, bins=40, color="#7f8b96"); b.hist(np.log10(w), bins=40, color=NAVY)
    a.set(title=f"Wh / truy vấn: độ lệch {vn(w.skew(), 2)}", ylabel="số lần đo")
    b.set(title=f"log₁₀(Wh / truy vấn): độ lệch {vn(np.log10(w).skew(), 2).replace('-', '−')}", ylabel="số lần đo")
    a.xaxis.set_major_formatter(lambda x, _: vn(x, 2)); b.xaxis.set_major_formatter(lambda x, _: vn(x, 1).replace("-", "−"))
    for ax in (a, b): ax.grid(axis="x", visible=False)
    save(fig, "bc_06_phan_phoi.png")


def poly(deg: int):
    return make_pipeline(StandardScaler(), PolynomialFeatures(deg, include_bias=False), LinearRegression())


def wq(v, q, w):
    o = np.argsort(v); v, w = np.asarray(v)[o], np.asarray(w)[o]
    return np.interp(q, (np.cumsum(w) - 0.5 * w) / w.sum(), v)


def cach_b(X, y, cid, mid, deg: int) -> pd.DataFrame:
    n, parts = cid.value_counts(), []
    for m in mid.unique():
        is_m = mid == m; refs = cid[is_m].unique(); k = len(refs)
        for r in refs:
            tr, te = ~is_m | (cid == r), is_m & (cid != r)
            parts.append(pd.DataFrame({"row": y.index[te], "pred": poly(deg).fit(X[tr], y[tr]).predict(X[te]),
                                       "w": 1 / (k * (k - 1) * n.loc[cid[te].values].values)}))
    b = pd.concat(parts, ignore_index=True); b["y"] = y.loc[b.row].values
    return b


def hinh_mo_hinh(run: pd.DataFrame) -> None:
    X, y = pd.read_csv(PROC / "X.csv"), pd.read_csv(PROC / "y.csv").iloc[:, 0]
    mid = run["model"]; cid = run.groupby(["task", "model", "batch_size", "input_len", "output_len"], dropna=False).ngroup()
    kq = pd.read_csv(ROOT / "reports" / "ket_qua_mo_hinh.csv").set_index("mô hình")
    res = {"trong mẫu": [], "A": [], "B": [], "C": []}
    for deg in (1, 2):
        a = cross_val_predict(poly(deg), X, y, cv=GroupKFold(5), groups=cid)
        c = cross_val_predict(poly(deg), X, y, cv=LeaveOneGroupOut(), groups=mid)
        b = cach_b(X, y, cid, mid, deg)
        r = [r2_score(y, a), r2_score(b.y, b.pred, sample_weight=b.w), r2_score(y, c)]
        old = kq.iloc[1 + deg][["A R2", "B R2", "C R2"]].astype(float).values
        assert np.allclose(r, old, atol=1e-3), (deg, r, old)
        if deg == 2:
            best = b
            med = 100 * (wq(10 ** (b.y - b.pred).abs(), [0.5, 0.9], b.w) - 1)
            assert np.allclose(med, kq.iloc[3][["B sai_trung_vi_%", "B sai_p90_%"]].astype(float), atol=0.1), med
            print("Cách B, bậc 2: sai trung vị %.1f%%, p90 %.1f%%" % tuple(med))
    # Sai số trung vị của 3 mô hình ở 3 cách chia lấy từ ket_qua_mo_hinh.csv
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(16 * CM, 7 * CM), layout="constrained", width_ratios=[1.12, 1])
    names = [("Hồi quy tuyến tính bội", 2, "#b8c0c8"), ("Random forest", 4, "#7f8b96"), ("Đa thức bậc 2", 3, NAVY)]
    ways = [("A R2", "A sai_trung_vi_%", "A. Cấu hình mới"), ("B R2", "B sai_trung_vi_%", "B. Mô hình mới,\nđo trước 1 cấu hình"), ("C R2", "C sai_trung_vi_%", "C. Mô hình mới,\nkhông đo")]
    for j, (nm, idx, col) in enumerate(names):
        v = [float(kq.iloc[idx][w[1]]) for w in ways]
        pos = np.arange(3) + (1 - j) * 0.27
        a1.barh(pos, v, 0.24, color=col, label=nm)
        for p, q in zip(pos, v):
            a1.text(q + 1.5, p, vn(q, 1) + "%", va="center", fontsize=8, weight="bold" if idx == 3 else "normal")
    a1.set(yticks=range(3), yticklabels=[w[2] for w in ways], xlim=(0, 118), xlabel="sai số trung vị (%)", title="(a) Sai số theo ba cách chia")
    a1.invert_yaxis(); a1.grid(axis="y", visible=False)
    h, l = a1.get_legend_handles_labels()
    fig.legend(h, l, loc="outside lower left", ncol=3, fontsize=7.6, handlelength=1.2, columnspacing=1)
    t = run["task"].loc[best.row].values
    for k in TASKS:
        s = t == k; a2.scatter(10 ** best.y[s], 10 ** best.pred[s], s=4, alpha=0.3, lw=0, color=COLOR[k])
    lim = [2e-5, 8e-2]; a2.plot(lim, lim, color=INK, lw=1)
    a2.set(xscale="log", yscale="log", xlim=lim, ylim=lim, xlabel="Wh / truy vấn đo được", ylabel="Wh / truy vấn dự đoán", title="(b) Đa thức bậc 2, cách B")
    a2.text(3e-5, 2.6e-2, "R² = 0,988", fontsize=9, weight="bold")
    save(fig, "bc_04_mo_hinh.png")


if __name__ == "__main__":
    run, cfg = pd.read_csv(PROC / "dataset_clean.csv"), pd.read_csv(PROC / "dataset_by_config.csv")
    hinh_quy_trinh(); hinh_theo_task(run, cfg); hinh_yeu_to(cfg); hinh_phan_phoi(run); hinh_mo_hinh(run)
