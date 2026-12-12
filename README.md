# digital-twin 1.0.0-rc.1

**交付状态：候选 Skill 已封装；本机现役核验与安装尚未完成。**

## 快速开始（Windows）
1. 解压到临时目录；不要覆盖已有 Skill、规则或模板。包内四制度及五模板均按原字节保留。规则附件最新记录为 2026-10-18，五模板来自 2026-10-19 重生成 ZIP，与用户历史报告的现役哈希不同；两份 V3.1 哈希前缀吻合历史报告。任何附件都不是自动启用的权威正本。
2. 在解压后的 `digital-twin` 目录运行 `python scripts/validate.py --mode package`。若有 Python 3，再运行 `python scripts/validate.py --mode live` 只读检查本机路径。没有 Python 时由 Agent 使用 Get-FileHash 和 Get-Content 等等效方法。脚本不修改任何文件、不执行 Git 或网络请求。
3. 打开 `config/sources.json`，核对所有真实路径；只在用户确认迁移或路径变化后更新配置。live 检查返回的哈希是本次证据，仍需主控阅读原文，核实规则第 7 节、方法引用、模板现役身份及与方案一致性。对于相对历史报告的变化，核对来源，不自动覆盖或回退。
4. 在确认使用本候选包后，手工放置/映射到 Agent 实际支持的 Skill 目录，例如 `C:\Users\cheng.qun\.agents\skills\digital-twin`。不保证每个客户端都自动发现，先测试。普通 Chat 不会因本机安装而自动得到文件访问权。
5. 显式启动：`使用 digital-twin，先只读核验本机现役制度、项目身份和正式需求；不写文件，不进入实施。` 使用 Orca 时可加 `按实际 wxdl-pipeline 阶段执行，不重复研发流程；先做治理规则映射。`

## 结构
- `SKILL.md`：统一入口、角色和阶段路由。
- `references/01–07`、`INDEX.md`：非权威操作指引，必须服从现役制度。
- `references/snapshots/`：四份历史原文；`assets/template-snapshots/`：五个历史模板。
- `config/sources.json`：现役外部来源及附件哈希。
- `scripts/validate.py`：只读校验；`tests/ACCEPTANCE.md`：行为测试。
- `docs/SOURCE-AUDIT.md`：来源及限制；`docs/archives/`：历史协作说明，不是当前流程。
- `manifest.json`：包内容哈希，不含 manifest 自身；Git 管理建议独立，不附带任何 Git 历史。

## 权威归属和迁移
当前仅做封装，权威文件留在现有位置。知识库不因目录位置而成为强制逻辑依赖，但现役正本尚位于该路径；不可访问时正式研发不能借历史快照继续。若后续迁入 Skill，先核查方案 3A.4、规则头部/引用、两份方法、五模板、Wiki/Agent 配置、所有在途任务；生成差异、用户确认后实施，确保唯一正本，不在本包自动迁移。当前任务根 `E:\projects\myDev\50-工作区\研发任务`。
