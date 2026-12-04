import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from contextlib import closing

# ===== Палитра =====
BG_AERO = "#DFF5EC"
BG_GLASS = "#FFFFFF"
AERO_BORDER = "#8AD8B5"
SBER_LIME = "#52D669"
SBER_MID = "#1FA84D"
SBER_DEEP = "#0C6B32"
SKY_ACCENT = "#29B6F6"
TEXT_DARK = "#0A3622"
TEXT_MUTED = "#4B7A63"

# ===== Демо-доступ для подсказки на экране логина =====
DEMO_PHONE = "+7 800 555-35-35"
DEMO_PASSWORD = "123"

# ==========================================================
# ===== СЛОЙ РАБОТЫ С БД (SQLite) =====
# ==========================================================
DB_PATH = "bank.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with closing(get_conn()) as conn:
        with conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id       INTEGER PRIMARY KEY AUTOINCREMENT,
                    phone    TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    name     TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS cards (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id   INTEGER NOT NULL,
                    card_name TEXT NOT NULL,
                    card_type TEXT NOT NULL,
                    balance   REAL NOT NULL DEFAULT 0,
                    blocked   INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS transactions (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    card_id    INTEGER,
                    op_type    TEXT NOT NULL,
                    target     TEXT,
                    amount     REAL NOT NULL,
                    created_at TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY (card_id) REFERENCES cards(id) ON DELETE SET NULL
                );
            """)

        if conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"] == 0:
            with conn:
                cur = conn.execute(
                    "INSERT INTO users(phone, password, name) VALUES (?, ?, ?)",
                    (DEMO_PHONE, DEMO_PASSWORD, "Елена Сильчук"),
                )
                uid = cur.lastrowid

                conn.executemany(
                    "INSERT INTO cards(user_id, card_name, card_type, balance, blocked) "
                    "VALUES (?, ?, ?, ?, ?)",
                    [
                        (uid, "Социальная •••• 4521", "Дебетовая", 84500.50, 0),
                        (uid, "Сберкнижка / Вклад •• 8830", "Сберегательный", 150000.00, 0),
                    ],
                )
                first_card_id = conn.execute(
                    "SELECT id FROM cards WHERE user_id=? ORDER BY id LIMIT 1", (uid,)
                ).fetchone()["id"]

                conn.executemany(
                    "INSERT INTO transactions(card_id, op_type, target, amount, created_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    [
                        (first_card_id, "Зачисление стипендии", None, 12500.00, ""),
                        (first_card_id, "Оплата МТС (терминал)", None, -300.00, ""),
                    ],
                )


def authenticate(phone: str, password: str):
    with closing(get_conn()) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE phone=? AND password=?", (phone, password)
        ).fetchone()
    return dict(row) if row else None


def get_cards(user_id: int):
    with closing(get_conn()) as conn:
        rows = conn.execute(
            "SELECT * FROM cards WHERE user_id=? ORDER BY id", (user_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_total_balance(user_id: int) -> float:
    with closing(get_conn()) as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(balance), 0) AS s FROM cards WHERE user_id=?", (user_id,)
        ).fetchone()
    return float(row["s"])


def get_history(user_id: int, limit: int = 6):
    with closing(get_conn()) as conn:
        rows = conn.execute(
            """SELECT t.*
                 FROM transactions t
                 JOIN cards c ON c.id = t.card_id
                WHERE c.user_id = ?
                ORDER BY t.id DESC
                LIMIT ?""",
            (user_id, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def do_transaction(card_id: int, op_type: str, target, amount: float):
    with closing(get_conn()) as conn:
        with conn:
            if amount < 0:
                row = conn.execute(
                    "SELECT balance FROM cards WHERE id=?", (card_id,)
                ).fetchone()
                if row is None:
                    raise ValueError("Карта не найдена")
                if row["balance"] + amount < 0:
                    raise ValueError("Недостаточно средств на выбранной карте!")
            conn.execute(
                "UPDATE cards SET balance = balance + ? WHERE id=?",
                (amount, card_id),
            )
            conn.execute(
                "INSERT INTO transactions(card_id, op_type, target, amount, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (card_id, op_type, target, amount,
                 datetime.now().strftime("%d.%m %H:%M")),
            )


def format_history_item(row: dict) -> str:
    sign = "+" if row["amount"] > 0 else ""
    prefix = f"{row['created_at']} | " if row["created_at"] else ""
    target = f" ({row['target']})" if row["target"] else ""
    return f"{prefix}{row['op_type']}{target}: {sign}{row['amount']:,.2f} ₽"


# ==========================================================
# ===== ИНТЕРФЕЙС =====
# ==========================================================
CURRENT_USER = None

root = tk.Tk()
root.title("Сбербанк Онлайн")
root.geometry("410x700")
root.resizable(False, False)
root.configure(bg=BG_AERO)

main_container = tk.Frame(root, bg=BG_AERO)
main_container.pack(fill="both", expand=True)


def clear_screen():
    for widget in main_container.winfo_children():
        widget.destroy()


def draw_old_sber_logo(parent, size=84):
    canvas = tk.Canvas(parent, width=size, height=size, bg=BG_AERO, highlightthickness=0)
    canvas.create_oval(2, 10, 16, 24, fill="#B2EBF2", outline="#4DD0E1")
    canvas.create_oval(size - 18, size - 20, size - 4, size - 6, fill="#C8E6C9", outline="#66BB6A")
    pad = 8
    canvas.create_oval(pad, pad, size - pad, size - pad, fill=SBER_MID, outline=SBER_DEEP, width=2)
    canvas.create_oval(pad + 10, pad + 4, size - pad - 10, size // 2, fill=SBER_LIME, outline="")
    cx = size // 2
    for offset in (-8, 0, 8):
        y = cx + offset
        canvas.create_line(cx - 16, y - 4, cx, y + 6, fill="white", width=3, capstyle="round")
        canvas.create_line(cx, y + 6, cx + 18, y - 9, fill="white", width=3, capstyle="round")
    return canvas


def open_operation_modal(mode, preset_title=None):
    if CURRENT_USER is None:
        return

    cards = get_cards(CURRENT_USER["id"])
    cards_by_name = {c["card_name"]: c for c in cards}

    modal = tk.Toplevel(root)
    titles = {
        "topup": "Пополнение счёта",
        "transfer": "Перевод клиенту Сбербанка",
        "mobile": "Оплата мобильной связи",
        "payment": preset_title or "Оплата услуг",
    }
    modal.title(titles.get(mode, "Операция"))
    modal.geometry("350x350")
    modal.resizable(False, False)
    modal.configure(bg=BG_AERO)
    modal.grab_set()

    box = tk.Frame(modal, bg=BG_GLASS, padx=18, pady=18,
                   highlightbackground=AERO_BORDER, highlightthickness=2, relief="ridge", bd=2)
    box.pack(fill="both", expand=True, padx=14, pady=14)

    tk.Label(box, text=f"💧 {titles.get(mode)}", font=("Tahoma", 11, "bold"),
             bg=BG_GLASS, fg=SBER_DEEP).pack(anchor="w", pady=(0, 12))

    tk.Label(box, text="Выберите карту / счёт:", font=("Tahoma", 9, "bold"),
             bg=BG_GLASS, fg=TEXT_DARK).pack(anchor="w")
    card_combo = ttk.Combobox(box, values=list(cards_by_name.keys()),
                              state="readonly", font=("Tahoma", 10))
    if cards:
        card_combo.current(0)
    card_combo.pack(fill="x", pady=(3, 10))

    target_entry = None
    if mode != "topup":
        label_txt = "Номер телефона:" if mode in ("transfer", "mobile") else "Лицевой счёт / Реквизиты:"
        default_val = "+7 900 555-11-22" if mode in ("transfer", "mobile") else "40817810099910004321"
        tk.Label(box, text=label_txt, font=("Tahoma", 9, "bold"),
                 bg=BG_GLASS, fg=TEXT_DARK).pack(anchor="w")
        target_entry = tk.Entry(box, font=("Tahoma", 10), bg="#F2FBF7", relief="sunken", bd=2)
        target_entry.insert(0, default_val)
        target_entry.pack(fill="x", ipady=4, pady=(3, 10))

    tk.Label(box, text="Сумма (₽):", font=("Tahoma", 9, "bold"),
             bg=BG_GLASS, fg=TEXT_DARK).pack(anchor="w")
    amount_entry = tk.Entry(box, font=("Tahoma", 11, "bold"), bg="#F2FBF7",
                            relief="sunken", bd=2)
    amount_entry.pack(fill="x", ipady=5, pady=(3, 15))

    def execute():
        selected_name = card_combo.get()
        card = cards_by_name.get(selected_name)
        if card is None:
            messagebox.showerror("Ошибка", "Выберите карту!", parent=modal)
            return

        try:
            amount = float(amount_entry.get().strip().replace(",", "."))
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка ввода", "Введите корректную сумму больше 0!", parent=modal)
            return

        try:
            if mode == "topup":
                do_transaction(card["id"], "Пополнение", None, +amount)
                messagebox.showinfo("Чек", f"Счёт пополнен на {amount:,.2f} ₽!", parent=modal)
            else:
                target = target_entry.get().strip()
                if not target:
                    messagebox.showwarning("Внимание", "Заполните поле получателя!", parent=modal)
                    return
                if not messagebox.askyesno(
                    "Подтверждение", f"Списать {amount:,.2f} ₽?", parent=modal
                ):
                    return

                op_name = (
                    "Перевод" if mode == "transfer"
                    else ("Связь" if mode == "mobile" else titles["payment"])
                )
                do_transaction(card["id"], op_name, target, -amount)
                messagebox.showinfo(
                    "Исполнено", f"Операция на {amount:,.2f} ₽ выполнена!", parent=modal
                )
        except ValueError as e:
            messagebox.showerror("Отказ", str(e), parent=modal)
            return

        modal.destroy()
        show_main_screen()

    btn_row = tk.Frame(box, bg=BG_GLASS)
    btn_row.pack(fill="x", side="bottom")
    tk.Button(btn_row, text="Отмена", font=("Tahoma", 10), bg="#E0E0E0",
              relief="raised", bd=2, width=10, command=modal.destroy).pack(side="left", ipady=4)
    tk.Button(btn_row, text="Выполнить ✔", font=("Tahoma", 10, "bold"),
              bg=SBER_MID, fg="white", activebackground=SBER_LIME,
              relief="raised", bd=2, width=14, command=execute).pack(side="right", ipady=4)


def show_profile_screen():
    if CURRENT_USER is None:
        return
    clear_screen()

    header = tk.Frame(main_container, bg=SBER_DEEP, padx=15, pady=10, relief="raised", bd=2)
    header.pack(fill="x")
    tk.Button(header, text="← Назад", font=("Tahoma", 9, "bold"), bg="#E1F5FE", fg="#0277BD",
              relief="raised", bd=2, cursor="hand2",
              command=show_main_screen).pack(side="left", ipadx=6, ipady=2)
    tk.Label(header, text=" Профиль клиента", font=("Tahoma", 11, "bold"),
             bg=SBER_DEEP, fg="white").pack(side="left")

    info_card = tk.Frame(main_container, bg=BG_GLASS, padx=18, pady=18,
                         highlightbackground=AERO_BORDER, highlightthickness=2,
                         relief="ridge", bd=2)
    info_card.pack(fill="x", padx=16, pady=(16, 12))
    tk.Label(info_card, text=f"👤 {CURRENT_USER['name']}", font=("Tahoma", 13, "bold"),
             bg=BG_GLASS, fg=SBER_DEEP).pack(anchor="w")
    tk.Label(info_card, text=f"Телефон: {CURRENT_USER['phone']}", font=("Tahoma", 10),
             bg=BG_GLASS, fg=TEXT_MUTED).pack(anchor="w", pady=(4, 0))

    sections = [
        ("📋 Личные данные",
         f"ФИО: {CURRENT_USER['name']}\nТелефон: {CURRENT_USER['phone']}\nСтатус: Клиент Сбербанка"),
        ("🔒 Безопасность", "Вход по паролю: Включён\nСМС-подтверждение операций: Активно"),
        ("🔔 Уведомления", "Push-уведомления об операциях: Включены"),
        ("ℹ️ О приложении", "Сбербанк Онлайн (Учебный прототип)\nPython (Tkinter) + SQLite"),
    ]
    for title, text in sections:
        tk.Button(main_container, text=title, font=("Tahoma", 10, "bold"), anchor="w",
                  bg=BG_GLASS, fg=TEXT_DARK, activebackground="#E8F5E9",
                  relief="raised", bd=2, padx=14, cursor="hand2",
                  command=lambda t=title, m=text: messagebox.showinfo(t, m)
                  ).pack(fill="x", padx=16, pady=4, ipady=6)

    tk.Button(main_container, text="Выйти из профиля ⏻", font=("Tahoma", 10, "bold"),
              bg="#FFEBEE", fg="#C62828", relief="raised", bd=2, cursor="hand2",
              command=logout).pack(fill="x", padx=16, pady=(18, 0), ipady=6)


def show_database_viewer():
    db_win = tk.Toplevel(root)
    db_win.title("Содержимое bank.db (SQL)")
    db_win.geometry("650x400")
    db_win.configure(bg=BG_AERO)

    columns = ("id", "card_id", "op_type", "target", "amount", "created_at")
    tree = ttk.Treeview(db_win, columns=columns, show="headings")

    tree.heading("id", text="ID")
    tree.heading("card_id", text="ID Карты")
    tree.heading("op_type", text="Тип операции")
    tree.heading("target", text="Получатель")
    tree.heading("amount", text="Сумма")
    tree.heading("created_at", text="Дата")

    tree.column("id", width=40, anchor="center")
    tree.column("card_id", width=60, anchor="center")
    tree.column("op_type", width=150)
    tree.column("target", width=150)
    tree.column("amount", width=90, anchor="e")
    tree.column("created_at", width=100, anchor="center")

    tree.pack(fill="both", expand=True, padx=10, pady=10)

    def load_data():
        for item in tree.get_children():
            tree.delete(item)
        with closing(get_conn()) as conn:
            rows = conn.execute("SELECT * FROM transactions ORDER BY id DESC").fetchall()
        for row in rows:
            tree.insert("", "end", values=(row['id'], row['card_id'], row['op_type'],
                                           row['target'] or "-", f"{row['amount']} ₽", row['created_at']))

    load_data()

    tk.Button(db_win, text="🔄 Обновить данные", font=("Tahoma", 10, "bold"),
              bg=SBER_MID, fg="white", command=load_data).pack(pady=5)

def show_main_screen():
    if CURRENT_USER is None:
        return
    clear_screen()

    header = tk.Frame(main_container, bg=SBER_DEEP, padx=15, pady=10, relief="raised", bd=2)
    header.pack(fill="x")
    tk.Button(header, text=f"👤 {CURRENT_USER['name']}", font=("Tahoma", 10, "bold"),
              bg=SBER_MID, fg="white", activebackground=SBER_LIME,
              relief="raised", bd=2, cursor="hand2",
              command=show_profile_screen).pack(side="left", ipadx=6, ipady=2)

    tk.Button(header, text="БД 💾", font=("Tahoma", 8, "bold"), bg="#FFF9C4", fg="#F57F17",
              relief="raised", bd=2, cursor="hand2",
              command=show_database_viewer).pack(side="right", padx=5, ipadx=6, ipady=2)

    tk.Button(header, text="Выход ⏻", font=("Tahoma", 8, "bold"), bg="#E1F5FE", fg="#0277BD",
              relief="raised", bd=2, cursor="hand2",
              command=logout).pack(side="right", ipadx=6, ipady=2)

    total_balance = get_total_balance(CURRENT_USER["id"])
    bal_card = tk.Frame(main_container, bg=BG_GLASS, padx=18, pady=15,
                        highlightbackground=SKY_ACCENT, highlightthickness=2,
                        relief="ridge", bd=2)
    bal_card.pack(fill="x", padx=16, pady=(14, 10))
    tk.Label(bal_card, text="💧 Доступные средства:", font=("Tahoma", 9, "bold"),
             bg=BG_GLASS, fg=TEXT_MUTED).pack(anchor="w")
    tk.Label(bal_card, text=f"{total_balance:,.2f} ₽".replace(",", " "),
             font=("Trebuchet MS", 22, "bold"),
             bg=BG_GLASS, fg=SBER_DEEP).pack(anchor="w", pady=(2, 12))

    actions_frame = tk.Frame(bal_card, bg=BG_GLASS)
    actions_frame.pack(fill="x")
    tk.Button(actions_frame, text="➕ Пополнить", font=("Tahoma", 10, "bold"),
              bg=SBER_LIME, fg=TEXT_DARK, activebackground=SBER_MID, relief="raised", bd=3,
              cursor="hand2",
              command=lambda: open_operation_modal("topup")
              ).pack(side="left", expand=True, fill="x", padx=(0, 6), ipady=5)
    tk.Button(actions_frame, text="💸 Перевести", font=("Tahoma", 10, "bold"),
              bg=SBER_MID, fg="white", activebackground=SBER_LIME, relief="raised", bd=3,
              cursor="hand2",
              command=lambda: open_operation_modal("transfer")
              ).pack(side="right", expand=True, fill="x", padx=(6, 0), ipady=5)

    quick_grid = tk.Frame(main_container, bg=BG_AERO)
    quick_grid.pack(fill="x", padx=16, pady=(2, 8))
    quick_items = [
        ("🧾", "Платежи", lambda: open_operation_modal("payment", "Оплата ЖКХ и услуг")),
        ("📱", "Мобильная\nсвязь", lambda: open_operation_modal("mobile")),
        ("🔄", "СБП\nперевод", lambda: open_operation_modal("transfer")),
        ("📈", "Инвестиции",
         lambda: messagebox.showinfo("СберИнвестиции",
                                     "Ваш портфель: 42 300 ₽ (+8.4% годовых)")),
    ]
    for idx, (icon, label_text, action) in enumerate(quick_items):
        quick_grid.columnconfigure(idx, weight=1)
        item_box = tk.Frame(quick_grid, bg=BG_AERO)
        item_box.grid(row=0, column=idx, padx=3)
        tk.Button(item_box, text=icon, font=("Segoe UI Emoji", 14),
                  bg=BG_GLASS, fg=SBER_DEEP, activebackground="#E8F5E9",
                  relief="raised", bd=2, width=4, cursor="hand2",
                  command=action).pack(ipady=3)
        tk.Label(item_box, text=label_text, font=("Tahoma", 8, "bold"),
                 bg=BG_AERO, fg=TEXT_DARK, justify="center").pack(pady=(3, 0))

    tk.Label(main_container, text="Мои карты и сберкнижки:", font=("Tahoma", 10, "bold"),
             bg=BG_AERO, fg=SBER_DEEP).pack(anchor="w", padx=18, pady=(6, 4))

    for card in get_cards(CURRENT_USER["id"]):
        c_frame = tk.Frame(main_container, bg=BG_GLASS, padx=14, pady=10,
                           highlightbackground=AERO_BORDER, highlightthickness=1,
                           relief="raised", bd=2)
        c_frame.pack(fill="x", padx=16, pady=4)

        top_row = tk.Frame(c_frame, bg=BG_GLASS)
        top_row.pack(fill="x")
        tk.Label(top_row, text=f"💳 {card['card_name']}", font=("Tahoma", 10, "bold"),
                 bg=BG_GLASS, fg=TEXT_DARK).pack(side="left")
        tk.Label(top_row, text=card["card_type"], font=("Tahoma", 8),
                 bg="#E8F5E9", fg=SBER_DEEP, padx=6).pack(side="right")

        bal_str = f"{card['balance']:,.2f} ₽".replace(",", " ")
        tk.Label(c_frame, text=bal_str, font=("Tahoma", 13, "bold"),
                 bg=BG_GLASS, fg=SBER_MID).pack(anchor="w", pady=(4, 0))

    tk.Label(main_container, text="Последние операции:", font=("Tahoma", 10, "bold"),
             bg=BG_AERO, fg=SBER_DEEP).pack(anchor="w", padx=18, pady=(12, 4))
    hist_frame = tk.Frame(main_container, bg="#F2FBF7", padx=12, pady=10,
                          highlightbackground=AERO_BORDER, highlightthickness=1,
                          relief="sunken", bd=2)
    hist_frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))

    history = get_history(CURRENT_USER["id"], limit=6)
    if not history:
        tk.Label(hist_frame, text="Пока операций не было",
                 font=("Tahoma", 9), bg="#F2FBF7", fg=TEXT_MUTED, anchor="w").pack(fill="x")
    for row in history:
        item = format_history_item(row)
        color = SBER_MID if row["amount"] > 0 else "#C62828"
        tk.Label(hist_frame, text=item, font=("Tahoma", 9),
                 bg="#F2FBF7", fg=color, anchor="w").pack(fill="x", pady=2)


def show_login_screen():
    clear_screen()

    logo = draw_old_sber_logo(main_container, size=90)
    logo.pack(pady=(35, 8))

    title_frame = tk.Frame(main_container, bg=BG_AERO)
    title_frame.pack()
    tk.Label(title_frame, text="СБЕРБАНК", font=("Trebuchet MS", 20, "bold"),
             bg=BG_AERO, fg=SBER_DEEP).pack(side="left")
    tk.Label(title_frame, text=" Онлайн", font=("Trebuchet MS", 20, "italic"),
             bg=BG_AERO, fg=SBER_MID).pack(side="left")
    tk.Label(main_container, text="Всегда рядом", font=("Tahoma", 9),
             bg=BG_AERO, fg=TEXT_MUTED).pack(pady=(2, 20))

    login_card = tk.Frame(main_container, bg=BG_GLASS, padx=22,
                          highlightbackground=AERO_BORDER, highlightthickness=2,
                          relief="ridge", bd=2)
    login_card.pack(fill="x", padx=25)

    tk.Label(login_card, text="Идентификатор или телефон:", font=("Tahoma", 9, "bold"),
             bg=BG_GLASS, fg=TEXT_DARK).pack(anchor="w")
    phone_entry = tk.Entry(login_card, font=("Tahoma", 11), bg="#F2FBF7",
                           fg=TEXT_DARK, relief="sunken", bd=2)
    phone_entry.insert(0, DEMO_PHONE)
    phone_entry.pack(fill="x", ipady=6, pady=(4, 14))

    tk.Label(login_card, text="Постоянный пароль:", font=("Tahoma", 9, "bold"),
             bg=BG_GLASS, fg=TEXT_DARK).pack(anchor="w")
    pass_entry = tk.Entry(login_card, font=("Tahoma", 11), bg="#F2FBF7",
                          fg=TEXT_DARK, relief="sunken", bd=2, show="●")
    pass_entry.pack(fill="x", ipady=6, pady=(4, 10))

    remember_var = tk.BooleanVar(value=True)
    tk.Checkbutton(login_card, text="Запомнить идентификатор", variable=remember_var,
                   bg=BG_GLASS, fg=TEXT_DARK, activebackground=BG_GLASS,
                   font=("Tahoma", 9)).pack(anchor="w", pady=(0, 14))

    def try_login():
        global CURRENT_USER
        phone = phone_entry.get().strip()
        password = pass_entry.get().strip()
        if not phone or not password:
            messagebox.showwarning("Сбербанк Онлайн", "Введите идентификатор и пароль!")
            return

        user = authenticate(phone, password)
        if user:
            CURRENT_USER = user
            show_main_screen()
        else:
            messagebox.showerror("Ошибка доступа", "Неверный логин или пароль!")

    tk.Button(login_card, text="Войти в систему ➔", font=("Tahoma", 11, "bold"),
              bg=SBER_MID, fg="white", activebackground=SBER_LIME, activeforeground="white",
              relief="raised", bd=3, cursor="hand2",
              command=try_login).pack(fill="x", ipady=7)

    hint_frame = tk.Frame(main_container, bg="#E1F5FE", padx=14, pady=10,
                          highlightbackground=SKY_ACCENT, highlightthickness=1)
    hint_frame.pack(fill="x", padx=25, pady=22)
    tk.Label(hint_frame, text="💧 Демо-доступ для проверки:", font=("Tahoma", 9, "bold"),
             bg="#E1F5FE", fg="#0277BD").pack(anchor="w")
    tk.Label(hint_frame, text=f"Логин: {DEMO_PHONE} | Пароль: {DEMO_PASSWORD}",
             font=("Tahoma", 9), bg="#E1F5FE", fg=TEXT_DARK).pack(anchor="w", pady=(2, 0))


def logout():
    global CURRENT_USER
    CURRENT_USER = None
    show_login_screen()


if __name__ == "__main__":
    init_db()
    show_login_screen()
    root.mainloop()