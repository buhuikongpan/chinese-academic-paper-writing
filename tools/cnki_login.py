# -*- coding: utf-8 -*-
"""
知网专用登录窗口。

用法：
    python tools/cnki_login.py            # 默认等 300 秒
    python tools/cnki_login.py 600        # 自定义等待秒数

为什么要单独登录：
    cnki_mcp 用的是 Playwright 独立 Chromium 用户目录（~/.cnki_profile），
    与你日常用的 Chrome / Edge 完全隔离。在普通浏览器里登录的 cookie
    工具读不到，所以必须在**这个脚本弹出的窗口**里登录一次。
    登录态会持久化，之后下载全文、导出 GB/T 7714 引文都无需再登。
"""

import asyncio
import json
import sys

from cnki_mcp.download import login


async def main() -> int:
    wait = int(sys.argv[1]) if len(sys.argv) > 1 else 300

    async def log(msg: str) -> None:
        print("  [log]", msg, flush=True)

    res = await login(wait_sec=wait, log=log)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if res.get("logged_in") else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
