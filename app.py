"""
NovaBank - a polished Streamlit banking app.

Run:  pip install streamlit pandas
      streamlit run bank_streamlit_pro.py

Uses the same data.json as your earlier versions. Old accounts (plain-int PINs,
no history) are upgraded automatically the first time they sign in.
"""
import hashlib
import hmac
import html
import json
import os
import random
import re
import secrets
import string
import tempfile
from datetime import datetime

import pandas as pd
import streamlit as st

DB_FILE = "data.json"
CURRENCY = "$"          # change to "₹", "€", ... if you like
MAX_DEPOSIT = 10000     # per transaction
MAX_ATTEMPTS = 5        # failed sign-ins per browser session


# ======================================================================
# Security helpers
# ======================================================================
def hash_pin(pin: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(8)
    digest = hashlib.pbkdf2_hmac("sha256", pin.encode(), salt.encode(), 100_000).hex()
    return f"pbkdf2${salt}${digest}"


def check_pin(stored, pin: str) -> bool:
    if not (pin.isdigit() and len(pin) == 4):
        return False
    if isinstance(stored, int):                      # legacy plain-text PIN
        return int(pin) == stored
    try:
        _, salt, _ = stored.split("$")
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(hash_pin(pin, salt), stored)


def money(value) -> str:
    return f"{CURRENCY}{value:,}"


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ======================================================================
# Backend
# ======================================================================
class Bank:
    def __init__(self, path: str = DB_FILE):
        self.path = path
        self.data: list[dict] = []
        if os.path.exists(path):
            try:
                with open(path, "r") as fs:
                    self.data = json.load(fs)
            except (json.JSONDecodeError, OSError):
                self.data = []

    # ---- persistence (atomic write so the file never ends up half-written)
    def _save(self):
        folder = os.path.dirname(os.path.abspath(self.path))
        fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
        with os.fdopen(fd, "w") as fs:
            json.dump(self.data, fs, indent=2)
        os.replace(tmp, self.path)

    # ---- lookup
    def get(self, acc_no: str):
        for u in self.data:
            if u["accountNo."] == acc_no:
                return u
        return None

    @staticmethod
    def _ensure_schema(user: dict) -> bool:
        """Upgrade old records. Returns True if anything changed."""
        changed = False
        if "transactions" not in user:
            user["transactions"] = []
            if user.get("balance", 0) > 0:
                user["transactions"].append(
                    {"time": now(), "type": "Opening balance",
                     "amount": user["balance"], "balance": user["balance"], "note": "Existing balance"}
                )
            changed = True
        if isinstance(user.get("pin"), int):
            user["pin"] = hash_pin(f"{user['pin']:04d}")
            changed = True
        if not isinstance(user.get("contact", ""), str):
            user["contact"] = str(user["contact"])
            changed = True
        return changed

    def authenticate(self, acc_no: str, pin: str):
        user = self.get(acc_no)
        if user is None or not check_pin(user["pin"], pin):
            return None
        if self._ensure_schema(user):        # migrate legacy data on first login
            self._save()
        return user

    # ---- account lifecycle
    def _new_account_no(self) -> str:
        existing = {u["accountNo."] for u in self.data}
        while True:
            chars = (random.choices(string.digits, k=3)
                     + random.choices(string.ascii_letters, k=2)
                     + random.choices("!@#$%^&*()", k=2))
            random.shuffle(chars)
            acc = "".join(chars)
            if acc not in existing:
                return acc

    def create(self, name, age, contact, email, pin) -> dict:
        user = {
            "name": name, "age": age, "contact": contact, "email": email,
            "pin": hash_pin(pin), "accountNo.": self._new_account_no(),
            "balance": 0,
            "transactions": [{"time": now(), "type": "Account opened",
                              "amount": 0, "balance": 0, "note": ""}],
        }
        self.data.append(user)
        self._save()
        return user

    def delete(self, user):
        self.data.remove(user)
        self._save()

    # ---- money
    @staticmethod
    def _log(user, kind, amount, note=""):
        user["transactions"].append(
            {"time": now(), "type": kind, "amount": amount,
             "balance": user["balance"], "note": note}
        )

    def deposit(self, user, amount, note=""):
        user["balance"] += amount
        self._log(user, "Deposit", amount, note)
        self._save()

    def withdraw(self, user, amount, note=""):
        user["balance"] -= amount
        self._log(user, "Withdrawal", amount, note)
        self._save()

    def transfer(self, user, target, amount, note=""):
        user["balance"] -= amount
        target["balance"] += amount
        self._ensure_schema(target)
        self._log(user, "Transfer out", amount, f"To {target['accountNo.']}" + (f" - {note}" if note else ""))
        self._log(target, "Transfer in", amount, f"From {user['accountNo.']}" + (f" - {note}" if note else ""))
        self._save()

    # ---- profile
    def update_profile(self, user, changes: dict):
        user.update(changes)
        self._save()

    def change_pin(self, user, new_pin):
        user["pin"] = hash_pin(new_pin)
        self._save()


# ======================================================================
# Styling
# ======================================================================
CSS = """
<style>
#MainMenu, footer {visibility: hidden;}
.block-container,
[data-testid="stMainBlockContainer"] {
    padding-top: 5rem;
    padding-bottom: 2.5rem;
    max-width: 1100px;
}

.hero {
    background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 55%, #db2777 100%);
    color: #fff; border-radius: 22px; padding: 28px 34px; margin: 0.5rem 0 1.1rem;
    box-shadow: 0 14px 34px rgba(79, 70, 229, .30);
}
.hero .label  {opacity: .8; font-size: .78rem; letter-spacing: .12em; text-transform: uppercase;}
.hero .amount {font-size: 3rem; font-weight: 700; line-height: 1.15; margin: 2px 0 10px;}
.hero .meta   {opacity: .9; font-size: .95rem; display: flex; gap: 28px; flex-wrap: wrap;}

[data-testid="stMetric"] {
    background: rgba(127, 127, 127, .09); border-radius: 16px; padding: 14px 18px;
    border: 1px solid rgba(127, 127, 127, .15);
}
.stTabs [data-baseweb="tab-list"] {
    gap: 6px; padding-top: 0.25rem; overflow-x: auto; scrollbar-width: none;
}
.stTabs [data-baseweb="tab-list"]::-webkit-scrollbar {display: none;}
.stTabs [data-baseweb="tab"] {
    border-radius: 12px 12px 0 0; padding: 10px 16px; font-weight: 600;
    white-space: nowrap;
}
div[data-testid="stForm"] {
    border-radius: 18px; border: 1px solid rgba(127, 127, 127, .20);
    padding: 22px 24px; background: rgba(127, 127, 127, .04);
}
.stButton > button, .stFormSubmitButton > button {border-radius: 12px; font-weight: 600;}

.brand {text-align: center; margin: 0.25rem 0 .4rem;}
.brand .logo {font-size: 3rem;}
.brand .name {font-size: 2rem; font-weight: 800;
    background: linear-gradient(90deg, #4f46e5, #db2777); -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;}
.brand .tag {opacity: .65;}
.avatar {width: 54px; height: 54px; border-radius: 50%; display: flex; align-items: center;
    justify-content: center; font-weight: 700; font-size: 1.2rem; color: #fff;
    background: linear-gradient(135deg, #4f46e5, #db2777); margin-bottom: 6px;}
</style>
"""


# ======================================================================
# Small UI helpers
# ======================================================================
def toast(msg: str, ok: bool = True):
    st.session_state["_toast"] = (msg, "✅" if ok else "⚠️")


def show_toast():
    t = st.session_state.pop("_toast", None)
    if t:
        st.toast(t[0], icon=t[1])


def valid_email(s: str) -> bool:
    return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", s) is not None


def valid_contact(s: str) -> bool:
    return s.isdigit() and 7 <= len(s) <= 15


def pin_input(label="PIN", key=None):
    return st.text_input(label, type="password", max_chars=4, key=key, placeholder="••••").strip()


def initials(name: str) -> str:
    parts = name.split()
    return "".join(p[0] for p in parts[:2]).upper() or "?"


def logout():
    for k in ("acc", "fails"):
        st.session_state.pop(k, None)
    st.rerun()


# ======================================================================
# Pages
# ======================================================================
def auth_page(bank: Bank):
    st.markdown(
        '<div class="brand"><div class="logo">🏦</div><div class="name">NovaBank</div>'
        '<div class="tag">Simple, secure, instant banking</div></div>',
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 1.6, 1])
    with mid:
        tab_in, tab_up = st.tabs(["🔐 Sign in", "✨ Open account"])

        with tab_in:
            fails = st.session_state.get("fails", 0)
            if fails >= MAX_ATTEMPTS:
                st.error("Too many failed attempts. Refresh the page to try again.")
            else:
                with st.form("login_form"):
                    acc = st.text_input("Account number")
                    pin = pin_input("4-digit PIN")
                    go = st.form_submit_button("Sign in", type="primary", use_container_width=True)
                if go:
                    user = bank.authenticate(acc.strip(), pin)
                    if user:
                        st.session_state["acc"] = user["accountNo."]
                        st.session_state["fails"] = 0
                        toast(f"Welcome back, {user['name'].split()[0]}!")
                        st.rerun()
                    else:
                        st.session_state["fails"] = fails + 1
                        left = MAX_ATTEMPTS - st.session_state["fails"]
                        st.error(f"Incorrect account number or PIN. {left} attempt(s) left.")

        with tab_up:
            with st.form("signup_form"):
                name = st.text_input("Full name")
                c1, c2 = st.columns(2)
                age = c1.number_input("Age", min_value=0, max_value=120, value=18, step=1)
                contact = c2.text_input("Contact number")
                email = st.text_input("Email")
                p1, p2 = st.columns(2)
                pin = p1.text_input("Choose 4-digit PIN", type="password", max_chars=4)
                pin2 = p2.text_input("Confirm PIN", type="password", max_chars=4)
                go = st.form_submit_button("Create my account", type="primary", use_container_width=True)
            if go:
                if not name.strip():
                    st.error("Please enter your name.")
                elif age < 18:
                    st.error("You must be 18 or older to open an account.")
                elif not valid_contact(contact.strip()):
                    st.error("Contact must be 7-15 digits.")
                elif not valid_email(email.strip()):
                    st.error("Enter a valid email address.")
                elif not (pin.isdigit() and len(pin) == 4):
                    st.error("PIN must be exactly 4 digits.")
                elif pin != pin2:
                    st.error("PINs do not match.")
                else:
                    user = bank.create(name.strip(), int(age), contact.strip(), email.strip(), pin)
                    st.session_state["acc"] = user["accountNo."]
                    toast("Account created! Your account number is in the sidebar - keep it safe.")
                    st.rerun()


