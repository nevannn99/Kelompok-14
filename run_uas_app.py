"""
Membuka aplikasi UI (Streamlit) penjadwalan kuliah di browser.

Cara menjalankan:
- VS Code: buka file ini, lalu tekan Run (▶).
- Terminal: python run_uas_app.py

Aplikasi akan terbuka di http://localhost:8501
"""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(ROOT, "app", "streamlit_app.py")

if __name__ == "__main__":
    try:
        import streamlit  # noqa: F401
    except ImportError:
        print("Streamlit belum terpasang di Python ini.")
        print("Jalankan perintah ini di terminal, lalu coba lagi:")
        print(f'  "{sys.executable}" -m pip install -r requirements.txt')
        sys.exit(1)
    print("Membuka aplikasi di http://localhost:8501 (tekan Ctrl+C untuk berhenti)")
    subprocess.run([
        sys.executable, "-m", "streamlit", "run", APP,
        "--server.headless", "true",   # melewati prompt email saat pertama kali
        "--browser.gatherUsageStats", "false",
    ], cwd=ROOT, stdin=subprocess.DEVNULL)
