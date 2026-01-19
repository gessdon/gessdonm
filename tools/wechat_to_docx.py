#!/usr/bin/env python3
"""Fetch all articles from a WeChat Official Account and export to a Word document.

This script uses the public history endpoint (profile_ext) which requires a valid
WeChat session cookie and a token captured from your browser.
"""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from io import BytesIO
from typing import Iterable, List
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from docx import Document

BASE_URL = "https://mp.weixin.qq.com/mp/profile_ext"


@dataclass
class Article:
    title: str
    url: str
    cover: str | None = None
    digest: str | None = None
    publish_time: str | None = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download WeChat Official Account articles and export to a .docx file.")
    parser.add_argument("--biz", required=True, help="__biz value from the account history page")
    parser.add_argument("--token", required=True, help="token captured from the history page")
    parser.add_argument("--cookie", required=True, help="full Cookie header value")
    parser.add_argument("--output", default="wechat_articles.docx", help="output .docx file")
    parser.add_argument("--sleep", type=float, default=1.5, help="seconds to sleep between requests")
    parser.add_argument("--max", type=int, default=0, help="max articles to fetch (0 = no limit)")
    return parser.parse_args()


def build_headers(cookie: str) -> dict:
    return {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/121.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Cookie": cookie,
        "Referer": "https://mp.weixin.qq.com/",
    }


def fetch_article_batch(
    session: requests.Session,
    biz: str,
    token: str,
    offset: int,
    count: int = 10,
) -> dict:
    params = {
        "action": "getmsg",
        "__biz": biz,
        "f": "json",
        "offset": offset,
        "count": count,
        "token": token,
        "lang": "zh_CN",
    }
    response = session.get(BASE_URL, params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def normalize_url(url: str) -> str:
    if not url:
        return ""
    return urljoin("https://mp.weixin.qq.com/", url)


def iter_articles(
    session: requests.Session,
    biz: str,
    token: str,
    sleep_seconds: float,
    max_articles: int,
) -> Iterable[Article]:
    offset = 0
    collected = 0
    while True:
        payload = fetch_article_batch(session, biz, token, offset)
        if "general_msg_list" not in payload:
            raise RuntimeError(f"Unexpected payload: {payload}")
        msg_list = json.loads(payload["general_msg_list"]).get("list", [])
        if not msg_list:
            break
        for msg in msg_list:
            app_msg = msg.get("app_msg_ext_info")
            if not app_msg:
                continue
            yield Article(
                title=app_msg.get("title", ""),
                url=normalize_url(app_msg.get("content_url", "")),
                cover=app_msg.get("cover"),
                digest=app_msg.get("digest"),
            )
            collected += 1
            if 0 < max_articles <= collected:
                return
            for sub in app_msg.get("multi_app_msg_item_list", []):
                yield Article(
                    title=sub.get("title", ""),
                    url=normalize_url(sub.get("content_url", "")),
                    cover=sub.get("cover"),
                    digest=sub.get("digest"),
                )
                collected += 1
                if 0 < max_articles <= collected:
                    return
        offset += len(msg_list)
        time.sleep(sleep_seconds)


def download_article_html(session: requests.Session, url: str) -> BeautifulSoup:
    response = session.get(url, timeout=30)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def extract_article_text(soup: BeautifulSoup) -> List[str]:
    content = soup.find("div", id="js_content")
    if not content:
        return []
    paragraphs: List[str] = []
    for element in content.find_all(["p", "section"]):
        text = element.get_text(strip=True)
        if text:
            paragraphs.append(text)
    return paragraphs


def write_docx(
    articles: Iterable[Article],
    headers: dict,
    output: str | BytesIO,
) -> None:
    document = Document()
    with requests.Session() as session:
        session.headers.update(headers)
        for article in articles:
            if not article.url:
                continue
            document.add_heading(article.title, level=1)
            document.add_paragraph(f"原文链接：{article.url}")
            soup = download_article_html(session, article.url)
            for paragraph in extract_article_text(soup):
                document.add_paragraph(paragraph)
            document.add_page_break()
    document.save(output)


def fetch_articles(
    headers: dict,
    biz: str,
    token: str,
    sleep_seconds: float,
    max_articles: int,
) -> List[Article]:
    with requests.Session() as session:
        session.headers.update(headers)
        return list(iter_articles(session, biz, token, sleep_seconds, max_articles))


def main() -> None:
    args = parse_args()
    headers = build_headers(args.cookie)
    articles = fetch_articles(headers, args.biz, args.token, args.sleep, args.max)
    if not articles:
        raise SystemExit("未获取到文章，请检查 cookie/token 或 __biz 参数。")
    write_docx(articles, headers, args.output)
    print(f"已导出 {len(articles)} 篇文章到 {args.output}")


if __name__ == "__main__":
    main()
