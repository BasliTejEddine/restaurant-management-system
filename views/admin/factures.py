import customtkinter as ctk
from tkinter import messagebox, filedialog
import csv
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from models import PaiementModel, CommandeModel

class BillsView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.selected_id = None
        self._build()
        self.refresh()

    def _build(self):
        ctk.CTkLabel(self, text="📄 Gestion des Factures",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]
                     ).pack(pady=10, padx=15, anchor="w")
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=5)
        ctk.CTkButton(btn_frame, text="📥 Télécharger Facture",
                      fg_color=COLORS["success"], **BTN_STYLE, command=self.download_bill).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="🖨️ Imprimer",
                      fg_color=COLORS["accent2"], **BTN_STYLE, command=self.print_bill).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="📊 Export CSV", fg_color=COLORS["purple"], **BTN_STYLE,
                      command=self.export_csv).pack(side="right", padx=3)
        self.tree = make_table(self, ["ID","Client","Commande #","Montant (DT)","Mode","Date"])
        self.tree.bind("<<TreeviewSelect>>", lambda _: self._on_select())

    def _on_select(self):
        sel = self.tree.selection()
        self.selected_id = int(sel[0]) if sel else None

    def refresh(self):
        clear_tree(self.tree)
        for p in PaiementModel.get_all():
            self.tree.insert("", "end", iid=p["id"],
                             values=(p["id"], p["client_nom"], p["commande_id"],
                                     f'{p["montant"]:.2f}', p["mode"],
                                     str(p["date_paiement"])[:16]))

    def download_bill(self):
        if not self.selected_id:
            messagebox.showwarning("Attention","Sélectionne une facture.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text","*.txt"),("PDF","*.pdf")])
        if path:
            try:
                payment = next(p for p in PaiementModel.get_all() if p["id"] == self.selected_id)
                commande = next(c for c in CommandeModel.get_all() if c["id"] == payment["commande_id"])
                lignes = CommandeModel.get_lignes(payment["commande_id"])
                
                content = "═══════════════════════════════════════\n"
                content += "         🍽️  FACTURE RESTAURANT\n"
                content += "═══════════════════════════════════════\n"
                content += f"Facture #: {payment['id']}\n"
                content += f"Commande #: {payment['commande_id']}\n"
                content += f"Date: {str(payment['date_paiement'])[:16]}\n"
                content += f"Client: {payment['client_nom']}\n"
                content += "───────────────────────────────────────\n"
                content += "ARTICLES:\n"
                for l in lignes:
                    total = l["quantite"] * l["prix_unitaire"]
                    content += f"  • {l['plat_nom']}\n"
                    content += f"    {l['quantite']} x {l['prix_unitaire']:.2f} DT = {total:.2f} DT\n"
                content += "───────────────────────────────────────\n"
                content += f"MONTANT TOTAL: {payment['montant']:.2f} DT\n"
                content += f"MODE PAIEMENT: {payment['mode'].upper()}\n"
                content += "═══════════════════════════════════════\n"
                content += "Merci de votre visite !\n"
                
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                messagebox.showinfo("✅","Facture téléchargée avec succès !")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

    def print_bill(self):
        if not self.selected_id:
            messagebox.showwarning("Attention","Sélectionne une facture.")
            return
        messagebox.showinfo("ℹ️","Fonctionnalité d'impression en développement.\nUtilisez le téléchargement pour imprimer via votre système.")

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV","*.csv")])
        if path:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["ID","Client","Commande","Montant (DT)","Mode","Date"])
                for p in PaiementModel.get_all():
                    writer.writerow([p["id"], p["client_nom"], p["commande_id"],
                                     f'{p["montant"]:.2f}', p["mode"], str(p["date_paiement"])[:16]])
            messagebox.showinfo("✅","Export réussi !")