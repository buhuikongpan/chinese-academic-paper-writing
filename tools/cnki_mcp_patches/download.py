# -*- coding: utf-8 -*-
"""
CNKI 全文下载（PDF / CAJ）+ 元数据抽取。

实测事实（2026-08，知网当前前端 kns.cnki.net/kcms2）：
1. 下载按钮：`a#pdfDown`（PDF）、`a#cajDown`（CAJ），父节点 `li.btn-dlpdf` / `li.btn-dlcaj`。
2. 两个按钮的 href 都指向 `https://bar.cnki.net/bar/download/order?id=...`，**不能直接 GET**：
   服务端校验来源，直接请求会 302 到 `bar/ErrorMsg.html?ErrMsg=来源应用不正确(01)`。
   → 必须真实点击按钮，由页面自身发起下载请求。
3. 无登录态时点击会**新开页跳** `login.cnki.net/login/?platform=nxgp&returnUrl=<回跳地址>`。
   本模块检测到后等待用户在该窗口内完成登录，登录成功自动重试下载。
4. 登录态存在持久化 profile `~/.cnki_profile`（与 export_gbt7714 共用同一目录），
   登录一次长期免登。同一 user_data_dir 不能双开 → 用 PROFILE_LOCK 串行化。
"""

import asyncio
import json
import random
import re
import time
import urllib.parse
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

from playwright.async_api import BrowserContext, Page, async_playwright

from cnki_mcp.profile_lock import PROFILE_LOCK

PROFILE_DIR = str(Path.home() / ".cnki_profile")
DEFAULT_OUT_DIR = Path.home() / "Downloads" / "cnki_papers"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
)

# 文件名非法字符（Windows）
_ILLEGAL = re.compile(r'[\\/:*?"<>|\r\n\t]+')
# 文件下载成功后的 URL 特征
_FILE_URL_RE = re.compile(r"\.(pdf|caj|kdh|nh)(?:\?|$)", re.I)
# 合法的知网链接（必须是 *.cnki.net 域名，不能只看字符串里有没有 "cnki"）
_CNKI_URL_RE = re.compile(r"^https?://([\w\-]+\.)*cnki\.net(?:[:/?#]|$)", re.I)

# prefer_fmt 取值 → 按钮优先序列
_BTN_SEQ = {
    "pdf": ["#pdfDown"],
    "caj": ["#cajDown"],
    "auto": ["#pdfDown", "#cajDown"],
}

_MIN_VALID_BYTES = 10 * 1024  # 文件头正常但体积异常小时的兑底阈值


# ==================== 小工具 ====================


def _sniff_file(path: Path) -> str:
    """看文件头判断真实类型：pdf / caj / html / unknown"""
    try:
        with open(path, "rb") as f:
            head = f.read(512)
    except Exception:
        return "unknown"
    low = head.lower()
    if head.startswith(b"%PDF"):
        return "pdf"
    if head.startswith(b"CAJ") or head[:2] in (b"HN", b"KD"):
        return "caj"
    if b"<html" in low or b"<!doctype" in low or b"<head" in low:
        return "html"
    return "unknown"



def safe_filename(name: str, maxlen: int = 90) -> str:
    """清洗为合法文件名"""
    s = _ILLEGAL.sub("_", (name or "").strip()).strip(" ._")
    return (s[:maxlen] or "cnki_paper").rstrip(" ._")


def _unique_path(p: Path) -> Path:
    """同名文件自动加序号，避免覆盖"""
    if not p.exists():
        return p
    i = 2
    while True:
        cand = p.with_name(f"{p.stem}_{i}{p.suffix}")
        if not cand.exists():
            return cand
        i += 1


def _safe_url(p: Page) -> str:
    try:
        return p.url or ""
    except Exception:
        return ""