def tab_dashboard(user):
    txns = user["transactions"]
    st.markdown(
        f"""
        <div class="hero">
          <div class="label">Available balance</div>
          <div class="amount">{html.escape(money(user['balance']))}</div>
          <div class="meta">
            <span>👤 {html.escape(user['name'])}</span>
            <span>🔢 {html.escape(user['accountNo.'])}</span>
            <span>📅 Last activity: {html.escape(txns[-1]['time']) if txns else '-'}</span>
          </div>
        </div>""",
        unsafe_allow_html=True,
    )

    money_in = sum(t["amount"] for t in txns if t["type"] in ("Deposit", "Transfer in"))
    money_out = sum(t["amount"] for t in txns if t["type"] in ("Withdrawal", "Transfer out"))
    m1, m2, m3 = st.columns(3)
    m1.metric("Total money in", money(money_in))
    m2.metric("Total money out", money(money_out))
    m3.metric("Transactions", len([t for t in txns if t["amount"] > 0]))

    left, right = st.columns([1.6, 1])
    with left:
        st.markdown("##### 📈 Balance over time")
        if len(txns) >= 2:
            df = pd.DataFrame(txns)
            df["time"] = pd.to_datetime(df["time"])
            st.area_chart(df, x="time", y="balance", height=260)
        else:
            st.info("Make a deposit to see your balance trend.")
    with right:
        st.markdown("##### 🕒 Recent activity")
        recent = [t for t in txns if t["amount"] > 0][-5:][::-1]
        if not recent:
            st.caption("No transactions yet.")
        for t in recent:
            sign = "+" if t["type"] in ("Deposit", "Transfer in", "Opening balance") else "-"
            icon = "🟢" if sign == "+" else "🔴"
            st.markdown(f"{icon} **{t['type']}** &nbsp; `{sign}{money(t['amount'])}`  \n"
                        f"<small style='opacity:.65'>{t['time']}</small>", unsafe_allow_html=True)


