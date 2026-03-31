from src.data.collector import analyze_stock, format_bot_summary

print("삼성전자 조회 중...")
data = analyze_stock("005930.KS", "삼성전자")
if data:
    print(format_bot_summary(data))
else:
    print("데이터 없음")
