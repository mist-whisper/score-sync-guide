# 跟谱听 score-sync-guide · PyInstaller spec（实验稿，未验证）
#
# 状态：实验稿，**没有接进 GitHub Actions workflow**。
# 先用嵌入式 Python + Inno Setup 的 Route B 跑通原型，再回头啃这个。
# 不要假装它能用：template 是几十个脚本、没有单一入口，librosa / numba /
# verovio 打包经常漏隐藏导入和数据文件，不经过几轮 Windows 真机调试
# 不可能一次成功。留在这里是为了下一轮有人接手时不用从零写起。
#
# 目标（下一轮要验证的事）：
# 1. 入口定为 packaging/launcher.py（只用标准库，先能跑起来再说）；
# 2. 重依赖（verovio / music21 / librosa / numpy / scipy / numba /
#    partitura / parangonar）先以“嵌入式 Python + pip 安装”的 Route B
#    交付，PyInstaller 只冻结 launcher 本体，不冻结重依赖；
# 3. 哪天要把重依赖也冻进去，再逐个补 hiddenimports / datas / binaries，
#    每补一个都要在 Windows runner 上跑一次 `launcher.py doctor` 验证。
#
# -*- mode: python ; coding: utf-8 -*-
import os

block_cipher = None

# 注意：这里只冻结 launcher（标准库），不冻结重依赖。
# datas 里带上 SKILL.md 与 references，方便用户离线查看。
a = Analysis(
    ["packaging/launcher.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("skills/score-sync-guide/SKILL.md", "score-sync-guide"),
        ("skills/score-sync-guide/references", "score-sync-guide/references"),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # 重依赖不在这个 exe 里，由嵌入式 Python 提供。
        "librosa", "numba", "verovio", "music21", "scipy", "numpy",
        "partitura", "parangonar", "matplotlib", "sklearn",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="score-sync-launcher",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,  # 原型先用控制台；以后有 GUI 再改成 console=False
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="score-sync-launcher",
)
