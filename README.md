# digital-twin 1.0.0-rc.3

四份现役制度和五份现役模板的正本归入本仓 [authority](authority/)。[来源配置](config/sources.json) 逐项登记对应路径；所有 source_path 都相对仓库根目录。通过 E 盘旧路径读取时，应由文件符号链接打开同一份仓库正本。

## 启动与核验

在仓库根目录运行：

```powershell
python -B scripts/validate.py --mode package
python -B scripts/validate.py --mode live
python -B -m unittest discover -s tests -v
```

package 核对发布清单、九份正本布局和九个历史快照。live 核对方案、规则第 7 节、方法哈希、模板身份及任务根；在原主机还会检查旧入口。REQUIRES_MANUAL_REVIEW 表示结构核对完成，仍须实际读取规则并按任务履行授权。

普通咨询可直接进行。正式需求从 [启动流程](references/01-start.md) 开始。使用 Orca 时见 [协作规范](references/07-integration.md)。业务仓库、每个 REQ 的 Plan/任务包/证据和个人记忆各按原归属管理。

## E 盘旧入口切换

[迁移记录](docs/AUTHORITY-MIGRATION.md) 列出来源、哈希和验证方法。默认仅预检。执行 --apply 需要旧文件所在目录的写权限和 Windows 创建文件符号链接的权限。关闭正在编辑原件的应用，在本仓根目录运行：

```powershell
python -B scripts/migrate_legacy.py
python -B scripts/migrate_legacy.py --apply
python -B scripts/validate.py --mode legacy
```

九个路径都返回 LINKED 才算切换完成。在此之前，独立旧文件会使本机 live 返回 FAIL。旧文件被他人改动时，脚本停止并保留原件。非迁移机器直接读仓库正本，legacy 只用于核验这台原主机的九个绝对路径。

## 历史与验收

- [启动入口](SKILL.md)、[阶段索引](references/INDEX.md)、[行为验收](tests/ACCEPTANCE.md)。
- [四份历史制度](references/snapshots/) 和 [五份历史模板](assets/template-snapshots/) 保留封装时的原字节。历史材料的变化不触发正本同步。
- [来源核验](docs/SOURCE-AUDIT.md) 保留历次检查的时间与范围。正式启用另需完成相应客户端和权限验收。