def _is_logged_in(cookies: list[dict]) -> bool:
    """从 cookie 判断登录态。

    知网登录后会写 `.cnki.net/Ecp_LoginStuts`，值为 JSON（实测）：
        {"IsAutoLogin":false,"UserName":"DX0437","ShowName":"哈尔滨工程大学",
         "UserType":"bk","BShowName":"","r":"xouDGB","Members":[]}
    注意：**没有 Login 字段**，判据是 UserName 非空（匿名时为 guest/空）。
    未登录时这个 cookie 根本不存在。
    """
    for c in cookies:
        if c.get("name") != "Ecp_LoginStuts":
            continue
        raw = c.get("value") or ""
        if not raw:
            return False
        val = urllib.parse.unquote(raw)
        try:
            data = json.loads(val)
        except Exception:
            # 兼容旧格式（非 JSON）
            return '"Login":"false"' not in val.replace(" ", "")
        uname = str(data.get("UserName") or "").strip()
        if not uname:
            return False
        return uname.lower() not in ("guest", "anonymous", "匿名用户")
    return False


# ==================== 详情页读取 ====================


async def _read_meta(page: Page, url: str) -> dict:
    """从当前详情页读著录信息（比 PDF 内嵌元数据可靠，少一次导航）"""
    meta: dict[str, Any] = {
        "url": url, "title": "", "authors": [], "source": "",
        "year": "", "volume": "", "issue": "", "pages": "", "doi": "",
    }

    # 标题：知网 h1 里混有隐藏节点（"附视频"标签 + 大段空白），取最长那个再清洗
    try:
        raw = await page.evaluate("""() => {
          const hs = [...document.querySelectorAll('.wx-tit h1')];
          if (!hs.length) return '';
          const h = hs.sort((a, b) => b.textContent.length - a.textContent.length)[0];
          return h.textContent || '';
        }""")
        t = re.sub(r"\s+", " ", (raw or "")).strip()
        t = re.sub(r"\s*(附视频|附音频|附PPT|附课件|附图表)$", "", t).strip()
        meta["title"] = t
    except Exception:
        pass

    # 作者：去掉 <sup> 角标，过滤机构条目
    try:
        names = await page.evaluate("""() => {
          const h = document.querySelector('h3.author');
          if (!h) return [];
          return [...h.querySelectorAll('a')].map(a => {
            const c = a.cloneNode(true);
            c.querySelectorAll('sup').forEach(x => x.remove());
            return (c.textContent || '').trim();
          });
        }""")
        clean: list[str] = []
        _ORG_KEYS = ("大学", "学院", "研究所", "研究院", "实验室", "公司",
                     "协会", "集团", "医院", "中心", "有限", "股份")
        for n in names or []:
            n = re.sub(r"[\d,，;；\s]+", "", n or "").strip()
            if not n or len(n) > 15:
                continue
            if re.match(r"^\d+\.", n) or any(k in n for k in _ORG_KEYS):
                continue
            clean.append(n)
        meta["authors"] = clean
    except Exception:
        pass

    try:
        loc = page.locator('div.top-tip a[href*="navi.cnki.net"]')
        if await loc.count() > 0:
            meta["source"] = (await loc.first.text_content() or "").strip().rstrip(" .")
    except Exception:
        pass

    # 年/卷(期):页码 —— top-tip 实际文本形如：
    #   "机床与液压 . 2026 ,54 (21) : 57-66 查看该刊数据库收录来源"
    # 网络首发的文献没有这一段，字段保持为空（正确行为，不要虚构卷期页码）。
    try:
        tt = await page.inner_text("div.top-tip")
        m = re.search(
            r"((?:19|20)\d{2})\s*,?\s*(\d+)?\s*\(\s*([\w\-]+)\s*\)\s*[:：]\s*([\w\-–—+]+)",
            tt,
        )
        if m:
            meta["year"] = m.group(1)
            meta["volume"] = m.group(2) or ""
            meta["issue"] = m.group(3)
            meta["pages"] = m.group(4)
        else:
            # 无期的情形：2026, 54: 57-66
            m2 = re.search(r"((?:19|20)\d{2})\s*,\s*(\d+)\s*[:：]\s*([\w\-–—+]+)", tt)
            if m2:
                meta["year"] = m2.group(1)
                meta["volume"] = m2.group(2)
                meta["pages"] = m2.group(3)
    except Exception:
        pass

    try:
        lis = page.locator("li.top-space")
        for i in range(await lis.count()):
            text = (await lis.nth(i).text_content() or "").strip()
            if "DOI" in text:
                meta["doi"] = text.replace("DOI", "").replace("：", "").replace(":", "").strip()
                break
    except Exception:
        pass

    return meta


