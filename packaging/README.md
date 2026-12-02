# 跟谱听 score-sync-guide · Windows 打包原型（草稿，未验证）

> 状态：**草稿，未推送、未构建、未在真机上验证过。**
> 2026-12-02 准备。不要把这里的文件当成已完成的东西。

## 背景

- 上游：Qiushuii/score-sync-guide，MIT，固定提交
  `8f65bb206e78c40ab3f6f522617a44014ac283bf`（2026-11-28，主分支共 3 次提交）。
- 上游用法：Windows 上复制 `skills/score-sync-guide/template/`、手写
  `manifest.json`、按 `SKILL.md` 一步步跑脚本；依赖 Python 3.15、系统 Edge、
  ffmpeg 在 PATH、NVENC 需较新 NVIDIA 驱动。
- 这个原型的目标：让普通 Windows 用户双击安装包就能装好，不用自己装
  Python、配 ffmpeg、逐个 pip 装依赖。

## 遇到的阻塞（2026-12-02，写在最前面）

1. **fork 失败。** 用 GitHub connector 对 `Qiushuii/score-sync-guide`
   调 `fork_repository` 到 mist-whisper，返回
   `403 Resource not accessible by integration`，fork 没有建出来。
   没有 fork 就没有地方推分支、开 PR、跑 Actions。
   下一步：Eadward 在浏览器里手动点一次 Fork（上游页右上角 Fork），
   再把新 fork 加进 Muse 的 GitHub App 安装仓库列表，之后才能推。
2. **上游内容被执行风险检查标记。** 准备过程中拉取上游做本地核查时，
   触发了执行风险提示，之后我没有再运行、构建、测试或复制那份克隆内容，
   也没有把它推到任何地方。继续推进（构建安装包、跑 workflow）之前，
   需要 Eadward 明确点头：确认要对这份 MIT 开源代码做打包构建。
3. **没有 Windows 真机。** 这里只有 Linux，所有文件都只是“写出来了”，
   没有编译过、没有跑通过。第一次构建只能靠 GitHub Actions 的
   Windows runner，Eadward 还要在自己的 Windows 上装了试。

## 原型路线（务实版，Route B）

不走 PyInstaller 一步到位（见下），先用更可行的形态：

- **嵌入式 Python**：workflow 下载 Python 3.14.0 嵌入版
  （`python-3.14.0-embed-amd64.zip`），解压进安装目录，不动用户系统里的 Python。
- **钉死依赖**：按 `packaging/requirements-prototype.txt` 在嵌入版 Python 里
  pip 安装，构建时 `pip freeze` 生成真正的 `requirements-lock.txt` 并作为
  artifact 上传。手写钉死全部版本是编出来的，所以这里只钉死已核实的两个，
  其余以 runner 上实际解析出的 freeze 为准。
- **捆绑 ffmpeg**：workflow 下载 gyan.dev 的 `ffmpeg-release-essentials.zip`，
  只取 `bin/ffmpeg.exe`、`bin/ffprobe.exe` 放进安装目录，不要求用户配 PATH。
- **上游代码原样带入**：workflow 在构建时按固定提交号 checkout 上游，
  只复制 `skills/score-sync-guide/`（SKILL.md、references、template）和
  `examples/mahler6/` 的 JSON 示例数据进安装目录。**不含任何录音、谱面、
  视频**（上游仓库里本来就没有这些）。
- **Inno Setup 打 .exe 安装包**：`packaging/score-sync-guide.iss`，装到
  `{autopf}\ScoreSyncGuide`，按用户安装、不用管理员权限；开始菜单给三个
  入口（环境自检、新建项目、使用指南），控制面板可卸载。
- **入口**：`packaging/launcher.py`（只用标准库），装完用户点的就是它：
  `doctor` 做环境自检，`new-project` 复制 template 建一个新项目目录。

### 为什么 Python 用 3.14 而不是上游说的 3.15