def tab_deposit(bank, user):
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        st.markdown("#### Add money")
        with st.form("deposit_form"):
            amount = st.number_input(f"Amount (max {money(MAX_DEPOSIT)})", min_value=0, step=100, value=0)
            note = st.text_input("Note (optional)")
            go = st.form_submit_button("Deposit", type="primary", use_container_width=True)
        if go:
            if amount <= 0:
                st.error("Enter an amount greater than 0.")
            elif amount > MAX_DEPOSIT:
                st.error(f"Maximum deposit is {money(MAX_DEPOSIT)} per transaction.")
            else:
                bank.deposit(user, int(amount), note.strip())
                toast(f"Deposited {money(int(amount))}")
                st.rerun()


def tab_withdraw(bank, user):
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        st.markdown("#### Withdraw money")
        st.caption(f"Available: {money(user['balance'])}")
        with st.form("withdraw_form"):
            amount = st.number_input("Amount", min_value=0, step=100, value=0)
            note = st.text_input("Note (optional)")
            pin = pin_input("Confirm with your PIN")
            go = st.form_submit_button("Withdraw", type="primary", use_container_width=True)
        if go:
            if not check_pin(user["pin"], pin):
                st.error("Incorrect PIN.")
            elif amount <= 0:
                st.error("Enter an amount greater than 0.")
            elif amount > user["balance"]:
                st.error("Insufficient funds.")
            else:
                bank.withdraw(user, int(amount), note.strip())
                toast(f"Withdrew {money(int(amount))}")
                st.rerun()


