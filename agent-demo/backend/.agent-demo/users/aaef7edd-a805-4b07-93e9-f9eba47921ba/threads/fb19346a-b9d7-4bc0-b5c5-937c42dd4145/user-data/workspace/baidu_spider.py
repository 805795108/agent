"""
百度搜索结果爬虫
=================
功能：搜索关键词，提取搜索结果（标题、链接、摘要）
支持：分页、结果导出（JSON/CSV）、请求重试、User-Agent 轮换
"""

import requests
import time
import json
import csv
import re
import random
import logging
from urllib.parse import quote, urlparse, parse_qs
from typing import Optional

# 尝试导入 BeautifulSoup，若未安装则提示
try:
    from bs4 import BeautifulSoup
except ImportError:
    print("❌ 缺少依赖：请先安装 beautifulsoup4")
    print("   pip install beautifulsoup4 requests")
    exit(1)

# ==================== 配置 ====================

# 常见 User-Agent 池（随机轮换，降低被识别风险）
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
]

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ==================== 核心爬虫类 ====================

class BaiduSpider:
    """百度搜索结果爬虫"""

    BASE_URL = "https://www.baidu.com/s"
    HEADERS_TEMPLATE = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
    }

    def __init__(self, delay: float = 2.0, timeout: int = 15, max_retries: int = 3):
        """
        :param delay: 请求间隔（秒），避免被限流
        :param timeout: 请求超时时间
        :param max_retries: 单次请求最大重试次数
        """
        self.delay = delay
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()
        self._set_random_headers()

    def _set_random_headers(self):
        """设置随机 User-Agent"""
        headers = self.HEADERS_TEMPLATE.copy()
        headers["User-Agent"] = random.choice(USER_AGENTS)
        self.session.headers.update(headers)

    def _rotate_user_agent(self):
        """轮换 User-Agent"""
        self.session.headers["User-Agent"] = random.choice(USER_AGENTS)

    def _extract_real_url(self, baidu_link: str) -> str:
        """
        百度搜索结果中的链接通常是跳转链接，尝试提取真实 URL。
        例如：http://www.baidu.com/link?url=xxx 或 https://www.baidu.com/link?url=xxx
        """
        # 尝试从百度跳转链接中提取真实 URL
        parsed = urlparse(baidu_link)
        if "baidu.com" in parsed.netloc and "link" in parsed.path:
            # 尝试从 URL 参数中提取
            if "wd=" in baidu_link:
                # 有时真实 url 编码在 wd 参数里
                wd = parse_qs(parsed.query).get("wd", [None])[0]
                if wd:
                    return wd
            # 否则返回原始链接
            return baidu_link
        return baidu_link

    def _parse_results(self, html: str) -> list[dict]:
        """
        解析百度搜索结果页 HTML，提取标题、链接、摘要。

        百度搜索结果的结构会变动，这里使用多种选择器兜底。
        """
        soup = BeautifulSoup(html, "html.parser")
        results = []

        # 百度搜索结果通常放在以下容器中（按优先级）
        result_selectors = [
            {"container": "div.result", "title": "h3 a", "summary": "div.c-abstract"},
            {"container": "div.c-container", "title": "h3 a", "summary": "span.content-right_8Zs40"},
            {"container": "div.result-op", "title": "h3 a", "summary": "div.c-abstract"},
            {"container": "div[class*='result']", "title": "h3 a", "summary": "[class*='abstract']"},
        ]

        for selector in result_selectors:
            containers = soup.select(selector["container"])
            if containers:
                log.info(f"✅ 使用选择器 '{selector['container']}' 找到 {len(containers)} 个结果容器")
                for container in containers:
                    # 提取标题和链接
                    title_tag = container.select_one(selector["title"])
                    if not title_tag:
                        continue
                    title = title_tag.get_text(strip=True)
                    if not title:
                        continue

                    # 提取链接
                    href = title_tag.get("href", "")
                    if href.startswith("//"):
                        href = "https:" + href
                    elif href.startswith("/"):
                        href = "https://www.baidu.com" + href
                    real_url = self._extract_real_url(href)

                    # 提取摘要
                    summary_tag = container.select_one(selector["summary"])
                    summary = summary_tag.get_text(strip=True) if summary_tag else ""

                    # 提取网站来源（百度通常在链接旁显示来源域名）
                    source_tag = container.select_one("span[class*='site']") or \
                                 container.select_one("a.c-showurl") or \
                                 container.select_one("span.c-color-gray")
                    source = source_tag.get_text(strip=True) if source_tag else ""

                    results.append({
                        "title": title,
                        "url": real_url,
                        "summary": summary[:300],  # 截取摘要
                        "source": source,
                    })
                break  # 使用找到的第一个有效选择器

        # 如果上述特定选择器都失效，使用通用兜底方案
        if not results:
            log.info("🔄 特定选择器失效，使用通用兜底方案...")
            for item in soup.select("h3"):
                link = item.find("a")
                if not link:
                    continue
                title = link.get_text(strip=True)
                href = link.get("href", "")
                if not title or not href:
                    continue
                # 找随后的摘要文本
                summary_tag = item.find_next(["div", "span"], class_=lambda c: c and "abstract" in str(c).lower()) \
                    if False else None
                # 简单摘取后面的文字块
                summary = ""
                sibling = item.find_next_sibling()
                if sibling:
                    summary = sibling.get_text(strip=True)[:200]

                results.append({
                    "title": title,
                    "url": self._extract_real_url(href),
                    "summary": summary,
                    "source": "",
                })

        return results

    def search(self, keyword: str, num_pages: int = 1) -> list[dict]:
        """
        搜索关键词，返回结果列表。

        :param keyword: 搜索关键词
        :param num_pages: 爬取页数（每页约10条结果）
        :return: 结果列表 [{title, url, summary, source}, ...]
        """
        all_results = []
        log.info(f"🔍 开始搜索: 「{keyword}」, 共 {num_pages} 页")

        for page in range(num_pages):
            pn = page * 10  # 百度分页参数：pn=0 第一页，pn=10 第二页...
            params = {"wd": keyword, "pn": pn}
            log.info(f"📄 正在爬取第 {page + 1} 页 (pn={pn})...")

            html = self._request_with_retry(self.BASE_URL, params=params)

            if not html:
                log.error(f"❌ 第 {page + 1} 页获取失败，跳过")
                continue

            results = self._parse_results(html)
            log.info(f"   → 解析到 {len(results)} 条结果")

            all_results.extend(results)

            # 页间等待，降低被封风险
            if page < num_pages - 1:
                wait_time = self.delay + random.uniform(0.5, 1.5)
                log.info(f"⏳ 等待 {wait_time:.1f} 秒后爬取下一页...")
                time.sleep(wait_time)

        # 去重（相同 URL 只保留一条）
        seen_urls = set()
        unique_results = []
        for r in all_results:
            if r["url"] not in seen_urls:
                seen_urls.add(r["url"])
                unique_results.append(r)

        log.info(f"🎯 爬取完成！共获取 {len(unique_results)} 条唯一结果（去重前 {len(all_results)} 条）")
        return unique_results

    # ————— 封装带 params 的重试方法 —————

    def _request_with_retry(self, url: str, params: dict = None) -> Optional[str]:
        """带重试的 GET 请求（支持 params）"""
        for attempt in range(1, self.max_retries + 1):
            try:
                self._rotate_user_agent()
                resp = self.session.get(url, params=params, timeout=self.timeout)
                resp.encoding = "utf-8"

                if resp.status_code == 200:
                    return resp.text
                elif resp.status_code == 403:
                    log.warning(f"⚠️ 被拒绝访问 (403)，第 {attempt} 次重试...")
                elif resp.status_code == 302:
                    log.warning(f"⚠️ 被重定向 (302)，可能是触发了验证码，第 {attempt} 次重试...")
                else:
                    log.warning(f"⚠️ HTTP {resp.status_code}，第 {attempt} 次重试...")

            except requests.exceptions.Timeout:
                log.warning(f"⏱️ 请求超时，第 {attempt} 次重试...")
            except requests.exceptions.ConnectionError:
                log.warning(f"🔌 连接错误，第 {attempt} 次重试...")
            except Exception as e:
                log.warning(f"❌ 未知错误: {e}，第 {attempt} 次重试...")

            time.sleep(self.delay * attempt)

        return None


