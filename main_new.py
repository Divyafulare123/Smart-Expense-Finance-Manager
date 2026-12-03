import customtkinter as ctk
import sqlite3
import hashlib
import os
import csv
from datetime import date, datetime
from tkinter import messagebox, filedialog
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

os.makedirs("database", exist_ok=True)
os.makedirs("exports", exist_ok=True)

DB = "database/finance.db"


def connect():
    return sqlite3.connect(DB)


def setup_database():
    with connect() as db:
        db.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )""")

        db.execute("""
        CREATE TABLE IF NOT EXISTS transactions(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            kind TEXT,
            amount REAL,
            category TEXT,
            description TEXT,
            txn_date TEXT
        )""")

        db.execute("""
        CREATE TABLE IF NOT EXISTS budgets(
            user_id INTEGER,
            month TEXT,
            amount REAL,
            PRIMARY KEY(user_id, month)
        )""")


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


class FinanceApp(ctk.CTk):

    def __init__(self):
        super().__init__()
        setup_database()

        self.title("Smart Expense & Finance Manager")
        self.geometry("1150x750")
        self.minsize(950, 600)
        self.configure(fg_color="#0B1220")

        self.user_id = None
        self.username = ""

        self.login_page()

    def clear(self):
        for widget in self.winfo_children():
            widget.destroy()

    def label(self, parent, text, size=14, color="#FFFFFF"):
        return ctk.CTkLabel(
            parent,
            text=text,
            font=("Arial", size, "bold"),
            text_color=color
        )

    def entry(self, parent, placeholder):
        return ctk.CTkEntry(
            parent,
            placeholder_text=placeholder,
            height=40,
            corner_radius=8
        )

    def button(self, parent, text, command):
        return ctk.CTkButton(
            parent,
            text=text,
            command=command,
            height=38,
            corner_radius=9
        )

    # LOGIN PAGE

    def login_page(self):
        self.clear()

        frame = ctk.CTkFrame(self, fg_color="#111C2E")
        frame.place(relx=0.5, rely=0.5, anchor="center")

        self.label(frame, "SMART FINANCE", 28, "#16C784").pack(pady=25)

        username = self.entry(frame, "Username")
        username.pack(padx=40, pady=10)

        password = self.entry(frame, "Password")
        password.configure(show="*")
        password.pack(padx=40, pady=10)

        def login():
            with connect() as db:
                user = db.execute(
                    "SELECT id,username FROM users WHERE username=? AND password=?",
                    (username.get().strip(), hash_password(password.get()))
                ).fetchone()

            if user:
                self.user_id = user[0]
                self.username = user[1]
                self.dashboard()
            else:
                messagebox.showerror(
                    "Login Error",
                    "Invalid username or password"
                )

        self.button(frame, "LOGIN", login).pack(
            fill="x", padx=40, pady=10
        )

        self.button(
            frame, "CREATE ACCOUNT", self.register_page
        ).pack(fill="x", padx=40, pady=(0, 25))

        password.bind("<Return>", lambda event: login())

    # REGISTER PAGE

    def register_page(self):
        self.clear()

        frame = ctk.CTkFrame(self, fg_color="#111C2E")
        frame.place(relx=0.5, rely=0.5, anchor="center")

        self.label(frame, "CREATE ACCOUNT", 26, "#16C784").pack(pady=25)

        username = self.entry(frame, "Username")
        username.pack(padx=40, pady=10)

        password = self.entry(frame, "Password")
        password.configure(show="*")
        password.pack(padx=40, pady=10)

        confirm = self.entry(frame, "Confirm Password")
        confirm.configure(show="*")
        confirm.pack(padx=40, pady=10)

        def register():
            name = username.get().strip()
            pwd = password.get()

            if not name or not pwd:
                messagebox.showwarning("Warning", "Fill all fields")
                return

            if pwd != confirm.get():
                messagebox.showerror("Error", "Passwords do not match")
                return

            try:
                with connect() as db:
                    db.execute(
                        "INSERT INTO users(username,password) VALUES(?,?)",
                        (name, hash_password(pwd))
                    )

                messagebox.showinfo(
                    "Success", "Account created successfully!"
                )
                self.login_page()

            except sqlite3.IntegrityError:
                messagebox.showerror(
                    "Error", "Username already exists"
                )

        self.button(frame, "REGISTER", register).pack(
            fill="x", padx=40, pady=10
        )

        self.button(
            frame, "BACK TO LOGIN", self.login_page
        ).pack(fill="x", padx=40, pady=(0, 25))

    # MAIN DASHBOARD

    def dashboard(self):
        self.clear()

        sidebar = ctk.CTkFrame(
            self, width=220, fg_color="#111C2E"
        )
        sidebar.pack(side="left", fill="y", padx=10, pady=10)
        sidebar.pack_propagate(False)

        self.label(
            sidebar, "SMART FINANCE", 21, "#16C784"
        ).pack(pady=25)

        self.label(
            sidebar, "Welcome " + self.username, 14
        ).pack(pady=10)

        menu = [
            ("Dashboard", self.dashboard),
            ("Add Transaction", self.add_transaction),
            ("Transactions", self.transactions_page),
            ("Monthly Budget", self.budget_page),
            ("Analytics", self.analytics_page),
            ("Export CSV", self.export_csv),
            ("PDF Report", self.export_pdf),
            ("Logout", self.logout)
        ]

        for name, command in menu:
            self.button(sidebar, name, command).pack(
                fill="x", padx=15, pady=7
            )

        self.content = ctk.CTkFrame(
            self, fg_color="#0B1220"
        )
        self.content.pack(
            side="right", fill="both", expand=True,
            padx=10, pady=10
        )

        self.show_dashboard()

    def show_dashboard(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        self.label(
            self.content, "Financial Dashboard", 28, "#16C784"
        ).pack(anchor="w", padx=25, pady=25)

        month = date.today().strftime("%Y-%m")

        with connect() as db:
            income = db.execute(
                """SELECT COALESCE(SUM(amount),0)
                FROM transactions
                WHERE user_id=? AND kind='Income' AND txn_date LIKE ?""",
                (self.user_id, month + "%")
            ).fetchone()[0]

            expense = db.execute(
                """SELECT COALESCE(SUM(amount),0)
                FROM transactions
                WHERE user_id=? AND kind='Expense' AND txn_date LIKE ?""",
                (self.user_id, month + "%")
            ).fetchone()[0]

        balance = income - expense

        cards = ctk.CTkFrame(
            self.content, fg_color="transparent"
        )
        cards.pack(fill="x", padx=15)

        values = [
            ("Monthly Income", income, "#16C784"),
            ("Monthly Expenses", expense, "#FF6B6B"),
            ("Available Balance", balance, "#4DA3FF")
        ]

        for title, amount, color in values:
            card = ctk.CTkFrame(
                cards, fg_color="#172438", corner_radius=15
            )
            card.pack(
                side="left", expand=True, fill="both",
                padx=8, pady=10
            )

            self.label(card, title, 15).pack(pady=(20, 10))
            self.label(
                card, f"₹ {amount:,.2f}", 24, color
            ).pack(pady=(0, 20))

        self.label(
            self.content,
            "Track your income, expenses and savings in one place.",
            16
        ).pack(pady=35)

        self.button(
            self.content, "＋ ADD NEW TRANSACTION",
            self.add_transaction
        ).pack(pady=10)

    # ADD TRANSACTION

    def add_transaction(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        self.label(
            self.content, "Add New Transaction", 27, "#16C784"
        ).pack(pady=25)

        kind = ctk.CTkOptionMenu(
            self.content, values=["Income", "Expense"]
        )
        kind.pack(pady=10)

        amount = self.entry(self.content, "Amount")
        amount.pack(pady=10)

        category = ctk.CTkOptionMenu(
            self.content,
            values=[
                "Salary", "Business", "Food", "Travel",
                "Shopping", "Bills", "Education",
                "Health", "Entertainment", "Other"
            ]
        )
        category.pack(pady=10)

        description = self.entry(self.content, "Description")
        description.pack(pady=10)

        txn_date = self.entry(
            self.content, "Date (YYYY-MM-DD)"
        )
        txn_date.insert(0, str(date.today()))
        txn_date.pack(pady=10)

        def save():
            try:
                value = float(amount.get())

                if value <= 0:
                    raise ValueError

                datetime.strptime(txn_date.get(), "%Y-%m-%d")

                with connect() as db:
                    db.execute(
                        """INSERT INTO transactions
                        (user_id,kind,amount,category,description,txn_date)
                        VALUES(?,?,?,?,?,?)""",
                        (
                            self.user_id,
                            kind.get(),
                            value,
                            category.get(),
                            description.get(),
                            txn_date.get()
                        )
                    )

                messagebox.showinfo(
                    "Success", "Transaction saved successfully!"
                )
                self.show_dashboard()

            except ValueError:
                messagebox.showerror(
                    "Error", "Enter a valid amount and date"
                )

        self.button(
            self.content, "SAVE TRANSACTION", save
        ).pack(pady=20)

    # TRANSACTIONS PAGE

    def transactions_page(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        self.label(
            self.content, "All Transactions", 27, "#16C784"
        ).pack(pady=20)

        search = self.entry(
            self.content, "Search by category or description"
        )
        search.pack(fill="x", padx=25, pady=10)

        table = ctk.CTkScrollableFrame(
            self.content, fg_color="#111C2E"
        )
        table.pack(fill="both", expand=True, padx=20, pady=10)

        def load():
            for widget in table.winfo_children():
                widget.destroy()

            with connect() as db:
                rows = db.execute(
                    """SELECT id,kind,amount,category,description,txn_date
                    FROM transactions WHERE user_id=?
                    ORDER BY txn_date DESC""",
                    (self.user_id,)
                ).fetchall()

            term = search.get().lower()

            for row in rows:
                if term and term not in str(row).lower():
                    continue

                line = ctk.CTkFrame(
                    table, fg_color="#1B2A40"
                )
                line.pack(fill="x", pady=5, padx=5)

                info = (
                    f"{row[1]} | ₹{row[2]:,.2f} | "
                    f"{row[3]} | {row[4]} | {row[5]}"
                )

                self.label(line, info, 12).pack(
                    side="left", padx=10, pady=12
                )

                self.button(
                    line, "DELETE",
                    lambda item_id=row[0]: delete(item_id)
                ).pack(side="right", padx=10)

        def delete(item_id):
            if messagebox.askyesno(
                "Confirm", "Delete this transaction?"
            ):
                with connect() as db:
                    db.execute(
                        "DELETE FROM transactions WHERE id=? AND user_id=?",
                        (item_id, self.user_id)
                    )
                load()

        search.bind("<KeyRelease>", lambda event: load())
        load()

    # MONTHLY BUDGET

    def budget_page(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        self.label(
            self.content, "Monthly Budget", 27, "#16C784"
        ).pack(pady=25)

        month = date.today().strftime("%Y-%m")

        budget_entry = self.entry(
            self.content, "Enter monthly budget amount"
        )
        budget_entry.pack(pady=10)

        with connect() as db:
            saved = db.execute(
                "SELECT amount FROM budgets WHERE user_id=? AND month=?",
                (self.user_id, month)
            ).fetchone()

        if saved:
            budget_entry.insert(0, str(saved[0]))

        def save_budget():
            try:
                value = float(budget_entry.get())

                if value <= 0:
                    raise ValueError

                with connect() as db:
                    db.execute(
                        """INSERT OR REPLACE INTO budgets
                        (user_id,month,amount) VALUES(?,?,?)""",
                        (self.user_id, month, value)
                    )

                messagebox.showinfo(
                    "Success", "Budget saved!"
                )
                self.budget_page()

            except ValueError:
                messagebox.showerror(
                    "Error", "Enter a valid budget amount"
                )

        self.button(
            self.content, "SAVE BUDGET", save_budget
        ).pack(pady=10)

        with connect() as db:
            spent = db.execute(
                """SELECT COALESCE(SUM(amount),0)
                FROM transactions
                WHERE user_id=? AND kind='Expense'
                AND txn_date LIKE ?""",
                (self.user_id, month + "%")
            ).fetchone()[0]

        if saved:
            total = saved[0]
            remaining = total - spent

            self.label(
                self.content, f"Budget: ₹{total:,.2f}", 18
            ).pack(pady=10)

            self.label(
                self.content, f"Spent: ₹{spent:,.2f}", 18
            ).pack(pady=10)

            self.label(
                self.content, f"Remaining: ₹{remaining:,.2f}",
                18, "#16C784" if remaining >= 0 else "#FF6B6B"
            ).pack(pady=10)

            progress = min(spent / total, 1)
            bar = ctk.CTkProgressBar(self.content, width=400)
            bar.pack(pady=15)
            bar.set(progress)

            if spent > total:
                self.label(
                    self.content, "Warning: Budget exceeded!",
                    18, "#FF6B6B"
                ).pack(pady=10)

    # ANALYTICS

    def analytics_page(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        self.label(
            self.content, "Expense Analytics", 27, "#16C784"
        ).pack(pady=20)

        with connect() as db:
            rows = db.execute(
                """SELECT category,SUM(amount)
                FROM transactions
                WHERE user_id=? AND kind='Expense'
                GROUP BY category""",
                (self.user_id,)
            ).fetchall()

        if not rows:
            self.label(
                self.content, "No expense data available yet.", 17
            ).pack(pady=30)
            return

        categories = [r[0] for r in rows]
        amounts = [r[1] for r in rows]

        figure = Figure(figsize=(7, 4), dpi=100)
        ax = figure.add_subplot(111)
        ax.pie(
            amounts,
            labels=categories,
            autopct="%1.1f%%",
            startangle=90
        )
        ax.set_title("Expenses by Category")

        canvas = FigureCanvasTkAgg(
            figure, master=self.content
        )
        canvas.draw()
        canvas.get_tk_widget().pack(
            fill="both", expand=True, padx=20, pady=10
        )

        for category, amount in rows:
            self.label(
                self.content,
                f"{category}: ₹{amount:,.2f}",
                13
            ).pack()

    # EXPORT CSV

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile="finance_report.csv",
            filetypes=[("CSV Files", "*.csv")]
        )

        if not path:
            return

        with connect() as db:
            rows = db.execute(
                """SELECT kind,amount,category,description,txn_date
                FROM transactions WHERE user_id=?
                ORDER BY txn_date DESC""",
                (self.user_id,)
            ).fetchall()

        with open(path, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow([
                "Type", "Amount", "Category",
                "Description", "Date"
            ])
            writer.writerows(rows)

        messagebox.showinfo(
            "Export Complete", "CSV report exported successfully!"
        )

    # EXPORT PDF

    def export_pdf(self):
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas
        except ImportError:
            messagebox.showerror(
                "Error", "Install reportlab first"
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            initialfile="finance_report.pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )

        if not path:
            return

        with connect() as db:
            rows = db.execute(
                """SELECT kind,amount,category,description,txn_date
                FROM transactions WHERE user_id=?
                ORDER BY txn_date DESC""",
                (self.user_id,)
            ).fetchall()

        pdf = canvas.Canvas(path, pagesize=A4)
        width, height = A4
        y = height - 50

        pdf.setFont("Helvetica-Bold", 18)
        pdf.drawString(40, y, "Smart Finance Manager Report")
        y -= 35

        pdf.setFont("Helvetica", 10)
        pdf.drawString(40, y, "User: " + self.username)
        y -= 25

        for row in rows:
            line = (
                f"{row[0]} | Rs. {row[1]:.2f} | "
                f"{row[2]} | {row[3]} | {row[4]}"
            )

            pdf.drawString(40, y, line[:100])
            y -= 18

            if y < 50:
                pdf.showPage()
                y = height - 50
                pdf.setFont("Helvetica", 10)

        pdf.save()

        messagebox.showinfo(
            "Success", "PDF report exported successfully!"
        )

    # LOGOUT

    def logout(self):
        self.user_id = None
        self.username = ""
        self.login_page()


if __name__ == "__main__":
    app = FinanceApp()
    app.mainloop()