async def _open_detail(page: Page, url: str) -> Optional[str]:
    """打开详情页；返回 None 表示成功，否则返回错误信息"""
    try:
        await page.goto("https://www.cnki.net/", wait_until="domcontentloaded", timeout=30_000)
        await asyncio.sleep(random.uniform(0.8, 1.5))
        if len(await page.content()) < 200:
            return "知网首页返回空页面（可能触发反爬 418），请检查网络或代理"
        await page.goto(url, wait_until="domcontentloaded", timeout=45_000)
        await asyncio.sleep(random.uniform(1.5, 2.5))
        return None
    except Exception as e:
        return f"页面打开失败: {e}"


# ==================== 点击 → 捕获下载 ====================


async def _click_and_capture(
    ctx: BrowserContext,
    page: Page,
    selector: str,
    timeout: int = 45,
    wait_login: int = 180,
    log: Optional[Callable[[str], Any]] = None,
) -> dict:
    """
    点击下载按钮并捕获结果。

    返回：
      {"download": Download}          —— 浏览器已接管下载流
      {"file_url": str}               —— 新页面直出文件，需用 request 抓取
      {"need_login": True, ...}       —— 登录未完成
      {"isError": True, "error": str}
    """
    cap: dict[str, Any] = {"download": None, "pages": []}

    def _on_download(d):
        if cap["download"] is None:
            cap["download"] = d

    def _on_page(p: Page):
        cap["pages"].append(p)
        try:
            p.on("download", _on_download)
        except Exception:
            pass

    page.on("download", _on_download)
    ctx.on("page", _on_page)

    try:
        btn = page.locator(selector).first
        if await btn.count() == 0:
            return {"isError": True, "error": "页面无该下载按钮（可能无全文权限或页面结构改版）"}
        try:
            await btn.click(timeout=15_000)
        except Exception:
            # 遮罩/不可见时退回 JS 点击
            await page.evaluate("s => { const e = document.querySelector(s); if (e) e.click(); }", selector)

        deadline = time.time() + timeout
        login_seen = False
        login_deadline: Optional[float] = None

        while time.time() < deadline:
            if cap["download"] is not None:
                return {"download": cap["download"], "logged_in": login_seen}

            urls = [_safe_url(page)] + [_safe_url(p) for p in cap["pages"]]
            for u in urls:
                if not u:
                    continue
                if "login.cnki.net" in u:
                    if not login_seen:
                        login_seen = True
                        login_deadline = time.time() + wait_login
                        deadline = max(deadline, login_deadline)
                        if log:
                            await log(
                                f"登录态失效：已在浏览器窗口打开知网登录页，"
                                f"请在 {wait_login} 秒内完成登录（登录后会自动继续下载）"
                            )
                    elif login_deadline and time.time() > login_deadline:
                        return {
                            "need_login": True,
                            "login_url": u,
                            "error": "知网要求登录后才能下载全文，登录未在等待时限内完成。"
                                     "请在有头浏览器窗口内登录一次（cookie 会存入 "
                                     "~/.cnki_profile），之后重试即可。",
                        }
                    break
                if _FILE_URL_RE.search(u):
                    return {"file_url": u, "logged_in": login_seen}

            await asyncio.sleep(1)

        if login_seen:
            return {
                "need_login": True,
                "error": "等待知网登录超时。请先在浏览器窗口内完成登录，再重试下载。",
            }
        if cap["pages"]:
            seen = ", ".join(_safe_url(p)[:80] for p in cap["pages"] if _safe_url(p))
            return {"isError": True, "error": f"点击后未捕获到文件下载，新开页面：{seen}"}
        return {
            "isError": True,
            "error": "点击下载后 45 秒内未捕获到文件流（可能无全文权限、或知网前端已改版）",
        }

    except Exception as e:
        return {"isError": True, "error": f"下载过程异常: {e}"}
    finally:
        try:
            page.remove_listener("download", _on_download)
        except Exception:
            pass
        try:
            ctx.remove_listener("page", _on_page)
        except Exception:
            pass