def tab_transfer(bank, user):
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        st.markdown("#### Send money")
        st.caption(f"Available: {money(user['balance'])}")
        with st.form("transfer_form"):
            to_acc = st.text_input("Recipient account number")
            amount = st.number_input("Amount", min_value=0, step=100, value=0)
            note = st.text_input("Note (optional)")
            pin = pin_input("Confirm with your PIN")
            go = st.form_submit_button("Send", type="primary", use_container_width=True)
        if go:
            target = bank.get(to_acc.strip())
            if not check_pin(user["pin"], pin):
                st.error("Incorrect PIN.")
            elif target is None:
                st.error("Recipient account not found.")
            elif target is user:
                st.error("You cannot send money to yourself.")
            elif amount <= 0:
                st.error("Enter an amount greater than 0.")
            elif amount > user["balance"]:
                st.error("Insufficient funds.")
            else:
                bank.transfer(user, target, int(amount), note.strip())
                toast(f"Sent {money(int(amount))} to {target['name']}")
                st.rerun()


def tab_history(user):
    txns = [t for t in user["transactions"] if t["type"] != "Account opened"]
    if not txns:
        st.info("No transactions yet.")
        return
    df = pd.DataFrame(txns)[::-1].reset_index(drop=True)
    kinds = sorted(df["type"].unique())
    picked = st.multiselect("Filter by type", kinds, default=kinds)
    view = df[df["type"].isin(picked)].rename(
        columns={"time": "Date", "type": "Type", "amount": "Amount", "balance": "Balance after", "note": "Note"}
    )
    st.dataframe(
        view, use_container_width=True, hide_index=True,
        column_config={
            "Amount": st.column_config.NumberColumn(format=f"{CURRENCY}%d"),
            "Balance after": st.column_config.NumberColumn(format=f"{CURRENCY}%d"),
        },
    )
    st.download_button("⬇️ Download CSV", view.to_csv(index=False).encode(),
                       "transactions.csv", "text/csv")


