# 正本迁移记录 · 2026-12-12

用户确认四份现役制度和五个现役模板由 digital-twin 管理，E 盘九个原路径改作同一文件的兼容入口。本次授权范围是文件归属及其引用。方案继续使用 V1.4.3；规则第 7 节新增本次迁移记录。

## 切换后独立验收 · 2026-12-12

**迁移验收通过（GO）。** 用户在自己的 PowerShell 执行切换后，复核方从两个入口分别打开并比对了全部九份文件。四份制度和五份模板各只有一个现役文件身份，原 E 盘文件名均可继续使用。

| 独立复验 | 实测结果 |
|---|---|
| 包校验 | `python -B scripts/validate.py --mode package` 退出 0，PASS，41 个清单文件，9 个历史快照。 |
| E 盘入口 | `python -B scripts/validate.py --mode legacy` 退出 0，PASS，9/9 LINKED。另逐对核验符号链接、解析目标、samefile 和原始字节。九个仓库目标互不重复；九处均未见切换脚本的备份或待切换文件。 |
| 现役来源 | `python -B scripts/validate.py --mode live` 退出 0，REQUIRES_MANUAL_REVIEW，errors 和 warnings 均为空。方案 §3A.1 指向仓库规则；规则第 7 节末条为 2026-12-12 / V1.4.3；方案 §3C.4 与规则 §2 登记同一任务根。 |
| 人工差异复核 | 方案与迁移前同哈希的存档逐行比对，差异仅在现版第 6、197、200、427、2574、2708 行。规则在内存中撤销方案引用、两处方法引用及第 7 节新增记录，所得完整哈希与迁移前原件吻合。两份方法及五模板逐个与迁移前完整哈希一致；五模板亦与 T5 记录一致。 |
| 隔离回归 | 两仓分别运行 `python -B -m unittest discover -s tests -v`。digital-twin 16 项通过，1 项因会话缺少创建原生符号链接权限而跳过；wxdl-pipeline 7 项通过。已切换的九个真实链接在本轮均可读取。 |

**正式启用状态。** 本机 Orca 1.4.224 的只读预检退出 1（HOLD）。其帮助未提供流水线当前使用的 `task-create --spec-file`、`worker-start --item` 以及 `bot item add/set/show`。三方正式联用仍为 NO-GO。兼容工位上的用户开工审批、Worker 越界拒绝及端到端闭环仍需实机证据。

## 来源与文件身份

旧路径来自迁移前通过 live 核验的配置；下表“迁移前”取 E 盘原文件原始字节，“仓库”取写入后回读的原始字节。九个历史快照另由 manifest.json 保护。

| 原路径 | 仓库根相对路径 | 迁移前 SHA-256 | 仓库 SHA-256 |
|---|---|---|---|
| `E:\projects\myDev\数字分身落地方案_V1.4.3.md` | `authority/数字分身落地方案_V1.4.3.md` | `c2184380a1ceb1080bd62b2148140beee7db43041357a3c81f0b82cb3dda2ecc` | `a975221cc04480c3d75a2100c06a3de1cebdc6f9343631e7815443723eb177ed` |
| `E:\knowledge\程群的知识库\_meta\数字分身规则.md` | `authority/_meta/数字分身规则.md` | `f5be30d86321f3395a4b12efadaeefe9888280f6660be35647c571d458a56459` | `9daa75e80a5cbcc7832a5d0a938f88c002b26d803e49dbdee4e9651fa8253379` |
| `E:\knowledge\程群的知识库\10-原始资料\操作记录\数字分身方法\个人研发风险与质量控制_V3.1.md` | `authority/methods/个人研发风险与质量控制_V3.1.md` | `622f47b93b2e9058e1c7071674fb394fbf24c4c7da1ddec0b0e402433b8d6063` | `622f47b93b2e9058e1c7071674fb394fbf24c4c7da1ddec0b0e402433b8d6063` |
| `E:\knowledge\程群的知识库\10-原始资料\操作记录\数字分身方法\个人能力成长与数字分身边界_V3.1.md` | `authority/methods/个人能力成长与数字分身边界_V3.1.md` | `fc195792be037f294ec386171a0174cc96d349dce236847b1ff11bcad9613a15` | `fc195792be037f294ec386171a0174cc96d349dce236847b1ff11bcad9613a15` |
| `E:\knowledge\程群的知识库\40-模板\项目页模板.md` | `authority/40-模板/项目页模板.md` | `09c143ee9b051225d4e522e9e4382304a8ff46c9565cd7f24e2b29b44bcba226` | `09c143ee9b051225d4e522e9e4382304a8ff46c9565cd7f24e2b29b44bcba226` |
| `E:\knowledge\程群的知识库\40-模板\研发Plan模板.md` | `authority/40-模板/研发Plan模板.md` | `508693d145124fc831078dd15889cf1d18d4b2731381844a2ddf6eaeb40f2ec9` | `508693d145124fc831078dd15889cf1d18d4b2731381844a2ddf6eaeb40f2ec9` |
| `E:\knowledge\程群的知识库\40-模板\AI执行任务包模板.md` | `authority/40-模板/AI执行任务包模板.md` | `8f42dd679a63a1aedfaf2491dba77c139cb3f6d01c81fff97a65ffe6e3d7ef68` | `8f42dd679a63a1aedfaf2491dba77c139cb3f6d01c81fff97a65ffe6e3d7ef68` |
| `E:\knowledge\程群的知识库\40-模板\GitDiff复核模板.md` | `authority/40-模板/GitDiff复核模板.md` | `bf4452ea18778c10af9b1fd7e2889e82afeb0e595550bcc1547734364fd60f93` | `bf4452ea18778c10af9b1fd7e2889e82afeb0e595550bcc1547734364fd60f93` |
| `E:\knowledge\程群的知识库\40-模板\研发任务总结模板.md` | `authority/40-模板/研发任务总结模板.md` | `dc0cf737483f0cc09e5dacd3ec226f998c716b75433c9ffea785205b8a9490cb` | `dc0cf737483f0cc09e5dacd3ec226f998c716b75433c9ffea785205b8a9490cb` |

