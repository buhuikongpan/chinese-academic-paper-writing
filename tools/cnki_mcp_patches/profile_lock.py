# -*- coding: utf-8 -*-
"""
持久化 profile 互斥锁。

Chromium 的 user_data_dir 不能双开（会报 ProcessSingleton 锁冲突）。
export_gbt7714 与 download_paper 共用 ~/.cnki_profile，必须串行访问。
"""

import asyncio

PROFILE_LOCK = asyncio.Lock()