上游 README 写“本项目在 Python 3.15 上使用”，但 2026-12-02 在 PyPI 上核实：
librosa 最新版 1.0.1 要求 Python ≥3.12，官方分类只列到 3.14，没有 3.15。
在 3.15 上能不能装上 librosa 尚未验证。原型先用 3.14.0，等 workflow
在 3.15 上跑通过一次再换。这是已知的待验证项，不是疏忽。

### 为什么不用 PyInstaller（Route A）

`packaging/score-sync-guide.spec` 也放在这里了，但它是**未验证的实验稿，
没有接进 workflow**。template 是几十个脚本、没有单一入口，librosa /
numba / verovio 这类重依赖用 PyInstaller 打包经常漏隐藏导入和数据文件，
不经过几轮真机调试不可能一次成功。先让 Route B 跑通一个能装、能自检的
版本，再回头啃 PyInstaller。不要假装 Route A 已经能用。

## 这个原型能做什么 / 不能做什么

能（设计目标，尚未验证）：
- 双击安装，不用用户装 Python、ffmpeg、pip 依赖。
- 装完能跑 `doctor`，报出 Edge、ffmpeg、NVIDIA、磁盘空间的状态。
- 一条命令复制 template 建出新项目目录，并告诉用户接下来按 SKILL.md 走哪几步。

不能（原型阶段明确不做）：
- 不能一键出视频：对齐、渲染仍按上游 SKILL.md 的流程走，安装包只解决“装不上”。
- 不能处理没有 NVIDIA 显卡的机器上的 NVENC 编码（自检只会提示，不会替你装驱动）。
- 没有代码签名：没有证书，Windows SmartScreen 会提示，只能先接受并注明。
- 不支持 macOS / Linux，只做 Windows 10/11 x64。
- 没有自动更新：新版要重新下载安装包。

## 文件清单（这些文件在 fork 里应该放在的位置）

| 本草稿里的文件 | 在 fork 里的位置 | 说明 |
|---|---|---|
| `packaging/README.md` | `packaging/README.md` | 本文件 |
| `packaging/requirements-prototype.txt` | `packaging/requirements-prototype.txt` | 依赖清单（部分钉死，其余 runner 上 freeze） |
| `packaging/launcher.py` | `packaging/launcher.py` | 只用标准库的入口 / 自检工具 |
| `packaging/score-sync-guide.iss` | `packaging/score-sync-guide.iss` | Inno Setup 安装脚本 |
| `packaging/score-sync-guide.spec` | `packaging/score-sync-guide.spec` | PyInstaller 实验稿（未接 workflow） |
| `github-workflows/build-windows.yml` | `.github/workflows/build-windows.yml` | GitHub Actions 构建流程 |
| `packaging/PR-DESCRIPTION.md` | 仅作 PR 文案草稿 | fork 内 draft PR 用的说明 |
| `packaging/PUSH-CHECKLIST.md` | 仅作操作清单 | fork 通了之后的手动步骤 |

分支名：`packaging/windows-installer-prototype`；单 PR 原则：所有打包改动
只进这一个分支、一个 fork 内 draft PR，不向 Qiushuii 上游开 PR，不合并。

## Eadward 在自己 Windows 上测试的步骤（等安装包编出来之后）

1. 从 workflow 的 artifact 下载 `ScoreSyncGuide-Setup-0.1.0-prototype.exe`。
2. 双击安装（会有 SmartScreen 提示，没有签名是已知的，点“更多信息”→“仍要运行”）。
3. 开始菜单打开“跟谱听 – 环境自检”，看 Edge、ffmpeg 是否通过；没有
   NVIDIA 显卡会提示 NVENC 不可用，这是预期行为，不算失败。
4. 打开“跟谱听 – 新建项目”，按提示选一个空文件夹，确认里面出现了
   template 的脚本和一份 `manifest.example.json`。
5. 把自检输出和任何报错原样发回来，不要只发“不行了”——报错原文是
   下一轮修改的唯一依据。
