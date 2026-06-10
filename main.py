import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import random
import pymysql
from database import get_connection

# ------------------ Класс окна авторизации с пазлом (4 фрагмента) ------------------
class LoginWindow:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Авторизация")
        self.root.geometry("500x600")
        self.root.resizable(False, False)
        
        self.puzzle_solved = False
        self.correct_order = [1, 2, 3, 4]
        self.current_order = self.correct_order.copy()
        self.piece_images = {}
        self.piece_buttons = []
        self.selected_button = None
        
        self.create_widgets()
        self.load_puzzle_images()
        self.shuffle_puzzle()
        
        self.root.mainloop()
    
    def create_widgets(self):
        tk.Label(self.root, text="Авторизация", font=("Arial", 16)).pack(pady=10)
        
        self.puzzle_frame = tk.Frame(self.root, bd=2, relief=tk.SUNKEN)
        self.puzzle_frame.pack(pady=10)
        self.puzzle_grid = tk.Frame(self.puzzle_frame)
        self.puzzle_grid.pack()
        
        self.puzzle_status = tk.Label(self.root, text="Пазл не собран", fg="red")
        self.puzzle_status.pack()
        
        frame = tk.Frame(self.root)
        frame.pack(pady=20)
        tk.Label(frame, text="Логин:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.entry_login = tk.Entry(frame, width=30)
        self.entry_login.grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(frame, text="Пароль:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.entry_password = tk.Entry(frame, width=30, show="*")
        self.entry_password.grid(row=1, column=1, padx=5, pady=5)
        
        self.btn_login = tk.Button(self.root, text="Войти", command=self.login, bg="blue", fg="white", width=20)
        self.btn_login.pack(pady=20)
    
    def load_puzzle_images(self):
        try:
            for i in range(1, 5):
                img = Image.open(f"puzzle/{i}.png")
                img = img.resize((120, 120))
                self.piece_images[i] = ImageTk.PhotoImage(img)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить фрагменты из папки puzzle/\n{e}")
            self.root.destroy()
            raise
    
    def shuffle_puzzle(self):
        self.current_order = self.correct_order.copy()
        random.shuffle(self.current_order)
        self.update_puzzle_display()
        self.puzzle_solved = False
        self.puzzle_status.config(text="Пазл не собран", fg="red")
        self.selected_button = None
    
    def update_puzzle_display(self):
        for widget in self.puzzle_grid.winfo_children():
            widget.destroy()
        self.piece_buttons = []
        for idx, piece_id in enumerate(self.current_order):
            btn = tk.Button(self.puzzle_grid, image=self.piece_images[piece_id],
                            command=lambda i=idx: self.on_piece_click(i))
            btn.grid(row=idx//2, column=idx%2, padx=2, pady=2)
            self.piece_buttons.append(btn)
    
    def on_piece_click(self, clicked_idx):
        if self.selected_button is None:
            self.selected_button = clicked_idx
            self.piece_buttons[clicked_idx].config(relief=tk.SUNKEN)
        else:
            first = self.selected_button
            second = clicked_idx
            self.current_order[first], self.current_order[second] = self.current_order[second], self.current_order[first]
            self.update_puzzle_display()
            self.check_puzzle()
            self.selected_button = None
    
    def check_puzzle(self):
        if self.current_order == self.correct_order:
            self.puzzle_solved = True
            self.puzzle_status.config(text="Пазл собран верно!", fg="green")
        else:
            self.puzzle_solved = False
            self.puzzle_status.config(text="Пазл не собран", fg="red")
    
    def login(self):
        username = self.entry_login.get().strip()
        password = self.entry_password.get().strip()
        
        if not username or not password:
            messagebox.showerror("Ошибка", "Заполните все поля")
            return
        
        if not self.puzzle_solved:
            self.register_failed_attempt(username)
            messagebox.showerror("Ошибка", "Сначала соберите пазл!")
            return
        
        user = self.get_user_by_username(username)
        if not user:
            messagebox.showerror("Ошибка", "Вы ввели неверный логин или пароль. Пожалуйста, проверьте ещё раз введенные данные")
            self.register_failed_attempt(username)
            return
        
        if user['is_blocked']:
            messagebox.showerror("Блокировка", "Вы заблокированы. Обратитесь к администратору")
            return
        
        # Прямое сравнение пароля (без хэширования)
        if user['password'] != password:
            self.register_failed_attempt(username)
            messagebox.showerror("Ошибка", "Вы ввели неверный логин или пароль. Пожалуйста, проверьте ещё раз введенные данные")
            return
        
        # Успешный вход
        self.reset_failed_attempts(user['id'])
        messagebox.showinfo("Успех", "Вы успешно авторизовались")
        self.root.destroy()
        if user['role'] == 'admin':
            AdminWindow(user)
        else:
            UserWindow(user)
    
    def get_user_by_username(self, username):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM user WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        return user
    
    def register_failed_attempt(self, username):
        user = self.get_user_by_username(username)
        if user and not user['is_blocked']:
            new_attempts = user['failed_attempts'] + 1
            conn = get_connection()
            cursor = conn.cursor()
            if new_attempts >= 3:
                cursor.execute("UPDATE user SET is_blocked = TRUE, failed_attempts = 0 WHERE id = %s", (user['id'],))
                messagebox.showerror("Блокировка", "Вы заблокированы за 3 неудачные попытки. Обратитесь к администратору")
            else:
                cursor.execute("UPDATE user SET failed_attempts = %s WHERE id = %s", (new_attempts, user['id']))
            conn.commit()
            cursor.close()
            conn.close()
    
    def reset_failed_attempts(self, user_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE user SET failed_attempts = 0 WHERE id = %s", (user_id,))
        conn.commit()
        cursor.close()
        conn.close()

# ------------------ Окно администратора ------------------
class AdminWindow:
    def __init__(self, user):
        self.user = user
        self.root = tk.Tk()
        self.root.title("Панель администратора")
        self.root.geometry("800x500")
        
        tk.Label(self.root, text=f"Добро пожаловать, {user['username']} (Администратор)", font=("Arial", 14)).pack(pady=10)
        
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Управление пользователями", command=self.manage_users, width=25).pack(side=tk.LEFT, padx=10)
        tk.Button(btn_frame, text="Расчёт стоимости заказа", command=self.order_cost, width=25).pack(side=tk.LEFT, padx=10)
        tk.Button(btn_frame, text="Выйти", command=self.logout, width=15, bg="red", fg="white").pack(side=tk.LEFT, padx=10)
        
        self.root.mainloop()
    
    def manage_users(self):
        UserManagementWindow(self.user, self.root)
    
    def order_cost(self):
        OrderCostWindow(self.root)
    
    def logout(self):
        self.root.destroy()
        LoginWindow()

# ------------------ Окно обычного пользователя ------------------
class UserWindow:
    def __init__(self, user):
        self.user = user
        self.root = tk.Tk()
        self.root.title("Панель пользователя")
        self.root.geometry("600x400")
        
        tk.Label(self.root, text=f"Добро пожаловать, {user['username']} (Пользователь)", font=("Arial", 14)).pack(pady=10)
        
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=20)
        tk.Button(btn_frame, text="Расчёт стоимости заказа", command=self.order_cost, width=25).pack(pady=5)
        tk.Button(btn_frame, text="Выйти", command=self.logout, width=15, bg="red", fg="white").pack(pady=5)
        
        self.root.mainloop()
    
    def order_cost(self):
        OrderCostWindow(self.root)
    
    def logout(self):
        self.root.destroy()
        LoginWindow()

# ------------------ Окно расчёта стоимости заказа ------------------
class OrderCostWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Расчёт стоимости заказа")
        self.window.geometry("500x400")
        
        tk.Label(self.window, text="Расчёт полной стоимости заказа (по материалам)", font=("Arial", 12)).pack(pady=10)
        
        frame = tk.Frame(self.window)
        frame.pack(pady=20)
        tk.Label(frame, text="ID заказа (orders_idf.id):").grid(row=0, column=0, padx=5, pady=5)
        self.entry_order_id = tk.Entry(frame, width=10)
        self.entry_order_id.grid(row=0, column=1, padx=5, pady=5)
        tk.Button(frame, text="Рассчитать", command=self.calculate).grid(row=0, column=2, padx=10)
        
        self.result_label = tk.Label(self.window, text="", font=("Arial", 12), fg="blue")
        self.result_label.pack(pady=20)
        
        sql_text = tk.Text(self.window, height=8, width=60)
        sql_text.insert(tk.END, """
SQL-запрос (Модуль 3):
SELECT SUM(oi.count * pc.material_cost) AS total_cost
FROM orders_idf o
JOIN `order` oi ON o.id = oi.ordered_id
JOIN (
    SELECT p.id AS product_id, SUM(mp.count * m.cost) AS material_cost
    FROM product p
    JOIN material_prod mp ON p.id = mp.product_id
    JOIN material m ON mp.material_id = m.id
    GROUP BY p.id
) pc ON oi.product_id = pc.product_id
WHERE o.id = ?
        """)
        sql_text.config(state=tk.DISABLED)
        sql_text.pack(pady=10)
    
    def calculate(self):
        order_id = self.entry_order_id.get().strip()
        if not order_id.isdigit():
            messagebox.showerror("Ошибка", "Введите числовой ID заказа")
            return
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            SELECT SUM(oi.count * pc.material_cost) AS total_cost
            FROM orders_idf o
            JOIN `order` oi ON o.id = oi.ordered_id
            JOIN (
                SELECT p.id AS product_id, SUM(mp.count * m.cost) AS material_cost
                FROM product p
                JOIN material_prod mp ON p.id = mp.product_id
                JOIN material m ON mp.material_id = m.id
                GROUP BY p.id
            ) pc ON oi.product_id = pc.product_id
            WHERE o.id = %s
        """
        cursor.execute(query, (order_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        total = result['total_cost'] if result and result['total_cost'] is not None else 0
        self.result_label.config(text=f"Полная стоимость заказа №{order_id}: {total} руб.")

# ------------------ Окно управления пользователями (только админ) ------------------
class UserManagementWindow:
    def __init__(self, admin_user, parent):
        self.admin_user = admin_user
        self.window = tk.Toplevel(parent)
        self.window.title("Управление пользователями")
        self.window.geometry("900x500")
        
        # Форма добавления
        add_frame = tk.LabelFrame(self.window, text="Добавить пользователя", padx=10, pady=10)
        add_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(add_frame, text="Логин:").grid(row=0, column=0, padx=5, pady=5)
        self.new_username = tk.Entry(add_frame, width=15)
        self.new_username.grid(row=0, column=1, padx=5)
        
        tk.Label(add_frame, text="Пароль:").grid(row=0, column=2, padx=5, pady=5)
        self.new_password = tk.Entry(add_frame, width=15, show="*")
        self.new_password.grid(row=0, column=3, padx=5)
        
        tk.Label(add_frame, text="Email:").grid(row=0, column=4, padx=5, pady=5)
        self.new_email = tk.Entry(add_frame, width=20)
        self.new_email.grid(row=0, column=5, padx=5)
        
        tk.Label(add_frame, text="Роль:").grid(row=0, column=6, padx=5, pady=5)
        self.new_role = ttk.Combobox(add_frame, values=["user", "admin"], width=10)
        self.new_role.set("user")
        self.new_role.grid(row=0, column=7, padx=5)
        
        tk.Button(add_frame, text="Добавить", command=self.add_user).grid(row=0, column=8, padx=10)
        
        # Таблица пользователей
        self.tree = ttk.Treeview(self.window, columns=("ID", "Логин", "Email", "Роль", "Заблокирован", "Попытки"), show="headings")
        for col in ("ID", "Логин", "Email", "Роль", "Заблокирован", "Попытки"):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=100)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=5)
        tk.Button(btn_frame, text="Разблокировать", command=self.unblock_user).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Изменить роль/email", command=self.edit_user).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Обновить список", command=self.load_users).pack(side=tk.LEFT, padx=5)
        
        self.load_users()
    
    def load_users(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, email, role, is_blocked, failed_attempts FROM user")
        for user in cursor.fetchall():
            self.tree.insert("", tk.END, values=(
                user['id'], user['username'], user['email'] or "",
                user['role'], "Да" if user['is_blocked'] else "Нет", user['failed_attempts']
            ))
        cursor.close()
        conn.close()
    
    def add_user(self):
        username = self.new_username.get().strip()
        password = self.new_password.get().strip()
        email = self.new_email.get().strip()
        role = self.new_role.get()
        if not username or not password:
            messagebox.showerror("Ошибка", "Логин и пароль обязательны")
            return
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM user WHERE username = %s", (username,))
        if cursor.fetchone():
            messagebox.showerror("Ошибка", "Пользователь с таким логином уже существует")
        else:
            # Сохраняем пароль в открытом виде
            cursor.execute("INSERT INTO user (username, password, email, role) VALUES (%s, %s, %s, %s)",
                           (username, password, email, role))
            conn.commit()
            messagebox.showinfo("Успех", "Пользователь добавлен")
            self.load_users()
            self.new_username.delete(0, tk.END)
            self.new_password.delete(0, tk.END)
            self.new_email.delete(0, tk.END)
        cursor.close()
        conn.close()
    
    def unblock_user(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Ошибка", "Выберите пользователя")
            return
        user_id = self.tree.item(selected[0])['values'][0]
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE user SET is_blocked = FALSE, failed_attempts = 0 WHERE id = %s", (user_id,))
        conn.commit()
        cursor.close()
        conn.close()
        messagebox.showinfo("Успех", "Пользователь разблокирован")
        self.load_users()
    
    def edit_user(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Ошибка", "Выберите пользователя")
            return
        values = self.tree.item(selected[0])['values']
        user_id = values[0]
        current_email = values[2]
        current_role = values[3]
        
        dialog = tk.Toplevel(self.window)
        dialog.title("Редактирование пользователя")
        dialog.geometry("300x220")
        tk.Label(dialog, text="Email:").pack(pady=5)
        email_entry = tk.Entry(dialog, width=30)
        email_entry.insert(0, current_email)
        email_entry.pack()
        tk.Label(dialog, text="Роль:").pack(pady=5)
        role_combo = ttk.Combobox(dialog, values=["user", "admin"])
        role_combo.set(current_role)
        role_combo.pack()
        tk.Label(dialog, text="Новый пароль (оставьте пустым, чтобы не менять):").pack(pady=5)
        pass_entry = tk.Entry(dialog, width=30, show="*")
        pass_entry.pack()
        
        def save():
            new_email = email_entry.get().strip()
            new_role = role_combo.get()
            new_pass = pass_entry.get().strip()
            conn = get_connection()
            cursor = conn.cursor()
            if new_pass:
                cursor.execute("UPDATE user SET email = %s, role = %s, password = %s WHERE id = %s",
                               (new_email, new_role, new_pass, user_id))
            else:
                cursor.execute("UPDATE user SET email = %s, role = %s WHERE id = %s",
                               (new_email, new_role, user_id))
            conn.commit()
            cursor.close()
            conn.close()
            messagebox.showinfo("Успех", "Данные обновлены")
            dialog.destroy()
            self.load_users()
        
        tk.Button(dialog, text="Сохранить", command=save).pack(pady=10)

# ------------------ Запуск приложения ------------------
if __name__ == "__main__":
    LoginWindow()