import customtkinter as ctk
from tkinter import messagebox
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import CommandeModel, ClientModel, PlatModel, EmployeModel

class CommandesView(ctk.CTkFrame):
    def __init__(self, parent, readonly=False):
        super().__init__(parent, fg_color="transparent")
        self.selected_id = None
        self.readonly = readonly
        self._build()
        self.refresh()

    def _build(self):
        ctk.CTkLabel(self, text="🧾 Gestion des Commandes" + (" (Consultation)" if self.readonly else ""),
                     font=("Segoe UI", 18, "bold"),
                     text_color=COLORS["accent"]).pack(pady=10, padx=15, anchor="w")

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=5)
        
        if not self.readonly:
            ctk.CTkButton(btn_frame, text="➕ Nouvelle commande",
                          fg_color=COLORS["success"], **BTN_STYLE,
                          command=self.open_new).pack(side="left", padx=3)
            ctk.CTkButton(btn_frame, text="✅ Accepter commande client",
                          fg_color=COLORS["accent2"], **BTN_STYLE,
                          command=self.accepter_commande_client).pack(side="left", padx=3)
            ctk.CTkButton(btn_frame, text="🔄 Changer statut",
                          fg_color=COLORS["warning"], **BTN_STYLE,
                          command=self.change_statut).pack(side="left", padx=3)
            ctk.CTkButton(btn_frame, text="🗑️ Supprimer",
                          fg_color=COLORS["danger"], **BTN_STYLE,
                          command=self.delete).pack(side="left", padx=3)
        else:
            ctk.CTkLabel(btn_frame, text="🔍 Mode Consultation - Les modifications sont désactivées",
                         font=("Segoe UI", 11), text_color=COLORS["warning"]).pack(side="left", padx=10)
        
        ctk.CTkButton(btn_frame, text="📋 Voir lignes",
                      fg_color=COLORS["accent2"], **BTN_STYLE,
                      command=self.voir_lignes).pack(side="left", padx=3)

        self.tree = make_table(self, ["ID", "Client", "Date", "Statut", "Total (DT)"])
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._on_select())

    def _on_select(self):
        sel = self.tree.selection()
        self.selected_id = int(sel[0]) if sel else None

    def refresh(self):
        clear_tree(self.tree)
        for c in CommandeModel.get_all():
            date = str(c["date_commande"])[:16]
            self.tree.insert("", "end", iid=c["id"],
                             values=(c["id"], c["client_nom"], date,
                                     c["statut"], f'{c["total"]:.2f}'))

    def voir_lignes(self):
        if not self.selected_id:
            messagebox.showwarning("Attention", "Sélectionne une commande.")
            return
        m = Modal(self, f"Lignes – Commande #{self.selected_id}", width=520, height=400)
        tree = make_table(m, ["Plat", "Qté", "Prix unit.", "Sous-total"])
        for l in CommandeModel.get_lignes(self.selected_id):
            tree.insert("", "end", values=(
                l["plat_nom"], l["quantite"],
                f'{l["prix_unitaire"]:.2f}',
                f'{l["quantite"]*l["prix_unitaire"]:.2f}'))

    def open_new(self):
        if self.readonly:
            messagebox.showwarning("Attention", "Mode consultation - vous ne pouvez pas ajouter de commande")
            return
        m = Modal(self, "Nouvelle Commande", height=600, width=500)
        clients = ClientModel.get_all()
        if not clients:
            messagebox.showwarning("Attention", "Aucun client. Créez-en un d'abord.")
            m.destroy()
            return

        client_map = {f'{c["prenom"]} {c["nom"]}': c["id"] for c in clients}
        client_cb = m.field("Client", 0, values=list(client_map.keys()))
        client_cb.set(list(client_map.keys())[0])

        plats = [p for p in PlatModel.get_all() if p["disponible"]]
        if not plats:
            messagebox.showwarning("Attention", "Aucun plat disponible.")
            m.destroy()
            return
            
        plat_map = {f'{p["nom"]} – {p["prix"]:.2f} DT': p for p in plats}
        plat_cb = m.field("Plat", 1, values=list(plat_map.keys()))
        plat_cb.set(list(plat_map.keys())[0])

        qte = m.field("Quantité", 2)
        qte.insert(0, "1")

        panier = []
        panier_lbl = ctk.CTkLabel(m.form, text="Panier (vide)",
                                  font=("Segoe UI", 10), text_color="#aaa")
        panier_lbl.grid(row=7, column=0, sticky="w", pady=(10, 5))

        def ajouter_plat():
            sel = plat_cb.get()
            p = plat_map.get(sel)
            if not p:
                return
            try:
                q = int(qte.get())
            except:
                messagebox.showerror("Erreur", "Quantité invalide")
                return
            if q <= 0:
                messagebox.showerror("Erreur", "Quantité doit être > 0")
                return
            panier.append({"plat_id": p["id"], "nom": p["nom"],
                           "prix": float(p["prix"]), "qte": q})
            summary = "Panier:\n" + "\n".join(
                f"  • {item['nom']} x{item['qte']} = {item['prix']*item['qte']:.2f} DT"
                for item in panier
            )
            panier_lbl.configure(text=summary)
            qte.delete(0, "end")
            qte.insert(0, "1")

        ctk.CTkButton(m.form, text="➕ Ajouter au panier",
                      fg_color=COLORS["accent2"], height=32,
                      command=ajouter_plat).grid(row=6, column=0, pady=5, sticky="w")

        def save():
            key = client_cb.get()
            cid = client_map.get(key)
            if not cid:
                messagebox.showwarning("Attention", "Sélectionne un client.")
                return
            if not panier:
                messagebox.showwarning("Attention", "Le panier est vide.")
                return
            try:
                cmd_id = CommandeModel.create(cid)
                for item in panier:
                    CommandeModel.add_ligne(cmd_id, item["plat_id"],
                                            item["qte"], item["prix"])
                self.refresh()
                m.destroy()
                messagebox.showinfo("Succès", f"Commande #{cmd_id} créée !")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

        ctk.CTkButton(m, text="💾 Valider la commande",
                      fg_color=COLORS["success"], command=save).pack(pady=10)

    def accepter_commande_client(self):
        if self.readonly:
            messagebox.showwarning("Attention", "Mode consultation - vous ne pouvez pas accepter de commande")
            return
        if not self.selected_id:
            messagebox.showwarning("Attention", "Sélectionnez une commande d'abord.")
            return
        
        commandes = CommandeModel.get_all()
        commande = next((c for c in commandes if c["id"] == self.selected_id), None)
        
        if not commande:
            return
        
        if commande["statut"] != "en_attente":
            messagebox.showinfo("Info", f"Cette commande est déjà {commande['statut']}")
            return
        
        m = Modal(self, "Accepter la commande client", height=300)
        
        serveurs = EmployeModel.get_serveurs()
        if not serveurs:
            messagebox.showwarning("Attention", "Aucun serveur disponible. Veuillez d'abord ajouter des serveurs.")
            m.destroy()
            return
        
        serveur_map = {f'{s["prenom"]} {s["nom"]}': s["id"] for s in serveurs}
        serveur_cb = m.field("Assigner au serveur", 0, values=list(serveur_map.keys()))
        serveur_cb.set(list(serveur_map.keys())[0])
        
        ctk.CTkLabel(m.form, text=f"Commande #{commande['id']} - Client: {commande['client_nom']}",
                     text_color=COLORS["accent"]).grid(row=2, column=0, sticky="w", pady=10)
        
        def save():
            serveur_id = serveur_map.get(serveur_cb.get())
            CommandeModel.assign_serveur(self.selected_id, serveur_id)
            CommandeModel.update_statut(self.selected_id, "en_cours")
            messagebox.showinfo("✅", f"Commande #{self.selected_id} acceptée et assignée au serveur!")
            self.refresh()
            m.destroy()
        
        ctk.CTkButton(m, text="✅ Accepter la commande", fg_color=COLORS["success"],
                      command=save).pack(pady=15)

    def change_statut(self):
        if self.readonly:
            messagebox.showwarning("Attention", "Mode consultation - vous ne pouvez pas changer le statut")
            return
        if not self.selected_id:
            messagebox.showwarning("Attention", "Sélectionne une commande.")
            return
        m = Modal(self, "Changer le Statut", height=250)
        statut = m.field("Nouveau statut", 0,
                         values=["en_cours", "terminee", "livree", "annulee"])
        statut.set("terminee")
        def save():
            CommandeModel.update_statut(self.selected_id, statut.get())
            self.refresh()
            m.destroy()
        ctk.CTkButton(m, text="💾 Confirmer",
                      fg_color=COLORS["success"], command=save).pack(pady=15)

    def delete(self):
        if self.readonly:
            messagebox.showwarning("Attention", "Mode consultation - vous ne pouvez pas supprimer")
            return
        if not self.selected_id:
            messagebox.showwarning("Attention", "Sélectionne une commande.")
            return
        if messagebox.askyesno("Confirmation", "Supprimer cette commande ?"):
            CommandeModel.delete(self.selected_id)
            self.selected_id = None
            self.refresh()