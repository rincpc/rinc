"""The key board's and plate's order package: ../board/fab.py (shared with the Rinc board) for these two.
Writes out/fab/ (Gerbers zipped, JLCPCB's CPL and BOM, the US BOM, a summary). Run with KiCad's own Python:

  "C:/Program Files/KiCad/10.0/bin/python.exe" fab.py"""
import os, runpy, sys

sys.argv = [sys.argv[0], 'keyboard', 'plate']
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'board', 'fab.py'), run_name='__main__')
