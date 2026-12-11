"""跨平台尽量安全的单词发音播放。

Windows 使用系统自带 MCI（winmm）异步播放 mp3，无需第三方库。
其它平台或没有音频设备时静默降级，不影响主程序。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
AUDIO_DIR = BASE_DIR / "audio"
ACCENTS = ("us", "uk")
ALIAS = "cet6word"


class AudioPlayer:
    def __init__(self) -> None:
        self.enabled = os.environ.get("CET6_NO_AUDIO", "") not in ("1", "true", "yes", "on")
        self._send = None
        self._winmm = None
        self._ctypes = None
        self._open = False
        if self.enabled and sys.platform == "win32":
            try:
                import ctypes
                from ctypes import wintypes

                self._ctypes = ctypes
                self._winmm = ctypes.WinDLL("winmm", use_last_error=True)
                self._send = self._winmm.mciSendStringW
                self._send.argtypes = [
                    wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.UINT, wintypes.HANDLE,
                ]
                self._send.restype = wintypes.UINT
                self._errfn = self._winmm.mciGetErrorStringW
                self._errfn.argtypes = [wintypes.UINT, wintypes.LPWSTR, wintypes.UINT]
                self._errfn.restype = wintypes.BOOL
            except Exception:
                self._send = None

    def _err(self, code: int) -> str:
        try:
            buf = self._ctypes.create_unicode_buffer(256)
            self._errfn(code, buf, 256)
            return buf.value
        except Exception:
            return f"MCI error {code}"

    def _cmd(self, command: str, buf_len: int = 0):
        if not self._send:
            return 1, "no mci"
        buf = self._ctypes.create_unicode_buffer(buf_len) if buf_len else None
        code = self._send(command, buf, buf_len, None)
        return code, (buf.value if buf else self._err(code))

    def available(self) -> bool:
        return bool(self.enabled and self._send)

    def resolve(self, word: str, accent: str = "us") -> Path | None:
        order = [accent] + [a for a in ACCENTS if a != accent]
        stem = word.strip().lower()
        for a in order:
            path = AUDIO_DIR / a / f"{stem}.mp3"
            if path.exists() and path.stat().st_size > 500:
                return path
        return None

    def stop(self) -> None:
        if self._open and self._send:
            self._cmd(f"stop {ALIAS}")

    def close(self) -> None:
        if self._open and self._send:
            self._cmd(f"close {ALIAS}")
            self._open = False

    def play_word(self, word: str, accent: str = "us") -> bool:
        if not self.available():
            return False
        self.close()
        path = self.resolve(word, accent)
        if not path:
            return False
        code, _ = self._cmd(f'open "{path}" type mpegvideo alias {ALIAS}')
        if code != 0:
            return False
        self._open = True
        self._cmd(f"play {ALIAS}")
        return True

    def replay(self) -> bool:
        if not (self._open and self._send):
            return False
        self._cmd(f"seek {ALIAS} to start")
        self._cmd(f"play {ALIAS}")
        return True

    def shutdown(self) -> None:
        self.close()
