# -*- mode: python ; coding: utf-8 -*-
import os

block_cipher = None

# Define the files to include
binaries = [
    ('yt-dlp.exe', '.'),
    ('ffmpeg.exe', '.'),
    ('ffplay.exe', '.'),
    ('ffprobe.exe', '.'),
    ('avcodec-60.dll', '.'),
    ('avdevice-60.dll', '.'),
    ('avfilter-9.dll', '.'),
    ('avformat-60.dll', '.'),
    ('avutil-58.dll', '.'),
    ('postproc-57.dll', '.'),
    ('swresample-4.dll', '.'),
    ('swscale-7.dll', '.'),
]

a = Analysis(
    ['youtube_Dowload.py'],
    pathex=[],
    binaries=binaries,
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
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
    name='YtbDownloader',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='YtbDownloader',
)
