import tkinter as tk
from panel.panel_control import Panel_Control

if __name__ == "__main__":
    root = tk.Tk()
    panel = Panel_Control(app=None, root=root)
    root.mainloop()

