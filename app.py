"""
app.py
MediStock — Home Pharmacy Inventory & Medication Tracker
Main entry point: Tkinter GUI.

Run with:  python app.py
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

import database as db
import ml_predictor as ml


class MediStockApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MediStock — Medication Tracker")
        self.geometry("780x480")
        self.resizable(False, False)

        db.init_db()

        self._build_add_medicine_frame()
        self._build_medicine_table()
        self._build_action_buttons()

        self.refresh_table()

    # ---------- UI SECTIONS ----------

    def _build_add_medicine_frame(self):
        frame = ttk.LabelFrame(self, text="Add New Medicine")
        frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(frame, text="Name:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.name_entry = ttk.Entry(frame, width=20)
        self.name_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(frame, text="Quantity:").grid(row=0, column=2, padx=5, pady=5, sticky="e")
        self.qty_entry = ttk.Entry(frame, width=8)
        self.qty_entry.grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(frame, text="Daily dose:").grid(row=0, column=4, padx=5, pady=5, sticky="e")
        self.dose_entry = ttk.Entry(frame, width=8)
        self.dose_entry.grid(row=0, column=5, padx=5, pady=5)

        ttk.Label(frame, text="Expiry (YYYY-MM-DD):").grid(row=0, column=6, padx=5, pady=5, sticky="e")
        self.expiry_entry = ttk.Entry(frame, width=12)
        self.expiry_entry.grid(row=0, column=7, padx=5, pady=5)

        ttk.Button(frame, text="Add Medicine", command=self.add_medicine).grid(
            row=0, column=8, padx=10, pady=5
        )

    def _build_medicine_table(self):
        columns = ("id", "name", "quantity", "daily_dose", "expiry_date")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=12)
        for col, label, width in [
            ("id", "ID", 40),
            ("name", "Name", 160),
            ("quantity", "Qty Left", 80),
            ("daily_dose", "Daily Dose", 90),
            ("expiry_date", "Expiry", 110),
        ]:
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _build_action_buttons(self):
        frame = ttk.Frame(self)
        frame.pack(fill="x", padx=10, pady=(0, 10))

        ttk.Button(frame, text="Log Dose Taken Today", command=lambda: self.log_dose(True)).pack(
            side="left", padx=5
        )
        ttk.Button(frame, text="Log Dose Skipped Today", command=lambda: self.log_dose(False)).pack(
            side="left", padx=5
        )
        ttk.Button(frame, text="Predict Refill Date (ML)", command=self.predict_refill).pack(
            side="left", padx=5
        )
        ttk.Button(frame, text="Delete Selected", command=self.delete_medicine).pack(
            side="right", padx=5
        )

    # ---------- ACTIONS ----------

    def add_medicine(self):
        name = self.name_entry.get().strip()
        qty = self.qty_entry.get().strip()
        dose = self.dose_entry.get().strip()
        expiry = self.expiry_entry.get().strip() or None

        if not name or not qty or not dose:
            messagebox.showwarning("Missing info", "Name, quantity and daily dose are required.")
            return

        try:
            qty = int(qty)
            dose = int(dose)
        except ValueError:
            messagebox.showwarning("Invalid input", "Quantity and daily dose must be numbers.")
            return

        db.add_medicine(name, qty, dose, expiry)
        self.name_entry.delete(0, tk.END)
        self.qty_entry.delete(0, tk.END)
        self.dose_entry.delete(0, tk.END)
        self.expiry_entry.delete(0, tk.END)
        self.refresh_table()

    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for med in db.get_all_medicines():
            med_id, name, qty, dose, expiry, _ = med
            self.tree.insert("", "end", values=(med_id, name, qty, dose, expiry or "-"))

    def _get_selected_id(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("No selection", "Please select a medicine from the table first.")
            return None
        return self.tree.item(selected[0])["values"][0]

    def log_dose(self, taken: bool):
        med_id = self._get_selected_id()
        if med_id is None:
            return

        db.log_dose(med_id, taken, date.today().isoformat())

        # If taken, reduce quantity by the daily dose amount
        if taken:
            medicines = {m[0]: m for m in db.get_all_medicines()}
            med = medicines.get(med_id)
            if med:
                new_qty = max(med[2] - med[3], 0)
                db.update_quantity(med_id, new_qty)

        self.refresh_table()
        messagebox.showinfo("Logged", f"Dose {'taken' if taken else 'skipped'} logged for today.")

    def predict_refill(self):
        med_id = self._get_selected_id()
        if med_id is None:
            return

        medicines = {m[0]: m for m in db.get_all_medicines()}
        med = medicines.get(med_id)
        if not med:
            return

        _, name, qty, daily_dose, _, _ = med
        history = db.get_dose_history(med_id)
        result = ml.predict_days_remaining(qty, daily_dose, history)

        method_label = "Smart prediction (ML)" if result["method"] == "ml" else "Standard calculation"
        msg = (
            f"Medicine: {name}\n"
            f"Method: {method_label}\n"
            f"Estimated days remaining: {result['days_remaining']}\n"
            f"Predicted refill date: {result['refill_date']}\n\n"
            f"{result['note']}"
        )
        messagebox.showinfo("Refill Prediction", msg)

    def delete_medicine(self):
        med_id = self._get_selected_id()
        if med_id is None:
            return
        if messagebox.askyesno("Confirm", "Delete this medicine and its history?"):
            db.delete_medicine(med_id)
            self.refresh_table()


if __name__ == "__main__":
    app = MediStockApp()
    app.mainloop()
