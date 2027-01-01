"""Create a fresh synthetic fixture and start the real Windows development UI."""
import runpy, tkinter as tk
from pathlib import Path
from app import App
fixture=runpy.run_path(str(Path(__file__).resolve().parent/'make-demo.py'))["root"]
root=tk.Tk();App(root,demo=str(fixture));root.mainloop()

