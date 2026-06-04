# views/admin/ai_assistant.py
import customtkinter as ctk
from tkinter import messagebox
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from IA.recommendations import RecommendationEngine, PopularityPredictor
from IA.chatbot import RestaurantChatbot
from IA.predictions import SalesPredictor
from IA.analytics import SalesAnalytics
from database import get_connection

class AIAssistantView(ctk.CTkFrame):
    """Vue pour l'assistant IA du restaurant"""
    
    def __init__(self, parent, user):
        super().__init__(parent, fg_color="transparent")
        self.user = user
        self._build()
        self._load_initial_data()
    
    def _build(self):
        ctk.CTkLabel(self, text="🤖 Assistant IA - Analyse & Recommandations",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]
                     ).pack(pady=10, padx=15, anchor="w")
        
        self.tab_view = ctk.CTkTabview(self, fg_color=COLORS["card_bg"], corner_radius=10)
        self.tab_view.pack(fill="both", expand=True, padx=15, pady=10)
        
        self.tab_view.add("💬 Chatbot")
        self.tab_view.add("📊 Prédictions Ventes")
        self.tab_view.add("🎯 Recommandations")
        self.tab_view.add("📈 Analytics")
        self.tab_view.add("📦 Stock Prédictif")
        
        self._build_chatbot_tab()
        self._build_predictions_tab()
        self._build_recommendations_tab()
        self._build_analytics_tab()
        self._build_stock_tab()
    
    def _build_chatbot_tab(self):
        f = self.tab_view.tab("💬 Chatbot")
        
        # Zone de chat
        self.chat_display = ctk.CTkTextbox(f, height=400, wrap="word")
        self.chat_display.pack(fill="both", expand=True, padx=10, pady=10)
        self.chat_display.insert("end", "🤖 Assistant Restaurant: Bonjour ! Je suis l'assistant IA.\n")
        self.chat_display.insert("end", "Posez-moi des questions sur:\n")
        self.chat_display.insert("end", "• Horaires d'ouverture\n• Menu et spécialités\n• Réservations\n• Livraison\n• Paiement\n\n")
        self.chat_display.configure(state="disabled")
        
        # Zone de saisie
        input_frame = ctk.CTkFrame(f, fg_color="transparent")
        input_frame.pack(fill="x", padx=10, pady=10)
        
        self.chat_input = ctk.CTkEntry(input_frame, placeholder_text="Posez votre question...")
        self.chat_input.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.chat_input.bind("<Return>", lambda e: self._send_message())
        
        ctk.CTkButton(input_frame, text="Envoyer", width=100,
                      fg_color=COLORS["accent"], command=self._send_message).pack(side="right")
        
        # Boutons rapides
        quick_buttons = ctk.CTkFrame(f, fg_color="transparent")
        quick_buttons.pack(fill="x", padx=10, pady=(0, 10))
        
        for text in ["Horaires", "Menu", "Réservation", "Livraison"]:
            ctk.CTkButton(quick_buttons, text=text, width=100, height=30,
                         fg_color=COLORS["accent2"],
                         command=lambda t=text: self._quick_question(t)).pack(side="left", padx=5)
    
    def _send_message(self):
        message = self.chat_input.get().strip()
        if not message:
            return
        
        # Afficher le message
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", f"\n👤 Vous: {message}\n")
        
        # Obtenir la réponse IA
        response = RestaurantChatbot.process_message(message)
        self.chat_display.insert("end", f"🤖 Assistant: {response}\n")
        self.chat_display.see("end")
        self.chat_display.configure(state="disabled")
        
        self.chat_input.delete(0, "end")
    
    def _quick_question(self, question):
        self.chat_input.delete(0, "end")
        self.chat_input.insert(0, question)
        self._send_message()
    
    def _build_predictions_tab(self):
        f = self.tab_view.tab("📊 Prédictions Ventes")
        
        from datetime import datetime, timedelta
        
        predictions_frame = ctk.CTkFrame(f, fg_color=COLORS["card_bg"], corner_radius=10)
        predictions_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        ctk.CTkLabel(predictions_frame, text="📈 Prédiction des ventes",
                     font=("Segoe UI", 14, "bold")).pack(pady=10)
        
        # Prédictions pour les 7 prochains jours
        self.prediction_tree = make_table(predictions_frame, ["Date", "Jour", "Prédiction (DT)"])
        
        # Bouton rafraîchir
        ctk.CTkButton(predictions_frame, text="🔄 Calculer les prédictions",
                      fg_color=COLORS["accent"], command=self._refresh_predictions).pack(pady=10)
        
        self._refresh_predictions()
    
    def _refresh_predictions(self):
        clear_tree(self.prediction_tree)
        from datetime import datetime, timedelta
        
        jours_fr = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
        
        for i in range(7):
            date = datetime.now() + timedelta(days=i)
            prediction = SalesPredictor.predict_sales_for_day(date)
            
            self.prediction_tree.insert("", "end", values=(
                date.strftime("%d/%m/%Y"),
                jours_fr[date.weekday()],
                f"{prediction:.2f}"
            ))
    
    def _build_recommendations_tab(self):
        f = self.tab_view.tab("🎯 Recommandations")
        
        # Recommandations par popularité
        ctk.CTkLabel(f, text="🍽️ Plats tendances (recommandés par l'IA)",
                     font=("Segoe UI", 14, "bold")).pack(pady=(10, 5))
        
        self.trending_tree = make_table(f, ["Plat", "Score", "Raison"])
        
        # Bouton actualiser
        ctk.CTkButton(f, text="🔄 Analyser les tendances",
                      fg_color=COLORS["accent"], command=self._refresh_trending).pack(pady=10)
        
        self._refresh_trending()
    
    def _refresh_trending(self):
        clear_tree(self.trending_tree)
        trending = PopularityPredictor.predict_trending_plats()
        
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        
        for t in trending[:10]:
            cur.execute("SELECT nom FROM plats WHERE id = %s", (t["plat_id"],))
            plat = cur.fetchone()
            if plat:
                score_text = f"{t['score']:.0f}"
                reason = f"Moyenne: {t['avg_per_day']:.1f} commandes/jour"
                self.trending_tree.insert("", "end", values=(plat["nom"], score_text, reason))
        
        conn.close()
    
    def _build_analytics_tab(self):
        f = self.tab_view.tab("📈 Analytics")
        
        info_frame = ctk.CTkFrame(f, fg_color=COLORS["card_bg"], corner_radius=10)
        info_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkButton(info_frame, text="🔍 Analyser les anomalies",
                      fg_color=COLORS["warning"], command=self._show_anomalies).pack(pady=10)
        
        ctk.CTkButton(info_frame, text="👥 Segmentation clients",
                      fg_color=COLORS["accent2"], command=self._show_segmentation).pack(pady=10)
        
        # Meilleurs créneaux
        ctk.CTkLabel(f, text="⏰ Meilleurs créneaux horaires",
                     font=("Segoe UI", 14, "bold")).pack(pady=(10, 5))
        
        self.best_times_tree = make_table(f, ["Heure", "Commandes", "Chiffre d'affaires"])
        
        ctk.CTkButton(f, text="🔄 Analyser",
                      fg_color=COLORS["accent"], command=self._refresh_best_times).pack(pady=10)
        
        self._refresh_best_times()
    
    def _show_anomalies(self):
        anomalies = SalesAnalytics.detect_anomalies()
        
        if not anomalies:
            messagebox.showinfo("📊 Analyse", "Aucune anomalie détectée. Tout va bien !")
            return
        
        msg = "🚨 Anomalies détectées :\n\n"
        for a in anomalies:
            msg += f"{a['message']}\n💡 Suggestion: {a['suggestion']}\n\n"
        
        messagebox.showwarning("Alertes IA", msg)
    
    def _show_segmentation(self):
        segmentation = SalesAnalytics.get_customer_segmentation()
        
        msg = "👥 SEGMENTATION CLIENTS (IA)\n\n"
        msg += f"👑 VIP: {len(segmentation['vip'])} clients\n"
        msg += f"💎 Fidèles: {len(segmentation['fidele'])} clients\n"
        msg += f"🔄 Occasionnels: {len(segmentation['occasionnel'])} clients\n"
        msg += f"✨ Nouveaux: {len(segmentation['nouveau'])} clients\n\n"
        
        if segmentation["vip"]:
            msg += "Top clients VIP:\n"
            for c in segmentation["vip"][:5]:
                msg += f"  • {c['client_name']}: {c['total_depense']:.2f} DT ({c['total_commandes']} commandes)\n"
        
        messagebox.showinfo("Segmentation IA", msg)
    
    def _refresh_best_times(self):
        clear_tree(self.best_times_tree)
        best_times = SalesPredictor.get_best_selling_time()
        
        for t in best_times:
            self.best_times_tree.insert("", "end", values=(
                f"{t['heure']:02d}:00 - {t['heure']+1:02d}:00",
                t["nb_commandes"],
                f"{t['chiffre']:.2f} DT"
            ))
    
    def _build_stock_tab(self):
        f = self.tab_view.tab("📦 Stock Prédictif")
        
        ctk.CTkLabel(f, text="📦 Recommandations IA pour les commandes de stock",
                     font=("Segoe UI", 14, "bold")).pack(pady=(10, 5))
        
        ctk.CTkLabel(f, text="Basé sur les 30 derniers jours de ventes",
                     font=("Segoe UI", 11), text_color=COLORS["warning"]).pack()
        
        self.stock_tree = make_table(f, ["Plat", "Ventes moyennes/jour", "Stock recommandé (7j)"])
        
        ctk.CTkButton(f, text="🔄 Calculer les besoins",
                      fg_color=COLORS["accent"], command=self._refresh_stock_predictions).pack(pady=10)
        
        self._refresh_stock_predictions()
    
    def _refresh_stock_predictions(self):
        clear_tree(self.stock_tree)
        predictions = SalesPredictor.predict_stock_needed(7)
        
        for p in predictions[:15]:
            self.stock_tree.insert("", "end", values=(
                p["nom"],
                f"{p['avg_daily']:.1f}",
                p["recommended_stock"]
            ))
    
    def _load_initial_data(self):
        """Charge les données initiales"""
        self._refresh_predictions()
        self._refresh_trending()
        self._refresh_best_times()
        self._refresh_stock_predictions()