import pandas as pd
from common import DATA, ROOT
import matplotlib.pyplot as plt


import matplotlib

matplotlib.rcParams['font.family'] = 'Malgun Gothic'  # 맑은 고딕
matplotlib.rcParams['axes.unicode_minus'] = False     # 마이너스 깨짐 방지

df = pd.read_csv(DATA / "monthly_sales.csv", encoding="utf-8-sig")

# 차트를 저장할 reports 폴더 (없으면 생성)
out_dir = ROOT / "reports"
out_dir.mkdir(exist_ok=True)

# 월별 total 꺾은선
fig1, ax1 = plt.subplots(figsize=(10, 5))
ax1.plot(df["month"], df["total"], marker="o", color="#2563eb")
ax1.set_title("승승장구몰 월별 총매출 추이")
ax1.set_xlabel("월")
ax1.set_ylabel("총매출(원)")
# y축 숫자에 천단위 콤마
ax1.yaxis.set_major_formatter(lambda x, _: f"{int(x):,}")
plt.xticks(rotation=45, ha="right")     # x축 라벨 기울이기
fig1.tight_layout()

# 이미지 파일출력
#fig1.savefig(out_dir / "11_월별총매출_꺾은선.png", dpi=120)   # 파일로 저장!
#plt.close(fig1)
plt.show()


# 가장 최근 달의 카테고리별 매출
categories = [c for c in df.columns if c not in ("month", "total")]
last = df.iloc[-1]                          # 마지막 행 (최근 달)
values = [last[c] for c in categories]

fig2, ax2 = plt.subplots(figsize=(10, 5))
ax2.bar(categories, values, color="#16a34a")     # 막대그래프
ax2.set_title(f"{last['month']} 카테고리별 매출")
ax2.set_xlabel("카테고리")
ax2.set_ylabel("매출(원)")
ax2.yaxis.set_major_formatter(lambda x, _: f"{int(x):,}")
plt.xticks(rotation=45, ha="right")
fig2.tight_layout()

# 파일로 출력
#fig2.savefig(out_dir / "11_카테고리별매출_막대.png", dpi=120)
#plt.close(fig2)

plt.show()   # 👈 추가

