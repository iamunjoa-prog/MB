"""휴대폰번호 추출·중복 제거 도구 - 정적 페이지 서버.

이 서버는 index.html 한 파일만 내려준다. 엑셀 처리는 전부 브라우저에서 이루어지며,
파일을 받는 경로(업로드 API)는 의도적으로 만들지 않았다.
"""
import os

from flask import Flask, Response, abort, send_file

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INDEX_PATH = os.path.join(BASE_DIR, "index.html")

# static_folder=None: 폴더 안의 다른 파일(app.py 등)이 자동으로 노출되지 않게 한다.
app = Flask(__name__, static_folder=None)
# 요청 본문은 필요 없으므로 아주 작게 제한한다(업로드 차단).
app.config["MAX_CONTENT_LENGTH"] = 1024

CSP_HEADER = (
    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
    "img-src 'none'; connect-src 'none'; form-action 'none'; base-uri 'none'; "
    "object-src 'none'; frame-ancestors 'none'"
)


@app.after_request
def security_headers(resp: Response) -> Response:
    # index.html 안의 CSP 메타태그(스크립트 해시 고정)가 함께 적용되며,
    # 두 정책이 모두 적용되므로 더 엄격한 쪽이 지켜진다.
    resp.headers["Content-Security-Policy"] = CSP_HEADER
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Cache-Control"] = "no-store"
    return resp


def _last_segment(path: str) -> str:
    return path.rstrip("/").rsplit("/", 1)[-1]


@app.get("/health")
def health():
    return Response("ok", mimetype="text/plain")


# 사내 서버가 앱을 하위 경로(예: /apps/phone-dedup/)에 붙이거나 /index.html 로 열어도
# 화면이 나오도록, 확장자가 없는 경로와 .html 경로는 모두 index.html 을 돌려준다.
# 그 밖의 파일(app.py, .gitignore 등)은 404. 서버 폴더의 파일은 어떤 경우에도 내보내지 않는다.
@app.get("/", defaults={"path": ""})
@app.get("/<path:path>")
def index(path: str):
    last = _last_segment(path)
    if last == "health":                      # 하위 경로에 붙은 상태 확인(/apps/x/health)
        return health()
    if "." in last and not last.lower().endswith(".html"):
        abort(404)
    return send_file(INDEX_PATH, mimetype="text/html")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
