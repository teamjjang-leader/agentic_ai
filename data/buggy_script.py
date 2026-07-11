# buggy_script.py (버그가 섞인 원본)
with open("data/sales_daily.csv") as f:        # 버그1: encoding 미지정 → 한글 깨짐/에러
    rows = list(csv.DictReader(f))

total = 0
for r in rows:
    total += r["sales"]                         # 버그2: 문자열을 정수처럼 더함 (TypeError)

best = rows[0]
for r in rows:
    if r["sales"] > best["sales"]:              # 버그3: 숫자를 '문자열'로 비교 → 최댓값 틀림
        best = r