import os
import sys
import subprocess
import webbrowser
import time
import threading

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VENV_DIR = os.path.join(BASE_DIR, "venv")
REQ_FILE = os.path.join(BASE_DIR, "requirements.txt")
APP_FILE = os.path.join(BASE_DIR, "app.py")

PYTHON_EXE = sys.executable


def ensure_venv():
    if not os.path.exists(os.path.join(VENV_DIR, "Scripts", "python.exe")):
        print("[+] Sanal ortam (venv) olusturuluyor...")
        subprocess.run([PYTHON_EXE, "-m", "venv", VENV_DIR], check=True)
    return os.path.join(VENV_DIR, "Scripts", "python.exe")


def install_requirements(python_exe):
    print("[+] Paketler yukleniyor (bu biraz surebilir)...")
    subprocess.run([python_exe, "-m", "pip", "install", "--upgrade", "pip"], check=True)
    subprocess.run([python_exe, "-m", "pip", "install", "-r", REQ_FILE], check=True)


def open_browser():
    time.sleep(2.5)
    webbrowser.open("http://127.0.0.1:5001")


def main():
    python_exe = ensure_venv()
    install_requirements(python_exe)

    threading.Thread(target=open_browser, daemon=True).start()

    print("[+] Sunucu baslatiliyor: http://127.0.0.1:5001")
    subprocess.run([python_exe, APP_FILE], cwd=BASE_DIR)


if __name__ == "__main__":
    main()
