import json
import os
import random
import string
import tkinter as tk
from tkinter import ttk, messagebox

DB_FILE = "data.json"


# ----------------------------------------------------------------------
# Backend (no UI code here, so it can be tested or reused separately)
# ----------------------------------------------------------------------
class Bank:
    def __init__(self, path=DB_FILE):
        self.path = path
        self.data = []
        if os.path.exists(path):
            try:
                with open(path, "r") as fs:
                    self.data = json.load(fs)
            except (json.JSONDecodeError, OSError) as err:
                print(f"Could not read {path}: {err}")

    def _save(self):
        with open(self.path, "w") as fs:
            json.dump(self.data, fs, indent=2)

    @staticmethod
    def _generate_account_no():
        digits = random.choices(string.digits, k=3)
        alpha = random.choices(string.ascii_letters, k=2)
        special = random.choices("!@#$%^&*()", k=2)
        chars = digits + alpha + special
        random.shuffle(chars)
        return "".join(chars)

    def _unique_account_no(self):
        existing = {u["accountNo."] for u in self.data}
        while True:
            acc = self._generate_account_no()
            if acc not in existing:
                return acc

    def find(self, account_no, pin):
        for u in self.data:
            if u["accountNo."] == account_no and u["pin"] == pin:
                return u
        return None

    def create(self, name, age, contact, email, pin):
        info = {
            "name": name,
            "age": age,
            "contact": contact,
            "email": email,
            "pin": pin,
            "accountNo.": self._unique_account_no(),
            "balance": 0,
        }
        self.data.append(info)
        self._save()
        return info

    def deposit(self, user, amount):
        user["balance"] += amount
        self._save()

    def withdraw(self, user, amount):
        user["balance"] -= amount
        self._save()

    def update(self, user, changes):
        user.update(changes)
        self._save()

    def delete(self, user):
        self.data.remove(user)
        self._save()