async def _save_download(captured: dict, ctx: BrowserContext, out_dir: Path,
                         base_name: str, referer: str) -> dict:
    """把捕获到的下载落盘，返回 {path, bytes, fmt}"""
    out_dir.mkdir(parents=True, exist_ok=True)

    dl = captured.get("download")
    if dl is not None:
        suggested = (dl.suggested_filename or "").strip()
        ext = Path(suggested).suffix.lower() or ".pdf"
        target = _unique_path(out_dir / f"{safe_filename(base_name)}{ext}")
        try:
            await dl.save_as(str(target))
        except Exception as e:
            return {"isError": True, "error": f"保存文件失败: {e}"}
        size = target.stat().st_size
        fmt = ext.lstrip(".").lower()
    else:
        file_url = captured.get("file_url") or ""
        m = _FILE_URL_RE.search(file_url)
        ext = f".{m.group(1).lower()}" if m else ".pdf"
        target = _unique_path(out_dir / f"{safe_filename(base_name)}{ext}")
        try:
            r = await ctx.request.get(
                file_url,
                headers={"referer": referer, "user-agent": USER_AGENT},
                timeout=180_000,
            )
            if r.status != 200:
                return {"isError": True, "error": f"抓取文件 HTTP {r.status}"}
            body = await r.body()
        except Exception as e:
            return {"isError": True, "error": f"抓取文件失败: {e}"}
        target.write_bytes(body)
        size = len(body)
        fmt = ext.lstrip(".").lower()

    kind = _sniff_file(target)
    if kind == "html":
        try:
            target.unlink()
        except Exception:
            pass
        return {
            "isError": True,
            "error": "下载到的是 HTML 页面而不是文件正文（常见原因：无全文权限、"
                     "需要登录、如网频控拦截）。已删除。",
        }
    if kind == "unknown" and size < _MIN_VALID_BYTES:
        try:
            target.unlink()
        except Exception:
            pass
        return {
            "isError": True,
            "error": f"文件仅 {size} 字节且不是有效 PDF/CAJ，疑似错误页（已删除）",
        }

    return {"path": str(target), "bytes": size, "format": fmt, "sniffed": kind}


# ==================== 浏览器启动（统一入口） ====================


async def _launch_context(pw) -> BrowserContext:
    """固定用有头 + 持久化 profile：知网登录、验证码、下载授权都需要真实手势与 cookie。"""
    return await pw.chromium.launch_persistent_context(
        PROFILE_DIR, headless=False, user_agent=USER_AGENT,
        args=[
            "--disable-blink-features=AutomationControlled",
            "--no-proxy-server",
            "--window-position=150,80",
        ],
        viewport={"width": 1440, "height": 900},
        accept_downloads=True,
    )


# ==================== 对外：登录预检 ====================


async def check_login(timeout: int = 30) -> dict:
    """
    检查 ~/.cnki_profile 里是否持有知网登录态。

    未登录时抛出有头浏览器窗口停留在 login.cnki.net，供用户完成登录。
    """
    async with PROFILE_LOCK:
        async with async_playwright() as pw:
            ctx = await _launch_context(pw)
            try:
                page = await ctx.new_page()
                await page.goto("https://kns.cnki.net/", wait_until="domcontentloaded", timeout=40_000)
                await page.wait_for_timeout(2500)
                cookies = await ctx.cookies("https://kns.cnki.net")
                logged = _is_logged_in(cookies)
                return {
                    "logged_in": logged,
                    "profile": PROFILE_DIR,
                    "hint": "" if logged else
                        "尚未登录：请打开 https://kns.cnki.net/ 用学校账号或机构 IP 登录一次，"
                        "登录态会保存到 ~/.cnki_profile，之后下载/引文导出可长期免登。",
                }
            finally:
                await ctx.close()


