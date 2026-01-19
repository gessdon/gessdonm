#!/usr/bin/env python3
from __future__ import annotations

from io import BytesIO

from flask import Flask, render_template, request, send_file

from tools.wechat_to_docx import build_headers, fetch_articles, write_docx

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/run")
def run_export():
    biz = request.form.get("biz", "").strip()
    token = request.form.get("token", "").strip()
    cookie = request.form.get("cookie", "").strip()
    sleep_seconds = float(request.form.get("sleep", "1.5"))
    max_articles = int(request.form.get("max_articles", "0"))

    if not biz or not token or not cookie:
        return render_template("index.html", error="请填写 __biz、token 和 Cookie。")

    session_headers = build_headers(cookie)
    articles = fetch_articles(session_headers, biz, token, sleep_seconds, max_articles)
    if not articles:
        return render_template("index.html", error="未获取到文章，请检查参数或登录态是否过期。")

    buffer = BytesIO()
    write_docx(articles, session_headers, buffer)
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name="wechat_articles.docx",
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