# ==================== 导出工具函数 ====================

def export_to_json(results: list[dict], filepath: str):
    """导出为 JSON 文件"""
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    log.info(f"📦 已导出 JSON: {filepath}")


def export_to_csv(results: list[dict], filepath: str):
    """导出为 CSV 文件"""
    if not results:
        log.warning("⚠️ 无数据可导出")
        return
    with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "url", "summary", "source"])
        writer.writeheader()
        writer.writerows(results)
    log.info(f"📦 已导出 CSV: {filepath}")


def print_results(results: list[dict]):
    """在终端友好打印结果"""
    print("\n" + "=" * 70)
    print(f"📋 共 {len(results)} 条搜索结果")
    print("=" * 70)
    for i, r in enumerate(results, 1):
        print(f"\n{'─' * 70}")
        print(f"  #{i}  {r['title']}")
        if r.get("source"):
            print(f"  📍 来源: {r['source']}")
        print(f"  🔗 {r['url']}")
        if r.get("summary"):
            summary = r["summary"][:150]
            print(f"  📝 {summary}{'...' if len(r['summary']) > 150 else ''}")
    print(f"\n{'=' * 70}\n")


# ==================== 主函数 ====================

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="百度搜索结果爬虫",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  python baidu_spider.py -k "Python教程"
  python baidu_spider.py -k "人工智能" -p 3 --csv results.csv
  python baidu_spider.py -k "机器学习" -o data.json
        """,
    )
    parser.add_argument("-k", "--keyword", required=True, help="搜索关键词")
    parser.add_argument("-p", "--pages", type=int, default=1, help="爬取页数（默认: 1）")
    parser.add_argument("-d", "--delay", type=float, default=2.0, help="请求间隔秒数（默认: 2.0）")
    parser.add_argument("-o", "--output", default="", help="导出 JSON 文件路径")
    parser.add_argument("--csv", default="", help="导出 CSV 文件路径")
    parser.add_argument("--no-print", action="store_true", help="不在终端打印结果")

    args = parser.parse_args()

    # 创建爬虫
    spider = BaiduSpider(delay=args.delay)

    # 开始爬取
    results = spider.search(args.keyword, num_pages=args.pages)

    # 打印结果
    if not args.no_print and results:
        print_results(results)

    # 导出 JSON
    if args.output:
        export_to_json(results, args.output)

    # 导出 CSV
    if args.csv:
        export_to_csv(results, args.csv)

    # 无导出参数时，默认保存 JSON 到当前目录
    if not args.output and not args.csv and results:
        default_path = f"baidu_{args.keyword[:10]}.json"
        export_to_json(results, default_path)
        print(f"💡 结果已默认保存至: {default_path}")


if __name__ == "__main__":
    main()
