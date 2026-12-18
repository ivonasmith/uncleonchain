# HYPE V2.2 公开站合规走查与发布前门禁清单

## 1. 硬性红线（全站统一）
1. **零买卖指令词**：全站正文、卡片标题、API JSON 均不得出现「建议买入 / 严禁追买 / 抄底价 / 卖出价 / 止盈价 / 无条件清仓 / 建议建仓」。一律使用客观状态词（如「历史大回撤观察带」「一年期现金流基档」「高于牛档情景」）。
2. **零仓位与个人持仓字段**：禁止输出 `position_pct`、`allocation_pct`、`target_weight` 或个人持仓 COI 盘问段落；仅保留中立的「独立性与免责声明」。
3. **门禁与下沿硬约束**：
   * 门禁字段统一用 `gate_status: "PASS" | "LIMITED" | "BLOCKING"`，当前为 `LIMITED`。
   * 只要 `per_asset_liability_coverage == null`，前端必须强制 `floor_render: false`，严禁把 `$13.09` 渲染成「硬地板」。
4. **标签与引用干净**：正文中严禁残留 `[cite: ...]`、HTML TODO 注释、`【持有/未持有】` 或空白链接占位符。

## 2. 发布前一键 grep 校验命令（Pass 条件：Exit Code 1，零命中）
```bash
grep -rnE "(position_pct|allocation_pct|target_weight|建议买入|严禁买入|严禁追买|建议卖出|抄底价|止盈价|无条件清仓|投委会|IC Executive|\[cite:|【持有|填写来源|supercexy\.gitbook\.io)" \
  hype_dashboard_baseline_v2.2.json \
  hype_v2.2_validation_output.json \
  hype_v2.2_report_publish_edition.md
```
