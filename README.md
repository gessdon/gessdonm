# WeChat Official Account → Word Exporter

这个仓库提供一个可运行的示例脚本与一个简单的前端页面，用于自动获取公众号历史文章并打包为 Word 文件。

> **合规提示**：公众号历史文章接口需要登录态（Cookie/Token），仅适用于你有权限访问的账号。

## 设计思路

1. **获取文章列表**
   - 通过公众号历史页的 `__biz` 参数与 `token`，调用 `https://mp.weixin.qq.com/mp/profile_ext?action=getmsg` 获取历史文章 JSON 列表。
   - 需要携带有效的登录 Cookie（从浏览器开发者工具中复制）。

2. **抓取文章正文**
   - 遍历文章 URL，下载 HTML。
   - 从 `div#js_content` 提取正文段落。

3. **输出 Word 文件**
   - 使用 `python-docx` 写入文章标题、原文链接和正文。
   - 每篇文章末尾插入分页符。

## 使用方式

### 命令行运行

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python tools/wechat_to_docx.py \
  --biz "你的__biz" \
  --token "你的token" \
  --cookie "你的完整Cookie" \
  --output wechat_articles.docx
```

### 前端页面运行

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python app.py
```

打开 `http://localhost:8000`，填写 `__biz`、`token`、`Cookie`，点击按钮即可下载 Word。

### 获取参数提示

1. 登录公众号后台或打开公众号历史页。
2. 打开浏览器开发者工具（Network）。
3. 刷新页面，找到 `profile_ext?action=getmsg` 请求。
4. 复制请求中的 `__biz`、`token` 和 `Cookie`。

## 注意事项

- `Cookie/Token` 会过期，需要重新获取。
- 建议设置请求间隔，避免触发风控。
- 仅在有合法授权的情况下使用。

## 未来改进方向

- 支持断点续传与去重。
- 将图片下载并嵌入 Word。
- 适配批量账号或自动刷新 token。
