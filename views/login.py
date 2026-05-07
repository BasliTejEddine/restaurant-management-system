import customtkinter as ctk
from config import COLORS
from models import AuthModel

class LoginWindow(ctk.CTkToplevel):
    """Fenêtre de connexion"""
    def __init__(self, parent, on_success, allow_guest=True):
        super().__init__(parent)
        self.on_success = on_success
        self.allow_guest = allow_guest
        self.title("🍽️  Restaurant – Connexion")
        self.geometry("520x600")
        self.resizable(False, False)
        self.grab_set()
        self.configure(fg_color=COLORS["sidebar_bg"])
        self._build()

    def _build(self):
        # Header
        header = ctk.CTkFrame(self, fg_color=COLORS["accent"], height=80, corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)
        ctk.CTkLabel(header, text="🍽️  Restaurant Manager",
                     font=("Segoe UI", 20, "bold"), text_color="white"
                     ).place(relx=0.5, rely=0.5, anchor="center")

        card = ctk.CTkFrame(self, fg_color=COLORS["card_bg"], corner_radius=16)
        card.pack(padx=60, pady=40, fill="both", expand=True)

        ctk.CTkLabel(card, text="Connexion", font=("Segoe UI", 18, "bold"),
                     text_color=COLORS["text"]).pack(pady=(30, 5))
        ctk.CTkLabel(card, text="Entrez vos identifiants pour accéder à votre espace",
                     font=("Segoe UI", 11), text_color="#888").pack(pady=(0, 20))

        self.user_entry = ctk.CTkEntry(card, placeholder_text="👤  Nom d'utilisateur",
                                       width=300, height=42, font=("Segoe UI", 13))
        self.user_entry.pack(pady=6)

        self.pass_entry = ctk.CTkEntry(card, placeholder_text="🔒  Mot de passe",
                                       show="*", width=300, height=42, font=("Segoe UI", 13))
        self.pass_entry.pack(pady=6)
        self.pass_entry.bind("<Return>", lambda _: self._login())

        self.error_lbl = ctk.CTkLabel(card, text="", text_color=COLORS["danger"],
                                      font=("Segoe UI", 11))
        self.error_lbl.pack(pady=4)

        ctk.CTkButton(card, text="Se connecter", width=300, height=44,
                      font=("Segoe UI", 14, "bold"),
                      fg_color=COLORS["accent"], hover_color="#c0392b",
                      command=self._login).pack(pady=8)

        if self.allow_guest:
            ctk.CTkLabel(card, text="─── ou ───", text_color="#555",
                         font=("Segoe UI", 11)).pack(pady=6)
            ctk.CTkButton(card, text="🙋 Continuer en tant que client invité",
                          width=300, height=40,
                          font=("Segoe UI", 12),
                          fg_color=COLORS["accent2"], hover_color="#1a4a8a",
                          command=self._guest).pack(pady=4)

        ctk.CTkLabel(card, text="Compte par défaut : admin / admin123",
                     text_color="#444", font=("Segoe UI", 9)).pack(side="bottom", pady=10)

    def _login(self):
        user = AuthModel.login(self.user_entry.get().strip(),
                               self.pass_entry.get().strip())
        if user:
            self.destroy()
            self.on_success(user)
        else:
            self.error_lbl.configure(text="❌  Identifiants incorrects")

    def _guest(self):
        self.destroy()
        guest_user = {
            "role": "client", 
            "username": "Invité",
            "emp_id": None, 
            "id": None,
            "is_guest": True
        }
        self.on_success(guest_user)