# ==================== 对外：单篇下载 ====================


async def download_one(
    ctx: BrowserContext,
    url: str,
    out_dir: Path,
    prefer: str = "auto",
    timeout: int = 45,
    wait_login: int = 180,
    log: Optional[Callable[[str], Any]] = None,
) -> dict:
    """在已打开的 context 里下载一篇文献"""
    if not _CNKI_URL_RE.match((url or "").strip()):
        return {"isError": True, "url": url, "error": "URL 必须是知网（*.cnki.net）详情页链接"}

    prefer = (prefer or "auto").lower()
    if prefer not in _BTN_SEQ:
        prefer = "auto"
    candidates = _BTN_SEQ[prefer]

    page = await ctx.new_page()
    try:
        err = await _open_detail(page, url)
        if err:
            return {"isError": True, "url": url, "error": err}

        meta = await _read_meta(page, url)

        # 先看页面是否已登录（避免白点一次跳登录页）
        logged = _is_logged_in(await ctx.cookies("https://kns.cnki.net"))
        if not logged and wait_login <= 0:
            return {
                "isError": True, "url": url, "need_login": True,
                "error": "知网未登录，请先登录（download_paper 传 wait_login>0 可在弹窗中登录）",
            }

        last_err = ""
        for sel in candidates:
            if await page.locator(sel).count() == 0:
                continue
            captured = await _click_and_capture(
                ctx, page, sel, timeout=timeout, wait_login=wait_login, log=log
            )
            if captured.get("need_login"):
                return {"isError": True, "need_login": True, "url": url,
                        "error": captured.get("error", "需要登录知网")}

            if captured.get("isError"):
                last_err = captured.get("error", "")
                # 登录成功后原页面可能失效 → 重置一次再试
                if "登录" in last_err:
                    return {"isError": True, "need_login": True, "url": url, "error": last_err}
                continue

            saved = await _save_download(captured, ctx, out_dir, meta["title"] or "cnki_paper", url)
            if saved.get("isError"):
                last_err = saved["error"]
                continue

            return {
                "ok": True,
                "url": url,
                "path": saved["path"],
                "bytes": saved["bytes"],
                "format": saved["format"],
                "meta": meta,
            }

        return {
            "isError": True,
            "url": url,
            "error": last_err or "未找到可用的下载按钮（PDF/CAJ 均不可用）",
            "meta": meta,
        }
    finally:
        try:
            await page.close()
        except Exception:
            pass


# ==================== 对外：登录（专用 profile） ====================


async def login(
    wait_sec: int = 300,
    log: Optional[Callable[[str], Any]] = None,
) -> dict:
    """
    拉起有头浏览器停在知网，等用户完成登录，并把登录态写入 ~/.cnki_profile。

    ⚠️ 必须在**这个弹出的窗口**里登录：工具用的是独立的 Playwright Chromium
    用户目录（~/.cnki_profile），与用户日常用的 Chrome/Edge 完全隔离，
    在普通浏览器里登录不会被工具读到。
    """
    async with PROFILE_LOCK:
        async with async_playwright() as pw:
            ctx = await _launch_context(pw)
            try:
                page = await ctx.new_page()
                try:
                    await page.goto("https://kns.cnki.net/", wait_until="domcontentloaded", timeout=45_000)
                except Exception:
                    pass

                if log:
                    await log(
                        f"请在弹出的浏览器窗口中完成知网登录（学校机构账号/IP 认证），"
                        f"最长等 {wait_sec} 秒，登录成功后自动关闭。"
                    )

                deadline = time.time() + wait_sec
                while time.time() < deadline:
                    await asyncio.sleep(2)
                    try:
                        if _is_logged_in(await ctx.cookies("https://kns.cnki.net")):
                            await asyncio.sleep(3)  # 等 cookie 落盘
                            return {
                                "logged_in": True,
                                "profile": PROFILE_DIR,
                                "hint": "登录成功，登录态已保存，之后下载与引文导出无需再登。",
                            }
                    except Exception:
                        pass

                return {
                    "logged_in": False,
                    "profile": PROFILE_DIR,
                    "error": f"等待 {wait_sec} 秒仍未检测到知网登录态。"
                             "若无机构权限/未连校园网，登录本身无法完成——这是权限问题，不是工具问题。",
                }
            finally:
                await ctx.close()


