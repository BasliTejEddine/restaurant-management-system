import customtkinter as ctk
from tkinter import ttk
from config import COLORS

def make_table(parent, columns, height=None):
    """Crée un tableau stylisé"""
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Custom.Treeview",
                    background="#1e1e2e", foreground="#eaeaea",
                    fieldbackground="#1e1e2e", rowheight=28,
                    font=("Segoe UI", 11))
    style.configure("Custom.Treeview.Heading",
                    background="#0f3460", foreground="white",
                    font=("Segoe UI", 11, "bold"))
    style.map("Custom.Treeview", background=[("selected", "#e94560")])

    frame = ctk.CTkFrame(parent, fg_color="#1e1e2e", corner_radius=10)
    frame.pack(fill="both", expand=True, padx=10, pady=5)

    sb = ttk.Scrollbar(frame, orient="vertical")
    sb.pack(side="right", fill="y")

    kw = {}
    if height:
        kw["height"] = height
    tree = ttk.Treeview(frame, columns=columns, show="headings",
                        style="Custom.Treeview", yscrollcommand=sb.set, **kw)
    for col in columns:
        tree.heading(col, text=col)
        tree.column(col, anchor="center", width=130)
    tree.pack(fill="both", expand=True)
    sb.config(command=tree.yview)
    return tree

def clear_tree(tree):
    """Vide un tableau"""
    for row in tree.get_children():
        tree.delete(row)