import os
import sys
import io
from dotenv import load_dotenv

load_dotenv()

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

if __name__ == "__main__":
    import uvicorn
    from src.data.models import init_db
    from src.data.krx import init_krx_db

    print("[*] DB 초기화 중...")
    init_db()
    init_krx_db()
    port = int(os.getenv("DASHBOARD_PORT", "8000"))

    # ngrok 터널 (NGROK_AUTHTOKEN 설정 시 자동 활성화)
    ngrok_token = os.getenv("NGROK_AUTHTOKEN", "")
    if ngrok_token:
        from pyngrok import ngrok, conf
        conf.get_default().auth_token = ngrok_token
        tunnel = ngrok.connect(port)
        print(f"[*] 외부 접속 URL: {tunnel.public_url}")
    else:
        print("[*] ngrok 미설정 — 로컬 전용 (NGROK_AUTHTOKEN을 .env에 추가하면 외부 접속 가능)")

    print(f"[*] 대시보드 시작: http://localhost:{port}")
    uvicorn.run("src.web.app:app", host="0.0.0.0", port=port, reload=False)
