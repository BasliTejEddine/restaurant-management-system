import customtkinter as ctk
from tkinter import messagebox
from config import COLORS
from components.modal import Modal
from models import ClientModel

class ClientProfilView(ctk.CTkFrame):
    def __init__(self, parent, user):
        super().__init__(parent, fg_color="transparent")
        self.user = user
        self.client_id = user.get("client_id")
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="👤 Mon Profil",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]).pack(pady=15, padx=20, anchor="w")
        
        clients = ClientModel.get_all()
        client = next((c for c in clients if c["id"] == self.client_id), None)
        
        if not client:
            ctk.CTkLabel(self, text="Informations non trouvées", text_color=COLORS["danger"]).pack()
            return
        
        info_frame = ctk.CTkFrame(self, fg_color=COLORS["card_bg"], corner_radius=12)
        info_frame.pack(padx=30, pady=20, fill="both", expand=True)
        
        info_text = f"""
        📋 INFORMATIONS PERSONNELLES
        
        Nom complet: {client['prenom']} {client['nom']}
        Email: {client.get('email', 'Non renseigné')}
        Téléphone: {client.get('telephone', 'Non renseigné')}
        Adresse: {client.get('adresse', 'Non renseignée')}
        
        🔑 INFORMATIONS DE CONNEXION
        
        Nom d'utilisateur: {client['prenom'].lower()}.{client['nom'].lower()}
        Mot de passe: {client.get('telephone', 'client123')}
        """
        
        info_label = ctk.CTkLabel(info_frame, text=info_text, font=("Segoe UI", 12),
                                  justify="left", anchor="w", text_color=COLORS["text"])
        info_label.pack(padx=20, pady=20)
        
        def modifier_profil():
            m = Modal(self, "Modifier mon profil", height=500)
            nom = m.field("Nom", 0)
            nom.insert(0, client["nom"])
            prenom = m.field("Prénom", 1)
            prenom.insert(0, client["prenom"])
            tel = m.field("Téléphone", 2)
            tel.insert(0, client.get("telephone", ""))
            email = m.field("Email", 3)
            email.insert(0, client.get("email", ""))
            adresse = m.field("Adresse", 4)
            adresse.insert(0, client.get("adresse", ""))
            
            def save():
                try:
                    ClientModel.update(self.client_id, nom.get(), prenom.get(),
                                       tel.get(), email.get(), adresse.get())
                    messagebox.showinfo("✅", "Profil mis à jour !")
                    m.destroy()
                    self._build()
                except Exception as e:
                    messagebox.showerror("Erreur", str(e))
            
            ctk.CTkButton(m, text="💾 Enregistrer", fg_color=COLORS["success"], command=save).pack(pady=15)
        
        ctk.CTkButton(self, text="✏️ Modifier mon profil", width=250,
                      fg_color=COLORS["accent2"], command=modifier_profil).pack(pady=10)