# ----------------------------------------------------------------------
# GUI
# ----------------------------------------------------------------------
class BankApp:
    MAX_DEPOSIT = 10000

    def __init__(self, root):
        self.bank = Bank()
        self.root = root
        root.title("Bank Management System")
        root.geometry("340x420")
        root.resizable(False, False)

        ttk.Label(root, text="Bank Management", font=("Segoe UI", 16, "bold")).pack(pady=18)

        buttons = [
            ("Create Account", self.create_account),
            ("Deposit Money", self.deposit_money),
            ("Withdraw Money", self.withdraw_money),
            ("Show Details", self.show_details),
            ("Update Details", self.update_details),
            ("Delete Account", self.delete_account),
            ("Exit", root.destroy),
        ]
        for text, cmd in buttons:
            ttk.Button(root, text=text, command=cmd).pack(fill="x", padx=40, pady=4, ipady=4)

    # ---------- helpers ----------
    def open_form(self, title, fields, on_submit, button_text="Submit"):
        """fields: list of (key, label, is_secret). on_submit(values: dict, window)."""
        win = tk.Toplevel(self.root)
        win.title(title)
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()

        frame = ttk.Frame(win, padding=16)
        frame.pack()
        entries = {}
        for row, (key, label, secret) in enumerate(fields):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=5, padx=(0, 10))
            e = ttk.Entry(frame, width=28, show="*" if secret else "")
            e.grid(row=row, column=1, pady=5)
            entries[key] = e

        def submit():
            values = {k: e.get().strip() for k, e in entries.items()}
            on_submit(values, win)

        ttk.Button(frame, text=button_text, command=submit).grid(
            row=len(fields), column=0, columnspan=2, pady=(12, 0), ipadx=20
        )
        first = next(iter(entries.values()))
        first.focus()
        win.bind("<Return>", lambda _e: submit())
        return win

    @staticmethod
    def _valid_pin(pin):
        return pin.isdigit() and len(pin) == 4

    def _login(self, values):
        """Return user dict or None (shows an error)."""
        if not self._valid_pin(values["pin"]):
            messagebox.showerror("Error", "PIN must be exactly 4 digits.")
            return None
        user = self.bank.find(values["acc"], int(values["pin"]))
        if user is None:
            messagebox.showerror("Error", "No such user exists.")
        return user

    LOGIN_FIELDS = [("acc", "Account number:", False), ("pin", "4-digit PIN:", True)]

    # ---------- actions ----------
    def create_account(self):
        fields = [
            ("name", "Name:", False),
            ("age", "Age:", False),
            ("contact", "Contact:", False),
            ("email", "Email:", False),
            ("pin", "4-digit PIN:", True),
        ]

        def submit(v, win):
            if not v["name"]:
                return messagebox.showerror("Error", "Name is required.", parent=win)
            if not v["age"].isdigit() or int(v["age"]) < 18:
                return messagebox.showerror("Error", "You must be 18 or older.", parent=win)
            if not v["contact"].isdigit():
                return messagebox.showerror("Error", "Contact must be numeric.", parent=win)
            if "@" not in v["email"]:
                return messagebox.showerror("Error", "Enter a valid email.", parent=win)
            if not self._valid_pin(v["pin"]):
                return messagebox.showerror("Error", "PIN must be exactly 4 digits.", parent=win)

            info = self.bank.create(v["name"], int(v["age"]), int(v["contact"]), v["email"], int(v["pin"]))
            win.clipboard_clear()
            win.clipboard_append(info["accountNo."])
            messagebox.showinfo(
                "Account Created",
                f"Account created successfully!\n\nAccount No: {info['accountNo.']}\n"
                "(copied to clipboard - keep it safe)",
                parent=win,
            )
            win.destroy()

        self.open_form("Create Account", fields, submit, "Create")

    def deposit_money(self):
        fields = self.LOGIN_FIELDS + [("amount", "Amount to deposit:", False)]

        def submit(v, win):
            user = self._login(v)
            if not user:
                return
            if not v["amount"].isdigit() or int(v["amount"]) <= 0:
                return messagebox.showerror("Error", "Enter a valid positive amount.", parent=win)
            amount = int(v["amount"])
            if amount > self.MAX_DEPOSIT:
                return messagebox.showerror(
                    "Error", f"Maximum deposit is {self.MAX_DEPOSIT} at a time.", parent=win
                )
            self.bank.deposit(user, amount)
            messagebox.showinfo("Success", f"Deposited {amount}.\nNew balance: {user['balance']}", parent=win)
            win.destroy()

        self.open_form("Deposit Money", fields, submit, "Deposit")

    def withdraw_money(self):
        fields = self.LOGIN_FIELDS + [("amount", "Amount to withdraw:", False)]

        def submit(v, win):
            user = self._login(v)
            if not user:
                return
            if not v["amount"].isdigit() or int(v["amount"]) <= 0:
                return messagebox.showerror("Error", "Enter a valid positive amount.", parent=win)
            amount = int(v["amount"])
            if amount > user["balance"]:
                return messagebox.showerror("Error", "Insufficient funds.", parent=win)
            self.bank.withdraw(user, amount)
            messagebox.showinfo("Success", f"Withdrew {amount}.\nNew balance: {user['balance']}", parent=win)
            win.destroy()

        self.open_form("Withdraw Money", fields, submit, "Withdraw")

    def show_details(self):
        def submit(v, win):
            user = self._login(v)
            if not user:
                return
            win.destroy()
            top = tk.Toplevel(self.root)
            top.title("Account Details")
            top.resizable(False, False)
            frame = ttk.Frame(top, padding=16)
            frame.pack()
            for row, (key, value) in enumerate(user.items()):
                shown = "****" if key == "pin" else value
                ttk.Label(frame, text=f"{key}:", font=("Segoe UI", 10, "bold")).grid(
                    row=row, column=0, sticky="w", padx=(0, 14), pady=3
                )
                ttk.Label(frame, text=str(shown)).grid(row=row, column=1, sticky="w", pady=3)
            ttk.Button(frame, text="Close", command=top.destroy).grid(
                row=len(user), column=0, columnspan=2, pady=(12, 0)
            )

        self.open_form("Show Details", self.LOGIN_FIELDS, submit, "Show")

    def update_details(self):
        def step1(v, win):
            user = self._login(v)
            if not user:
                return
            win.destroy()
            self._update_form(user)

        self.open_form("Update Details - Login", self.LOGIN_FIELDS, step1, "Next")

    def _update_form(self, user):
        fields = [
            ("name", "New name:", False),
            ("age", "New age:", False),
            ("contact", "New contact:", False),
            ("email", "New email:", False),
            ("pin", "New PIN:", True),
        ]

        def submit(v, win):
            changes = {}
            if v["name"]:
                changes["name"] = v["name"]
            if v["age"]:
                if not v["age"].isdigit() or int(v["age"]) < 18:
                    return messagebox.showerror("Error", "Age must be 18 or older.", parent=win)
                changes["age"] = int(v["age"])
            if v["contact"]:
                if not v["contact"].isdigit():
                    return messagebox.showerror("Error", "Contact must be numeric.", parent=win)
                changes["contact"] = int(v["contact"])
            if v["email"]:
                if "@" not in v["email"]:
                    return messagebox.showerror("Error", "Enter a valid email.", parent=win)
                changes["email"] = v["email"]
            if v["pin"]:
                if not self._valid_pin(v["pin"]):
                    return messagebox.showerror("Error", "PIN must be exactly 4 digits.", parent=win)
                changes["pin"] = int(v["pin"])

            if not changes:
                return messagebox.showinfo("Nothing to update", "No changes entered.", parent=win)
            self.bank.update(user, changes)
            messagebox.showinfo("Success", "Details updated successfully.", parent=win)
            win.destroy()

        win = self.open_form("Update Details (leave blank to keep)", fields, submit, "Update")
        ttk.Label(
            win, text="Account number and balance cannot be changed.", foreground="gray"
        ).pack(pady=(0, 10))

    def delete_account(self):
        def submit(v, win):
            user = self._login(v)
            if not user:
                return
            if messagebox.askyesno("Confirm", "Do you really want to delete your account?", parent=win):
                self.bank.delete(user)
                messagebox.showinfo("Deleted", "User deleted successfully.", parent=win)
                win.destroy()

        self.open_form("Delete Account", self.LOGIN_FIELDS, submit, "Delete")


if __name__ == "__main__":
    root = tk.Tk()
    BankApp(root)
    root.mainloop()