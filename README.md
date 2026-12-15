# SystemView for Codex

在 Windows 上用自然语言搭建、运行和检查 ELANIX SystemView 5.0 Build 046 通信仿真。可以直接生成可编辑的 `.svu` 工程，也可以让本机的 SystemView 运行仿真、截取窗口和导出数据。

## 换电脑安装

把下面这句话发给新电脑上的 Codex 即可。

> 请读取 https://github.com/WYJ900/systemview 的 README 和安装脚本，把这个技能安装到我的 Codex 技能目录。保留已有设置和工程，找到本机的 SysVu_32.exe 后运行安装脚本和 doctor，再生成一份 AM 工程并检查连线。若没有安装 SystemView，先完成离线部分，说明还缺什么。

完整安装需要 Windows x64、Git、uv 和联网环境。实际仿真还需要自行安装有使用权的 SystemView 5.0 Build 046、Windows .NET Framework 4.x 和交互式桌面。仓库不包含 SystemView 软件或许可证。若已有相邻的 Desktop Duo 技能和配套 Python 环境，脚本会复用它们，其他用户无需安装 Desktop Duo。

手动安装可在 PowerShell 中执行以下命令。将示例路径换成本机实际路径。目标目录已存在时请先检查本地改动。

```powershell
$skill = Join-Path $HOME '.codex\skills\systemview'
git clone https://github.com/WYJ900/systemview.git $skill
if ($LASTEXITCODE) { throw 'Clone failed' }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$skill\install.ps1" -SystemViewExe "C:\SystemView\SysVu_32.exe"
if ($LASTEXITCODE) { throw 'Install failed' }
```

执行策略参数只对这次 PowerShell 进程有效。可先审阅 [安装脚本](install.ps1) 和 [依赖清单](scripts/provision.py)。安装器把运行环境、固定版本的两个上游项目及路径设置放在当前用户的 `~/.local/share/systemview` 下。无需管理员权限，不修改系统 PATH，不自动注册 MCP 服务。省略 `-SystemViewExe` 可以先准备依赖。安装完成后重新打开 Codex 会话。

## 试试 AM 调制与同步检波

> $systemview 生成一份调制度 0.75、基带 200 Hz、载波 3 kHz 的 AM 工程，展示 30 ms 的波形。保留清晰的包络，检查解调稳定后的幅度，交付可编辑工程和实际仿真截图。

也可以在可写、路径仅含 ASCII 字符的工作目录执行以下命令。每次选用新的文件名和输出目录。

```powershell
$sv = "$HOME\.codex\skills\systemview\scripts\systemview.cmd"
& $sv doctor
& $sv am AM075.svu --mu 0.75 --fm 200 --fc 3000 --samples 1441
& $sv inspect AM075.svu
& $sv run AM075.svu --out .\AM075-run
```

`inspect` 应显示 12 个元件、12 条连线、48 kHz 采样率。运行时会打开副本并保存窗口截图，需查看完成状态和实际曲线。相干接收滤波器针对单音设计，约 20 ms 后再判断稳定幅度。观察时长、载波密度和纵轴范围应根据实验目的调整。

| 功能 | 使用范围 |
| --- | --- |
| 直接生成 | `sine` 正弦与平方、`am` 常规调幅、`dsb` 抑制载波双边带。标题旁自带可编辑的 **Created by WYJ** 标签，可移动、修改或删除 |
| 离线检查 | 仅需 Python 3.10+。直接运行 `python scripts/svu.py inspect file.svu`，或把 inspect 换成生成命令。无需安装上游引擎 |
| 配方仿真 | `check`、`build`、`verify` 支持 NRZ/RZ、AMI、乘法器等配方，按配方导出 CSV 和频谱。上游配方不自动写入署名 |
| 窗口与 MCP | `run` 使用工程副本，`shot` 截取指定窗口，`mcp` 按需启动 stdio 服务。窗口操作可能改变焦点 |

运行 `python -m unittest discover -s tests -v` 可做离线回归测试。结构检查无法代替实际仿真。只处理可信的工程和参数文件。

## 文档与致谢

详见 [技能说明](SKILL.md) 与 [命令、MCP 配置及依赖版本](references/engines.md)。本项目集成 [6535c/systemview5-automation](https://github.com/6535c/systemview5-automation) 和 [xiazhuo123456789/systemview-automation](https://github.com/xiazhuo123456789/systemview-automation)。安装器保留上游 MIT 许可文件及随附声明。