def tab_profile(bank, user):
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Personal details")
        with st.form("profile_form"):
            name = st.text_input("Name", value=user["name"])
            email = st.text_input("Email", value=user["email"])
            contact = st.text_input("Contact", value=str(user["contact"]))
            st.text_input("Account number", value=user["accountNo."], disabled=True)
            pin = pin_input("Confirm with your PIN")
            go = st.form_submit_button("Save changes", type="primary", use_container_width=True)
        if go:
            if not check_pin(user["pin"], pin):
                st.error("Incorrect PIN.")
            elif not name.strip():
                st.error("Name cannot be empty.")
            elif not valid_email(email.strip()):
                st.error("Enter a valid email.")
            elif not valid_contact(contact.strip()):
                st.error("Contact must be 7-15 digits.")
            else:
                bank.update_profile(user, {"name": name.strip(), "email": email.strip(),
                                           "contact": contact.strip()})
                toast("Profile updated")
                st.rerun()
    with c2:
        st.markdown("#### Change PIN")
        with st.form("pin_form"):
            old = pin_input("Current PIN")
            new1 = pin_input("New PIN")
            new2 = pin_input("Confirm new PIN")
            go = st.form_submit_button("Update PIN", use_container_width=True)
        if go:
            if not check_pin(user["pin"], old):
                st.error("Current PIN is incorrect.")
            elif not (new1.isdigit() and len(new1) == 4):
                st.error("New PIN must be exactly 4 digits.")
            elif new1 != new2:
                st.error("New PINs do not match.")
            else:
                bank.change_pin(user, new1)
                toast("PIN changed")
                st.rerun()

    with st.expander("⚠️ Danger zone - delete account"):
        with st.form("delete_form"):
            st.warning("This permanently removes your account and history.")
            pin = pin_input("Enter your PIN")
            sure = st.checkbox("I understand this cannot be undone")
            go = st.form_submit_button("Delete my account")
        if go:
            if not check_pin(user["pin"], pin):
                st.error("Incorrect PIN.")
            elif not sure:
                st.error("Please tick the confirmation box.")
            else:
                bank.delete(user)
                toast("Account deleted", ok=True)
                logout()


def sidebar(user):
    with st.sidebar:
        st.markdown(f'<div class="avatar">{html.escape(initials(user["name"]))}</div>', unsafe_allow_html=True)
        st.markdown(f"**{user['name']}**")
        st.caption("Account number")
        st.code(user["accountNo."], language=None)
        st.metric("Balance", money(user["balance"]))
        st.divider()
        if st.button("🚪 Sign out", use_container_width=True):
            logout()


# ======================================================================
# App entry
# ======================================================================
st.set_page_config(page_title="NovaBank", page_icon="🏦", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

bank = Bank()                       # always fresh from disk
acc = st.session_state.get("acc")
user = bank.get(acc) if acc else None

if user is None:
    st.session_state.pop("acc", None)
    auth_page(bank)
else:
    Bank._ensure_schema(user)
    sidebar(user)
    tabs = st.tabs(["🏠 Dashboard", "➕ Deposit", "➖ Withdraw", "🔁 Transfer", "📜 History", "⚙️ Profile"])
    with tabs[0]:
        tab_dashboard(user)
    with tabs[1]:
        tab_deposit(bank, user)
    with tabs[2]:
        tab_withdraw(bank, user)
    with tabs[3]:
        tab_transfer(bank, user)
    with tabs[4]:
        tab_history(user)
    with tabs[5]:
        tab_profile(bank, user)

show_toast()