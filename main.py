import tkinter as tk
from inr_simulator.gui import BioSimulatorGUI


def main():
    root = tk.Tk()
    app = BioSimulatorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
