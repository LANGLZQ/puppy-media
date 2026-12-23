#!/usr/bin/env python3
import subprocess, sys
cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
       "--name", "puppy-media", "--collect-all", "mediacore", "puppy_media.py"]
print("Running:", " ".join(cmd)); raise SystemExit(subprocess.call(cmd))
