# -*- coding: utf-8 -*-
"""目录/域自动刷新（toc_refresher）。

用法：python toc_refresher.py <docx路径>
探测顺序：Microsoft Word COM -> WPS COM -> LibreOffice headless。
均不可用则提示用户手动「Ctrl+A → F9」。
目标环境为 WPS 时勿依赖交叉引用（WPS 兼容层不支持 InsertCrossReference），
本脚本仅负责刷新 TOC/REF 域与重排版。
"""
import sys, os


def _try_com(path, progids):
    try:
        import win32com.client as win32
    except Exception:
        return None
    app = None
    for prog in progids:
        try:
            app = win32.DispatchEx(prog)
            break
        except Exception:
            continue
    if app is None:
        return None
    app.Visible = False
    app.DisplayAlerts = 0
    d = app.Documents.Open(path)
    try:
        if d.TablesOfContents.Count > 0:
            d.TablesOfContents(1).Update()
        d.Fields.Update()
        d.Repaginate()
        d.Save()
        print('目录页码已刷新:', prog)
        return True
    finally:
        d.Close(False)
        try:
            app.Quit()
        except Exception:
            pass


def _try_libreoffice(path):
    import shutil, subprocess
    so = shutil.which('soffice') or shutil.which('libreoffice')
    if not so:
        return None
    try:
        r = subprocess.run([so, '--headless', '--convert-to', 'docx', '--outdir',
                            os.path.dirname(os.path.abspath(path)), path],
                           capture_output=True, timeout=180)
        print('LibreOffice headless 转换完成（域名在其中刷新）:', os.path.basename(path))
        return True
    except Exception as e:
        print('LibreOffice 刷新失败:', e)
        return False


def refresh_docx(path):
    if not os.path.exists(path):
        print('文件不存在:', path)
        return False
    if _try_com(path, ['Word.Application', 'KWPS.Application']):
        return True
    print('未检测到 Word/WPS COM，尝试 LibreOffice headless…')
    if _try_libreoffice(path):
        return True
    print('均不可用。请在 Word/WPS 中打开文档 -> 右键目录 -> 更新域，或 Ctrl+A -> F9。')
    return False


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('用法: python toc_refresher.py <docx路径>')
        sys.exit(1)
    refresh_docx(sys.argv[1])
