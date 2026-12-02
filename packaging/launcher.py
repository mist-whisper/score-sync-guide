#!/usr/bin/env python3
"""跟谱听 score-sync-guide · 打包原型入口（launcher）。

只用 Python 标准库，不依赖 verovio / librosa / numpy 等重依赖，
所以它可以在安装包的嵌入式 Python 里直接跑，也能在没有装任何依赖
的机器上先跑自检。

用法（安装后从开始菜单点快捷方式，或在安装目录里命令行运行）：
    python launcher.py doctor                  环境自检
    python launcher.py new-project <目标目录>   复制 template 建新项目
    python launcher.py version                  显示原型版本

退出码：doctor 全部硬性检查通过返回 0；只有警告（如无 NVIDIA 显卡）
返回 0；硬性检查失败（Python / ffmpeg / 谱面模板缺失）返回 2。
"""

import argparse
import json
import os
import shutil
import subprocess
import sys

# Windows 控制台默认编码是 GBK/charmap，doctor 第一行中文 print
# 就会触发 UnicodeEncodeError（运行 #10 就是这样在第 91 行崩的）。
# 在任何 print 之前把 stdout/stderr 重配为 UTF-8，写不出的字符
# 用 replace 兜底；旧版 Python 没有 reconfigure 时不报错。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PROTOTYPE_VERSION = "0.1.0-prototype"
UPSTREAM_PINNED_COMMIT = "8f65bb206e78c40ab3f6f522617a44014ac283bf"


def install_dir() -> str:
    """launcher.py 所在目录就是安装目录。"""
    return os.path.dirname(os.path.abspath(__file__))


def run_quiet(argv):
    try:
        proc = subprocess.run(
            argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, timeout=30,
        )
        return proc.returncode, (proc.stdout or "").strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return None, str(exc)


def check_edge():
    """Edge 是上游渲染用的无头浏览器，必须装好。只做存在性检查。"""
    candidates = [
        os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                     r"Microsoft\Edge\Application\msedge.exe"),
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"),
                     r"Microsoft\Edge\Application\msedge.exe"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            _, out = run_quiet([path, "--version"])
            return True, out or path
    return False, "未找到 msedge.exe，请从微软官网安装 Microsoft Edge"


def check_ffmpeg(base):
    # workflow 把 ffmpeg 的 bin 目录内容平铺拷进 staging/ffmpeg，
    # .iss 再原样装到 {app}\ffmpeg，所以装完是 ffmpeg\ffmpeg.exe，
    # 没有 bin/ 这一层（2026-12-02 按第一次构建前的文件核对修）。
    exe = os.path.join(base, "ffmpeg", "ffmpeg.exe")
    if not os.path.isfile(exe):
        return False, "安装目录里没有 ffmpeg\\ffmpeg.exe，安装包不完整"
    code, out = run_quiet([exe, "-version"])
    first_line = (out or "").splitlines()[0] if out else ""
    return code == 0, first_line or "ffmpeg 无法运行"


def check_nvidia():
    """NVENC 编码需要 NVIDIA 驱动。没有也不阻塞安装，只是提示。"""
    code, _ = run_quiet(["nvidia-smi", "--query-gpu=name",
                         "--format=csv,noheader"])
    if code == 0:
        return True, "检测到 NVIDIA 显卡（nvidia-smi 可用）"
    return None, "未检测到 nvidia-smi：没有 NVIDIA 显卡或驱动未装，NVENC 编码不可用，渲染会很慢或需改用其他编码"


def check_template(base):
    template = os.path.join(base, "score-sync-guide", "template")
    skill = os.path.join(base, "score-sync-guide", "SKILL.md")
    missing = [p for p in (template, skill) if not os.path.exists(p)]
    if missing:
        return False, "缺失：" + "、".join(missing)
    return True, "template 与 SKILL.md 都在"


def cmd_doctor(_args):
    base = install_dir()
    print(f"跟谱听打包原型 {PROTOTYPE_VERSION} · 环境自检")
    print(f"安装目录：{base}")
    print(f"上游固定提交：{UPSTREAM_PINNED_COMMIT}")
    print(f"Python：{sys.version.split()[0]}（{sys.executable}）")
    print()

    hard_fail = False
    checks = [
        ("Microsoft Edge（无头浏览器，必需）", check_edge()),
        ("ffmpeg（已捆绑，必需）", check_ffmpeg(base)),
        ("谱面模板与 SKILL.md（必需）", check_template(base)),
    ]
    for name, (ok, detail) in checks:
        mark = "通过" if ok else "失败"
        print(f"[{mark}] {name}：{detail}")
        if not ok:
            hard_fail = True

    ok, detail = check_nvidia()
    mark = "通过" if ok else "提示"
    print(f"[{mark}] NVIDIA / NVENC（可选）：{detail}")

    total, _used, free = shutil.disk_usage(base)
    print(f"[信息] 磁盘剩余：{free // (1024 ** 3)} GB / 共 {total // (1024 ** 3)} GB"
          "（长视频渲染需要预留几十 GB）")
    print()
    if hard_fail:
        print("自检未通过：请把上面标 [失败] 的行原样发回给制作者。")
        return 2
    print("自检通过（NVIDIA 一项如为“提示”不影响安装，只影响 NVENC 编码）。")
    return 0


def cmd_new_project(args):
    base = install_dir()
    src = os.path.join(base, "score-sync-guide", "template")
    if not os.path.isdir(src):
        print("错误：安装目录里没有 template，安装包不完整。")
        return 2
    dest = os.path.abspath(args.dest)
    if os.path.exists(dest) and os.listdir(dest):
        print(f"错误：目标目录已存在且非空：{dest}")
        print("请选一个不存在或空的目录。")
        return 2
    shutil.copytree(src, dest)
    # 上游示例的 manifest 只作参考样例，不当作用户自己的配置。
    example = os.path.join(base, "score-sync-guide", "examples",
                           "mahler6", "manifest.json")
    if os.path.isfile(example):
        shutil.copyfile(example,
                        os.path.join(dest, "manifest.example.json"))
    print(f"已在 {dest} 建好项目目录（template 复制品）。")
    print("接下来：")
    print("  1. 把你的 .mxl 谱面和录音放进这个目录（录音放 audio/）；")
    print("  2. 照 manifest.example.json 的格式写你自己的 manifest.json；")
    print("  3. 按安装目录 score-sync-guide/SKILL.md 里的“最短路径”一步步跑。")
    print("注意：manifest.example.json 只是马勒六的例子，不要直接用它跑你自己的曲子。")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="launcher",
        description="跟谱听 score-sync-guide 打包原型入口（只用标准库）")
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {PROTOTYPE_VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="环境自检：Edge、ffmpeg、模板、NVIDIA")
    p_new = sub.add_parser("new-project", help="复制 template 建一个新项目目录")
    p_new.add_argument("dest", help="新项目目录（不存在或为空）")
    args = parser.parse_args(argv)
    if args.command == "doctor":
        return cmd_doctor(args)
    if args.command == "new-project":
        return cmd_new_project(args)
    parser.error("未知命令")
    return 2


if __name__ == "__main__":
    sys.exit(main())
