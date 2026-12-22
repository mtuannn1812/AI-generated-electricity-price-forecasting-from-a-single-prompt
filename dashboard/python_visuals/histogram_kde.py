# Power BI đưa các cột đã chọn vào DataFrame `dataset` (mỗi dòng là 1 cấu hình đo).
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
df = dataset.dropna(subset=["wh_per_query_mean"]).copy()
df["x"] = np.log10(df["wh_per_query_mean"])
mau = {"Không sinh": "#1F3A5F", "Sinh nội dung": "#F18F01"}

fig, ax = plt.subplots(figsize=(14.4, 3.65))  # khớp tỉ lệ khung rộng 1056 trên trang
bins = np.arange(-4.75, -1.24, 0.25)
for nhom, c in mau.items():
    x = df.loc[df["task_group"] == nhom, "x"]
    if x.empty:
        continue
    # KDE cần ít nhất 3 giá trị khác nhau
    sns.histplot(x=x, bins=bins, color=c, alpha=0.45, edgecolor="white",
                 kde=x.nunique() > 2, line_kws={"linewidth": 2}, ax=ax,
                 label=f"{nhom} ({len(x)} cấu hình)")
    ax.axvline(x.median(), color=c, linestyle="--", linewidth=1.2)

ax.set_xlim(-4.75, -1.25)
ax.set_xticks([-4, -3, -2], ["0,0001", "0,001", "0,01"])
ax.set_xlabel("Wh / truy vấn (thang log) · nét đứt: trung vị của nhóm")
ax.set_ylabel("Số cấu hình")
ax.grid(axis="y", color="#E2E8F0", linewidth=0.8)
ax.set_axisbelow(True)
sns.despine(ax=ax)
if not df.empty:
    ax.set_ylim(0, ax.get_ylim()[1] * 1.15)  # chừa chỗ cho chú thích
    ax.legend(frameon=False, loc="upper right", ncols=2)
fig.subplots_adjust(left=0.09, right=0.985, top=0.97, bottom=0.17)  # lề giống nhau để hai hình thẳng trục
plt.show()