# ==================== 对外：单篇下载（自带浏览器） ====================


async def download_single(
    url: str,
    out_dir: str = "",
    prefer: str = "auto",
    timeout: int = 45,
    wait_login: int = 180,
    log: Optional[Callable[[str], Any]] = None,
) -> dict:
    """独立下载一篇文献（自己启动/关闭浏览器）"""
    out = Path(out_dir).expanduser() if out_dir else DEFAULT_OUT_DIR
    async with PROFILE_LOCK:
        async with async_playwright() as pw:
            ctx = await _launch_context(pw)
            try:
                return await download_one(
                    ctx, url, out, prefer=prefer,
                    timeout=timeout, wait_login=wait_login, log=log,
                )
            finally:
                await ctx.close()


# ==================== 对外：批量下载 ====================


def _normalize_items(items: Any) -> list[dict]:
    """把 [url] / [{url,title}] / JSON 字符串 统一成 [{url,title}]"""
    if isinstance(items, str):
        import json
        try:
            items = json.loads(items)
        except Exception:
            return [{"url": items.strip(), "title": ""}]
    if isinstance(items, dict):
        items = items.get("papers") or items.get("urls") or [items]
    out: list[dict] = []
    for it in items or []:
        if isinstance(it, str):
            out.append({"url": it.strip(), "title": ""})
        elif isinstance(it, dict) and it.get("url"):
            out.append({"url": str(it["url"]).strip(), "title": str(it.get("title") or "")})
    return out


async def download_many(
    items: Any,
    out_dir: str = "",
    prefer: str = "auto",
    interval: tuple[float, float] = (8.0, 15.0),
    wait_login: int = 180,
    max_items: int = 50,
    log: Optional[Callable[[str], Any]] = None,
) -> dict:
    """
    批量下载。一次启动浏览器，逐篇下载，篇间随机间隔防风控。

    遇到登录失效会暂停等待用户在弹窗内登录；登录超时则剩余文献标记 skipped。
    """
    papers = _normalize_items(items)
    if not papers:
        return {"isError": True, "error": "未解析到任何文献 URL"}
    if len(papers) > max_items:
        if log:
            await log(f"文献数 {len(papers)} 超过 max_items={max_items}，仅处理前 {max_items} 篇")
        papers = papers[:max_items]

    out = Path(out_dir).expanduser() if out_dir else DEFAULT_OUT_DIR

    ok: list[dict] = []
    failed: list[dict] = []
    skipped: list[dict] = []
    login_blocked = False

    async with PROFILE_LOCK:
        async with async_playwright() as pw:
            ctx = await _launch_context(pw)
            try:
                for i, p in enumerate(papers, 1):
                    if login_blocked:
                        skipped.append({**p, "reason": "登录未完成，已跳过"})
                        continue
                    if log:
                        await log(f"[{i}/{len(papers)}] 下载: {(p['title'] or p['url'])[:50]}")
                    try:
                        res = await download_one(
                            ctx, p["url"], out, prefer=prefer,
                            wait_login=wait_login, log=log,
                        )
                    except Exception as e:
                        res = {"isError": True, "url": p["url"], "error": str(e)}

                    if res.get("ok"):
                        res["title"] = res.get("meta", {}).get("title") or p["title"]
                        ok.append(res)
                    elif res.get("need_login"):
                        login_blocked = True
                        skipped.append({**p, "reason": res.get("error", "需要登录")})
                    else:
                        failed.append({**p, "error": res.get("error", "未知错误")})

                    if i < len(papers) and not login_blocked:
                        gap = random.uniform(*interval)
                        if log:
                            await log(f"防风控休眠 {gap:.0f} 秒...")
                        await asyncio.sleep(gap)
            finally:
                await ctx.close()

    if log is not None:
        await asyncio.sleep(0)  # 让 log 队列刷新

    # 把失败/跳过项写成清单，方便换个网络环境时重跑
    pending = [
        {"url": it["url"], "title": it.get("title", ""), "reason": it.get("error", "下载失败")}
        for it in failed
    ] + [
        {"url": it["url"], "title": it.get("title", ""), "reason": it.get("reason", "已跳过")}
        for it in skipped
    ]
    pending_path = ""
    if pending:
        try:
            out.mkdir(parents=True, exist_ok=True)
            pth = out / "待下载清单.txt"
            lines = [
                f"# 知网待下载清单（{len(pending)} 篇）",
                "# 在有全文权限的环境（校园网 / 机构账号登录）重跑 download_papers 即可",
            ]
            for it in pending:
                lines.append(f"{it['url']}\t{it['title']}\t{it['reason']}")
            pth.write_text("\n".join(lines), encoding="utf-8")
            pending_path = str(pth)
        except Exception:
            pass

    return {
        "total": len(papers),
        "success": len(ok),
        "failed": len(failed),
        "skipped": len(skipped),
        "out_dir": str(out),
        "login_blocked": login_blocked,
        "pending_list": pending_path,
        "files": ok,
        "failures": failed,
        "skipped_items": skipped,
    }


