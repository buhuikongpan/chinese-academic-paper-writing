/**
 * wps_refresh_fields — WPS 文字 JS 宏：一键更新全文所有域
 * （目录 TOC / 交叉引用 REF / 题注 SEQ / 页码 PAGE 等）。
 *
 * 背景：WPS 的 COM 兼容层没有 Fields.Update 编程接口，但 WPS 宏（JSAPI）可以逐域
 * Update。与 tools/wps_cross_refs.py 生成的 REF 域配套：该工具已写 <w:updateFields/>，
 * 打开文档时一般会自动提示更新；若未提示或中途改动过编号，运行本宏一键全量刷新。
 *
 * 用法：
 *   1) WPS 文字 →「开发工具」→「WPS 宏」→「宏编辑器」
 *      （开发工具未显示：文件 → 选项 → 自定义功能区 → 勾选「开发工具」）；
 *   2) 新建模块，粘贴本文件全部内容；
 *   3) 点「运行」（或保存后从宏列表运行 wpsRefreshFields）。
 *
 * 兼容：WPS Office 个人版/专业版（JS 宏）；装了 VBA 插件的环境可用文末 VBA 版本。
 */

function wpsRefreshFields() {
    var doc = Application.ActiveDocument;
    if (!doc) {
        try { alert('没有打开的文档'); } catch (e) {}
        return;
    }
    var fields = doc.Fields;
    var total = fields.Count;
    var ok = 0;
    // 逐域更新：个别无效域失败不影响其余
    for (var i = 1; i <= total; i++) {
        try {
            fields.Item(i).Update();
            ok++;
        } catch (e) {
            /* 跳过损坏/无法计算的域 */
        }
    }
    // 目录域已随 Fields 更新，重新分页保证页码一致
    try { doc.Repaginate(); } catch (e) {}
    try { doc.Save(); } catch (e) {}

    var msg = '已更新域：' + ok + '/' + total;
    try { alert(msg + '\n（目录、交叉引用、图/表/公式编号）'); } catch (e) { /* 无弹窗 API */ }
}

// —— 运行（在宏编辑器中点「运行」即执行）——
wpsRefreshFields();

/* ------------------------------------------------------------------
 * VBA 版本（WPS 安装 VBA 插件 / Microsoft Word 均可用）
 * 在 VBA 编辑器插入模块：
 *
 * Sub RefreshAllFields()
 *     Dim f As Field
 *     For Each f In ActiveDocument.Fields
 *         f.Update
 *     Next f
 *     ActiveDocument.Repaginate
 *     ActiveDocument.Save
 *     MsgBox "已更新全部域"
 * End Sub
 * ------------------------------------------------------------------ */