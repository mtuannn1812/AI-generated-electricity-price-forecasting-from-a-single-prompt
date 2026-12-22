# Power BI đưa các cột đã chọn vào DataFrame `dataset` (mỗi dòng là 1 cấu hình đo).
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
df = dataset.dropna(subset=["wh_per_query_mean"]).copy()
df["y"] = np.log10(df["wh_per_query_mean"])
mau = {
    "text classification": "#257de0", "question answering": "#f47230",
    "image classification": "#00b894", "text generation": "#f2a600",
    "summarization": "#ee7fac",
}
thu_tu = [t for t in mau if t in set(df["task"])]

fig, ax = plt.subplots(figsize=(14.4, 3.95))  # khớp tỉ lệ khung rộng 1056 trên trang
if thu_tu:
    chung = dict(data=df, x="y", y="task", hue="task", order=thu_tu,
                 hue_order=thu_tu, palette=mau, legend=False, ax=ax)
    sns.violinplot(**chung, inner=None, cut=0, linewidth=0, alpha=0.35, density_norm="width")
    sns.boxplot(**chung, width=0.22, linewidth=1.2, linecolor="#1E293B", fliersize=0)
    sns.stripplot(data=df, x="y", y="task", order=thu_tu, color="#1E293B", size=2.5, alpha=0.55, ax=ax)
    ax.set_yticks(range(len(thu_tu)), thu_tu)

ax.set_xlim(-4.75, -1.25)
ax.set_xticks([-4, -3, -2], ["0,0001", "0,001", "0,01"])
ax.set_xlabel("Wh / truy vấn (thang log) · mỗi chấm là 1 cấu hình")
ax.set_ylabel("")
ax.grid(axis="x", color="#E2E8F0", linewidth=0.8)
ax.set_axisbelow(True)
sns.despine(ax=ax, left=True)
fig.subplots_adjust(left=0.09, right=0.985, top=0.97, bottom=0.17)  # lề giống nhau để hai hình thẳng trục
plt.show()
