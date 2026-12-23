#!/usr/bin/env python3
"""小狗影音库入口：无参数开 GUI，带子命令走 CLI。"""
import sys
from mediacore.cli import main
if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:]))
