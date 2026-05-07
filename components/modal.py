import customtkinter as ctk
from config import COLORS

class Modal(ctk.CTkToplevel):
    """Fenêtre modale pour les formulaires"""
    def __init__(self, parent, title, width=420, height=500):
        super().__init__(parent)
        self.title(title)
        self.geometry(f"{width}x{height}")
        self.resizable(False, False)
        self.grab_set()
        self.configure(fg_color=COLORS["card_bg"])

        ctk.CTkLabel(self, text=title, font=("Segoe UI", 16, "bold"),
                     text_color=COLORS["accent"]).pack(pady=15)

        self.form = ctk.CTkFrame(self, fg_color="transparent")
        self.form.pack(fill="both", expand=True, padx=20)

    def field(self, label, row, widget=None, values=None):
        """Ajoute un champ au formulaire"""
        ctk.CTkLabel(self.form, text=label, anchor="w").grid(
            row=row*2, column=0, sticky="w", pady=(8, 0))
        if widget:
            w = widget
        elif values:
            w = ctk.CTkComboBox(self.form, values=values, width=300)
        else:
            w = ctk.CTkEntry(self.form, width=300)
        w.grid(row=row*2+1, column=0, sticky="w")
        return w