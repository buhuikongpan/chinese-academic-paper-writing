"""
知网 GB/T 7714 引文导出工具。

原理：打开文献详情页 → 点击"引用"按钮（li.btn-quote）→ 抓取弹窗中的
GB/T 7714 引文文本（含 link.cnki.net 链接）。

关键设计（实测验证 2026-08）：
- headless=True 必触发知网点击验证码 → 必须用 headless=False（有头）
- 持久化用户目录 ~/.cnki_profile 保存验证码 cookie → 首次过验证码后长时间免验证
- 验证码出现时返回 need_verify=True，提示用户在弹出的窗口中手动完成
- 窗口用 --window-position 移出屏幕，减少对用户的打扰
"""

import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright

from cnki_mcp.profile_lock import PROFILE_LOCK

PROFILE_DIR = str(Path.home() / ".cnki_profile")
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
)

# 引文正则：以 [编号] 开头、含文献类型标识、含 link.cnki.net
CITATION_RE = re.compile(
    r"\[\d+\][^\n]{5,300}\[[JMDNC](?:/OL)?\][^\n]{5,400}link\.cnki\.net[^\s。]*\.?"
)

# 简化版：任何含 link.cnki.net 的 [ 开头行
LINE_RE = re.compile(r"^\[\d+\][^\n]*link\.cnki\.net[^\n]*", re.MULTILINE)


async def fetch_citation(url: str, wait_verify: int = 60) -> dict:
    """
    抓取知网文献的 GB/T 7714 引文。

    Args:
        url: 知网详情页 URL（search_cnki / get_paper_detail 返回的 url）
        wait_verify: 等待用户完成验证码的最长秒数

    Returns:
        {"citation": str} 成功
        {"isError": True, "need_verify": True, "error": ...} 需要人工验证码
    """
    # 与 download_paper 共用 ~/.cnki_profile，必须串行（Chromium 同一 user_data_dir 不能双开）
    async with PROFILE_LOCK:
        return await _fetch_citation_locked(url, wait_verify)


async def _fetch_citation_locked(url: str, wait_verify: int = 60) -> dict:
    if "cnki" not in url.lower():
        return {"isError": True, "error": "URL 必须是 CNKI 链接"}

    async with async_playwright() as pw:
        ctx = await pw.chromium.launch_persistent_context(
            PROFILE_DIR,
            headless=False,  # 关键：headless 必触发验证码
            user_agent=USER_AGENT,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-proxy-server",  # 强制直连：防止代理劫持导致跨境判定频繁验证码
                "--window-position=150,80",  # 窗口居中偏上，避免挤到屏幕左边不便操作
            ],
            viewport={"width": 1920, "height": 1080},  # 窗口调大，验证码更清晰易点
        )
        page = await ctx.new_page()
        try:
            await page.goto(url, timeout=60000, wait_until="domcontentloaded")

            # 等待页面加载；若出现"安全验证"，等待用户手动完成
            for _ in range(max(int(wait_verify / 2), 5)):
                await page.wait_for_timeout(2000)
                title = await page.title()
                if title.strip() and "安全验证" not in title:
                    break
            else:
                return {
                    "isError": True,
                    "need_verify": True,
                    "error": (
                        "知网触发了安全验证（验证码）。已弹出浏览器窗口，"
                        "请在窗口中手动完成验证后重试本工具。验证通过后会记住登录态，"
                        "一段时间内不再要求验证。"
                    ),
                }
            await page.wait_for_timeout(2000)

            # 关闭"跨境访问"等弹窗（点"取消启用"）
            for _ in range(3):
                try:
                    el = page.locator("text=取消启用").first
                    if await el.count() > 0 and await el.is_visible():
                        await el.click()
                        await page.wait_for_timeout(800)
                except Exception:
                    pass

            # 点击"引用"按钮
            btn = page.locator("li.btn-quote").first
            if await btn.count() == 0:
                return {
                    "isError": True,
                    "error": "未找到'引用'按钮（知网页面结构可能已变更）",
                }
            await btn.click()
            await page.wait_for_timeout(4000)

            # 方案：点击弹窗内的"复制"按钮 → 读 Windows 剪贴板（比 DOM 提取可靠）
            copy_btn = page.locator("text=复制").first
            if await copy_btn.count() > 0:
                try:
                    await copy_btn.click()
                    await page.wait_for_timeout(800)
                except Exception:
                    pass

            import win32clipboard as cb
            clip_text = ""
            for _ in range(3):  # 重试读取（剪贴板异步写入）
                try:
                    cb.OpenClipboard()
                    try:
                        clip_text = cb.GetClipboardData()
                    finally:
                        cb.CloseClipboard()
                    if clip_text and "[" in clip_text:
                        break
                except Exception:
                    pass
                await page.wait_for_timeout(500)

            citation = None
            if clip_text:
                clip_text = clip_text.strip()
                # 知网复制的可能是单条引文，也可能带编号
                m = re.search(r'\[\d+\][^\n]{5,500}', clip_text)
                if m:
                    citation = m.group(0).strip()
                elif re.search(r'\[[JMDNC](?:/OL)?\]', clip_text) and len(clip_text) < 500:
                    citation = clip_text
            if not citation:
                # 兜底：DOM 提取（textNode 遍历）
                pop = page.locator(".quote-pop").first
                if await pop.count() > 0:
                    texts = await pop.evaluate("""() => {
                        const walker = document.createTreeWalker(
                            document.querySelector('.quote-pop'), NodeFilter.SHOW_TEXT);
                        const out = [];
                        while (walker.nextNode()) {
                            const t = walker.currentNode.textContent.trim();
                            if (t) out.push(t);
                        }
                        return out;
                    }""")
                    for t in texts:
                        if re.match(r'^\[\d+\]', t) and re.search(r'\[[JMDNC](?:/OL)?\]', t) and len(t) < 500:
                            citation = t.strip()
                            break
                    if not citation:
                        for t in texts:
                            if ('link.cnki.net' in t or 'DOI:' in t) and len(t) < 500:
                                citation = t.strip()
                                break
            if not citation:
                return {
                    "isError": True,
                    "error": "已打开引用弹窗但未能提取到引文（复制或 DOM 提取均失败）",
                }
            return {"citation": citation}
        finally:
            await ctx.close()
