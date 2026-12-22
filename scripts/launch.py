"""Launch and stop only processes created by SentinelAI on Windows."""

import ctypes
from ctypes import wintypes
import subprocess
import sys
import time
import urllib.request
import webbrowser
import json
import os
import socket
from backend.config import ROOT, STORAGE

PID = STORAGE / "processes.json"
LOGS = ROOT / "logs"


def creation_time(pid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE, *([ctypes.POINTER(wintypes.FILETIME)] * 4)]
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return None
    try:
        values = [wintypes.FILETIME() for _ in range(4)]
        if not kernel.GetProcessTimes(handle, *(ctypes.byref(value) for value in values)):
            return None
        return (values[0].dwHighDateTime << 32) | values[0].dwLowDateTime
    finally:
        kernel.CloseHandle(handle)


def stop():
    if not PID.exists():
        return
    for proc in reversed(json.loads(PID.read_text())):
        if creation_time(proc["pid"]) == proc["created"]:
            subprocess.run(["taskkill", "/PID", str(proc["pid"]), "/T", "/F"], check=True)
    PID.unlink(missing_ok=True)


def start():
    if PID.exists():
        raise SystemExit("Run STOP_PROJECT.bat before starting again.")
    for port in (8000, 8501):
        with socket.socket() as listener:
            try:
                listener.bind(("127.0.0.1", port))
            except OSError:
                raise SystemExit(f"Port {port} is already in use.")
    LOGS.mkdir(exist_ok=True)
    os.environ.setdefault("HF_HOME", str(ROOT / "cache" / "huggingface"))
    os.environ.setdefault("TEMP", str(ROOT / "cache" / "tmp"))
    os.environ.setdefault("TMP", os.environ["TEMP"])
    os.environ.setdefault("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")
    records = []

    def launch(name, arguments):
        with (LOGS / f"{name}.log").open("a", encoding="utf-8") as log:
            process = subprocess.Popen(
                [sys.executable, *arguments],
                cwd=ROOT,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW,
            )
        records.append(dict(pid=process.pid, created=creation_time(process.pid)))
        PID.write_text(json.dumps(records))
        return process

    try:
        api = launch(
            "backend",
            ["-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"],
        )
        for _ in range(120):
            if api.poll() is not None:
                raise RuntimeError("Backend exited; inspect logs/backend.log.")
            try:
                with urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=1):
                    break
            except OSError:
                time.sleep(1)
        else:
            raise RuntimeError("Backend health check timed out")
        os.environ["SENTINEL_BACKEND_URL"] = "http://127.0.0.1:8000"
        front = launch(
            "frontend",
            [
                "-m",
                "streamlit",
                "run",
                "frontend/app.py",
                "--server.address",
                "127.0.0.1",
                "--server.port",
                "8501",
                "--server.headless",
                "true",
            ],
        )
        for _ in range(90):
            if front.poll() is not None:
                raise RuntimeError("Frontend exited; inspect logs/frontend.log.")
            try:
                with urllib.request.urlopen("http://127.0.0.1:8501/_stcore/health", timeout=1):
                    break
            except OSError:
                time.sleep(1)
        else:
            raise RuntimeError("Frontend health check timed out")
        webbrowser.open("http://127.0.0.1:8501")
        print("SentinelAI running at http://127.0.0.1:8501")
    except Exception:
        stop()
        raise


if __name__ == "__main__":
    start() if sys.argv[1] == "start" else stop()
