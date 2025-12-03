# Entrypoint: start the Tk app.

import tkinter as tk
from app import App

if __name__ == "__main__":
    root = tk.Tk()
    root.title("3D Snake Game")
    App(root)
    root.mainloop()