总体方案调整更新时间、§3A.1 的规则正本、库内模板入口说明、初始化位置及修订记录。规则仅调整方案和两份方法的引用，并在第 7 节追加记录。两份方法与五个模板原字节一致。AI 执行任务包模板中已有的 _meta/数字分身规则.md 短路径由方案 §3A.1 明确以仓库 authority/ 为基准。

## 方案 3A.4 同步对照

证据行号对应本仓 authority/_meta/数字分身规则.md。用户本次确认位置迁移，其余制度条款逐条对照原件。

| 核对主题 | 规则正文原句节选 | 行 | 处理 |
|---|---|---|---|
| 版本绑定与启动 | 息）、正式需求；三件不齐，不进入需求理解。Obsidian 项目页为可 | 14 | 制度正文原字节对照一致；第 3、45、70、81 行另行登记位置变更 |
| 项目页 | bsidian 项目页为可选索引，不存在时记检索缺口后继续，不 | 14 | 正文与原件一致 |
| 任务状态 | 是任务包正本与 REQ 状态唯一正本，状态变化须经用户确认后更新。 | 17 | 正文与原件一致 |
| 仓库隔离策略 | policy: strict ／ relaxed`，权威登 | 26 | 正文与原件一致 |
| 工作目录 | 每个正式需求使用任务工作目录 `E:\projects\m | 17 | 正文与原件一致 |
| Plan 正本 | 任务工作目录 `plan.md` 正本，并核对版本、确认时间 | 15 | 正文与原件一致 |
| 执行权限 | 留实际验证证据。不得修改权威 `plan.md`、`tas | 24 | 正文与原件一致 |
| 检索缺口 | 或关键决策的缺口必须暂停当前阶段，向用户或事实负责人确认；无法 | 16 | 正文与原件一致 |
| Git 基线与差异 | 、branch、base commit / status、起点 tracked WIP | 34 | 正文与原件一致 |
| 起点 WIP 和无关提交 | 跟踪。未经批准的无关提交须隔离并核实；差异归属无法可靠 | 35 | 正文与原件一致 |
| 非 Git 基线 | ored 状态；非 Git / ZIP 记录来源路径与 SHA-25 | 34 | 正文与原件一致 |
| CROSS 协调任务 | req` 或 `child-reqs`（适用时）、适用规则版本，并 | 25 | 正文与原件一致 |
| 未跟踪文件保护 | 何移动或删除均由用户逐项确认。事故先止损、必要时回滚，再定 | 39 | 正文与原件一致 |
| 最终闭环 | 无需回写理由、`closure.md` 关闭记录全部完成后，才可把 | 19 | 正文与原件一致 |
| 目录体积阈值 | 缓存或构建副本。200 个文件或 20MB 是异常检查阈值；超限时检查并 | 40 | 正文与原件一致 |

## 切换与验收

知识库 AGENTS.md、Wiki 和既有 REQ 中的旧引用可继续使用原文件名。这里只切换九个文件入口，运行任务目录由方案 §3C.4 指定。单独复制的文件不算迁移通过，即使哈希完全相同。

在本仓执行 python -B scripts/migrate_legacy.py 可只读核对九个旧文件及恢复状态。显式加 --apply 时，脚本先准备好全部跨盘文件符号链接，再逐个保全旧文件并替换入口。遇到已修改的原件暂停。全部链接、包哈希及现役校验通过后清理保全文件；校验失败按本轮操作回退。中断后可用同一命令恢复。

最终以 python -B scripts/validate.py --mode legacy 返回 PASS / 9 个 LINKED，并且 live 没有错误为准。原机保有独立旧文件期间，live 和 legacy 会返回非零。

## 切换前的本机记录

| 检查 | 结果 |
|---|---|
| 包校验 | 退出 0，PASS，41 个登记文件及 9 个历史快照 |
| 旧入口预检 | 退出 0，READY_TO_SWITCH，9/9 个旧文件原始哈希一致 |
| 正式切换命令 | 会话自动权限审查拒绝申请 E 盘写权限，命令未执行。临时目录的原生符号链接探测返回 Windows 1314 |
| 旧入口复验 | legacy 退出 1，0/9 LINKED，九个旧路径均为独立原文件。随后逐个回读，哈希仍符合迁移前基线 |
| 现役结构 | live 读到本仓九份正本，规则 2026-12-12 / V1.4.3。因九个旧入口尚独立，最终退出 1 |
| 隔离回归 | digital-twin 16 项通过，原生 Windows 符号链接用例因权限跳过 1 项；wxdl-pipeline 7 项通过。恢复与回退用例使用临时目录文件操作模型 |

在具有文件符号链接权限及 E 盘目录写权限的 Windows PowerShell 中运行：

```powershell
Set-Location -LiteralPath 'C:\Users\cheng.qun\.agents\skills\digital-twin'
python -B scripts/migrate_legacy.py --apply
python -B scripts/validate.py --mode legacy
python -B scripts/validate.py --mode live
```

以实际输出区分就绪和完成。切换命令应返回 LINKED，legacy 应返回 PASS，live 应返回 REQUIRES_MANUAL_REVIEW 且 errors 为空。已有 Orca 正式启用条件仍单独验收。