# ==================== 对外：PDF 元数据抽取 ====================


def _extract_citation_hint(head: str) -> str:
    """
    从 PDF 首页抽「引用格式」。

    知网网络首发论文的 PDF 首页会印一段：
        题目： xxx / 作者： xxx / 收稿日期： xxx / 网络首发日期： xxx /
        引用格式： 作者.题名[J/OL].刊物,...
    这是官方给出的著录，比点"引用"按钮更隐蔽、不触发验证码，而且不需登录下载以外的操作。
    """
    if not head:
        return ""
    m = re.search(r"引用格式\s*[:：]\s*(.{10,900})", head, re.S)
    if not m:
        return ""
    s = re.split(
        r"\n\s*(?:收稿日期|网络首发|基金项目|作者简介|中图分类号|DOI|引用本文)",
        m.group(1),
    )[0]
    return re.sub(r"\s+", " ", s).strip()


def read_pdf_meta(path: str, head_chars: int = 600) -> dict:
    """
    读取本地 PDF 的元数据 + 首页文本（用于回填候选文献表 / 定位原句）。

    CAJ 文件无法解析，返回 note 提示。
    """
    p = Path(path).expanduser()
    if not p.exists():
        return {"isError": True, "error": f"文件不存在: {p}"}
    if p.suffix.lower() == ".caj":
        return {
            "ok": False, "path": str(p), "format": "caj",
            "note": "CAJ 为知网私有格式，无法直接解析；请用 CAJViewer 另存为 PDF 后再分析。",
        }
    if p.suffix.lower() != ".pdf":
        return {"isError": True, "error": f"不支持的文件类型: {p.suffix}"}

    try:
        from pypdf import PdfReader
    except Exception:
        return {"isError": True, "error": "缺少依赖 pypdf，请执行 pip install pypdf"}

    try:
        reader = PdfReader(str(p))
        info = reader.metadata or {}
        raw_head = ""
        if reader.pages:
            try:
                raw_head = reader.pages[0].extract_text() or ""
            except Exception:
                raw_head = ""
        return {
            "ok": True,
            "path": str(p),
            "format": "pdf",
            "pages": len(reader.pages),
            "bytes": p.stat().st_size,
            "pdf_title": str(info.get("/Title") or ""),
            "pdf_author": str(info.get("/Author") or ""),
            "creator": str(info.get("/Creator") or ""),
            "producer": str(info.get("/Producer") or ""),
            "citation_hint": _extract_citation_hint(raw_head[:3000]),
            "first_page_head": raw_head[:head_chars].strip(),
        }
    except Exception as e:
        return {"isError": True, "error": f"解析 PDF 失败: {e}"}
