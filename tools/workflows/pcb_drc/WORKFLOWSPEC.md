# WORKFLOWSPEC：wf.pcb.drc

- 目的：对 `.brd` 副本跑 Cadence 批处理 DRC，产出可复跑、可审计的 DRC 证据。
- 输入：`--brd <file.brd>`、`--cdsroot`（默认取 `CDSROOT`，否则 `D:\Hardware\Cadence\SPB_24.1`）、`--out-root`（默认 `out/pcb/drc/`）。
- 步骤：s1 前置（brd/batch_drc 存在）→ s2 复制副本 + `batch_drc -nographic <copy> batch_drc.log` → s3 凭证。
- 只读保证：原板只读；副本在 `<run>/` 内；`batch_drc` 会更新副本并生成 `<board>.orig`，两者都留证。
- 解析：日志 `Total number of DRC errors N` + 各 `check ...` 阶段耗时。
- verdict：rc=0、日志出现 `DRC update completed` 且 errors=0 → **PASS**；否则 FAIL。
- 产物：`<run>/{batch_drc.log, findings.json, receipt.json, <board>.brd, <board>.brd.orig}`。
- 注意：`batch_drc.exe` 的日志参数是**文件名**（写到 cwd），所以 run.py 以 `<run>/` 为 cwd 执行。
- 验证：`tools/tests/test_pcb_drc.py`（日志解析、缺输入退出码）。
- 边界：只跑设计规则（DRC）；要“收紧 DFM 阈值再跑”属于 `wf.pcb.spacing-probe`（GOV-M2-15）。
