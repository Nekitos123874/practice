import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from database import Database
from models import Customer, Order, OrderItem, OrderStatus
from data_export import DataExporter
from logger_config import logger

class DeliveryApp:
    
    def __init__(self, root):
        self.root = root
        self.root.title("Система учета заказов - Быстрая доставка")
        self.root.geometry("1200x700")
        
        self.db = Database()
        
        self.create_widgets()
        
        self.load_orders()
        
        logger.info("GUI приложение запущено")
    
    def create_widgets(self):
        filter_frame = ttk.LabelFrame(self.root, text="Фильтры", padding=10)
        filter_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(filter_frame, text="Статус:").grid(row=0, column=0, padx=5)
        self.status_filter = ttk.Combobox(
            filter_frame,
            values=["Все"] + [status.value for status in OrderStatus],
            state="readonly",
            width=20
        )
        self.status_filter.set("Все")
        self.status_filter.grid(row=0, column=1, padx=5)
        self.status_filter.bind('<<ComboboxSelected>>', lambda e: self.load_orders())
        
        ttk.Button(
            filter_frame,
            text="Сбросить фильтры",
            command=self.reset_filters
        ).grid(row=0, column=2, padx=20)
        
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(
            button_frame,
            text="Добавить заказ",
            command=self.add_order
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame,
            text="Редактировать заказ",
            command=self.edit_order
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame,
            text="Удалить заказ",
            command=self.delete_order
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame,
            text="Показать отчёт",
            command=self.show_report
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame,
            text="Экспорт в XML",
            command=self.export_orders
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame,
            text="Импорт из XML",
            command=self.import_orders
        ).pack(side=tk.LEFT, padx=5)
        
        tree_frame = ttk.Frame(self.root)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.tree = ttk.Treeview(
            tree_frame,
            columns=("ID", "Клиент", "Дата", "Статус", "Сумма", "Товары"),
            show="headings",
            selectmode="browse"
        )
        
        self.tree.heading("ID", text="ID")
        self.tree.heading("Клиент", text="Клиент")
        self.tree.heading("Дата", text="Дата")
        self.tree.heading("Статус", text="Статус")
        self.tree.heading("Сумма", text="Сумма")
        self.tree.heading("Товары", text="Товары")
        
        self.tree.column("ID", width=50)
        self.tree.column("Клиент", width=200)
        self.tree.column("Дата", width=100)
        self.tree.column("Статус", width=100)
        self.tree.column("Сумма", width=100)
        self.tree.column("Товары", width=300)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.tree.bind("<Double-1>", lambda e: self.edit_order())
    
    def load_orders(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        status = self.status_filter.get()
        if status == "Все":
            status = None
        
        orders = self.db.get_all_orders(status=status)
        
        for order in orders:
            customer = self.db.get_customer(order.customer_id)
            customer_name = customer.name if customer else f"ID: {order.customer_id}"
            
            items_str = ", ".join([
                f"{item.product_name} x{item.quantity}"
                for item in order.items
            ])
            
            self.tree.insert("", tk.END, values=(
                order.id,
                customer_name,
                order.order_date,
                order.status,
                f"{order.total:.2f}",
                items_str
            ))
        
        logger.info(f"Загружено {len(orders)} заказов")
    
    def reset_filters(self):
        self.status_filter.set("Все")
        self.load_orders()
    
    def add_order(self):
        OrderDialog(self.root, self.db, self.load_orders)
    
    def edit_order(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите заказ для редактирования")
            return
        
        order_id = int(self.tree.item(selected[0])['values'][0])
        OrderDialog(self.root, self.db, self.load_orders, order_id)
    
    def delete_order(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите заказ для удаления")
            return
        
        if messagebox.askyesno("Подтверждение", "Вы уверены, что хотите удалить заказ?"):
            order_id = int(self.tree.item(selected[0])['values'][0])
            try:
                self.db.delete_order(order_id)
                self.load_orders()
                messagebox.showinfo("Успех", "Заказ удален")
                logger.info(f"Удален заказ ID: {order_id}")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось удалить заказ: {e}")
                logger.error(f"Ошибка удаления заказа: {e}")
    
    def show_report(self):
        ReportDialog(self.root, self.db)
    
    def export_orders(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xml",
            filetypes=[
                ("XML files", "*.xml"),
                ("All files", "*.*")
            ],
            title="Экспорт заказов в XML"
        )
        
        if not file_path:
            return
        
        orders = self.db.get_all_orders()
        
        if not orders:
            messagebox.showwarning("Предупреждение", "Нет заказов для экспорта")
            return
        
        success = DataExporter.export_to_xml(orders, file_path)
        
        if success:
            messagebox.showinfo("Успех", f"Экспортировано {len(orders)} заказов в XML")
            logger.info(f"Экспортировано {len(orders)} заказов в {file_path}")
        else:
            messagebox.showerror("Ошибка", "Не удалось экспортировать данные")
    
    def import_orders(self):
        file_path = filedialog.askopenfilename(
            filetypes=[
                ("XML files", "*.xml"),
                ("All files", "*.*")
            ],
            title="Импорт заказов из XML"
        )
        
        if not file_path:
            return
        
        try:
            orders = DataExporter.import_from_xml(file_path)
            
            imported_count = 0
            for order in orders:
                try:
                    customer = self.db.get_customer(order.customer_id)
                    if not customer:
                        logger.warning(f"Клиент с ID {order.customer_id} не найден")
                        continue
                    
                    self.db.create_order(order)
                    imported_count += 1
                except Exception as e:
                    logger.error(f"Ошибка импорта заказа: {e}")
            
            self.load_orders()
            messagebox.showinfo("Успех", f"Импортировано {imported_count} из {len(orders)} заказов")
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка импорта: {e}")
            logger.error(f"Ошибка импорта: {e}")
    
    def __del__(self):
        if hasattr(self, 'db'):
            self.db.close()

class OrderDialog:
    
    def __init__(self, parent, db, callback, order_id=None):
        self.parent = parent
        self.db = db
        self.callback = callback
        self.order_id = order_id
        self.items = []
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Редактировать заказ" if order_id else "Новый заказ")
        self.dialog.geometry("600x500")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self.create_widgets()
        
        if order_id:
            self.load_order()
        
        self.dialog.wait_window()
    
    def create_widgets(self):
        main_frame = ttk.Frame(self.dialog, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text="Клиент:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.customer_var = tk.StringVar()
        self.customer_combo = ttk.Combobox(
            main_frame,
            textvariable=self.customer_var,
            state="readonly",
            width=40
        )
        self.customer_combo.grid(row=0, column=1, columnspan=2, sticky=tk.EW, pady=5)
        
        self.customers = self.db.get_all_customers()
        self.customer_combo['values'] = [f"{c.id}: {c.name}" for c in self.customers]
        
        ttk.Label(main_frame, text="Дата заказа:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ttk.Entry(main_frame, textvariable=self.date_var, width=42).grid(
            row=1, column=1, columnspan=2, sticky=tk.EW, pady=5
        )
        
        ttk.Label(main_frame, text="Статус:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.status_var = tk.StringVar(value=OrderStatus.NEW.value)
        status_combo = ttk.Combobox(
            main_frame,
            textvariable=self.status_var,
            values=[s.value for s in OrderStatus],
            state="readonly",
            width=40
        )
        status_combo.grid(row=2, column=1, columnspan=2, sticky=tk.EW, pady=5)
        
        items_frame = ttk.LabelFrame(main_frame, text="Товары", padding=5)
        items_frame.grid(row=3, column=0, columnspan=3, sticky=tk.NSEW, pady=10)
        
        self.items_tree = ttk.Treeview(
            items_frame,
            columns=("Товар", "Кол-во", "Цена", "Сумма"),
            show="headings",
            height=5
        )
        self.items_tree.heading("Товар", text="Товар")
        self.items_tree.heading("Кол-во", text="Кол-во")
        self.items_tree.heading("Цена", text="Цена")
        self.items_tree.heading("Сумма", text="Сумма")
        
        self.items_tree.column("Товар", width=200)
        self.items_tree.column("Кол-во", width=70)
        self.items_tree.column("Цена", width=100)
        self.items_tree.column("Сумма", width=100)
        
        self.items_tree.pack(fill=tk.BOTH, expand=True)
        
        items_btn_frame = ttk.Frame(items_frame)
        items_btn_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(
            items_btn_frame,
            text="Добавить товар",
            command=self.add_item
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            items_btn_frame,
            text="Удалить товар",
            command=self.remove_item
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(main_frame, text="Итого:").grid(row=4, column=0, sticky=tk.W, pady=10)
        self.total_label = ttk.Label(main_frame, text="0.00", font=("Arial", 14, "bold"))
        self.total_label.grid(row=4, column=1, sticky=tk.W, pady=10)
        
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=5, column=0, columnspan=3, pady=10)
        
        ttk.Button(
            btn_frame,
            text="Сохранить",
            command=self.save_order
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            btn_frame,
            text="Отмена",
            command=self.dialog.destroy
        ).pack(side=tk.LEFT, padx=5)
        
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(3, weight=1)
    
    def add_item(self):
        ItemDialog(self.dialog, self.items, self.items_tree, self.update_total)
    
    def remove_item(self):
        selected = self.items_tree.selection()
        if selected:
            item_index = self.items_tree.index(selected[0])
            del self.items[item_index]
            self.items_tree.delete(selected[0])
            self.update_total()
    
    def update_total(self):
        total = sum(item['quantity'] * item['price'] for item in self.items)
        self.total_label.config(text=f"{total:.2f}")
    
    def load_order(self):
        order = self.db.get_order(self.order_id)
        if not order:
            messagebox.showerror("Ошибка", "Заказ не найден")
            self.dialog.destroy()
            return
        
        for i, customer in enumerate(self.customers):
            if customer.id == order.customer_id:
                self.customer_combo.current(i)
                break
        
        self.date_var.set(order.order_date)
        self.status_var.set(order.status)
        
        self.items = [
            {
                "product_name": item.product_name,
                "quantity": item.quantity,
                "price": item.price
            }
            for item in order.items
        ]
        
        for item in self.items:
            self.items_tree.insert("", tk.END, values=(
                item['product_name'],
                item['quantity'],
                f"{item['price']:.2f}",
                f"{item['quantity'] * item['price']:.2f}"
            ))
        
        self.update_total()
    
    def save_order(self):
        if not self.customer_var.get():
            messagebox.showerror("Ошибка", "Выберите клиента")
            return
        
        if not self.items:
            messagebox.showerror("Ошибка", "Добавьте хотя бы один товар")
            return
        
        customer_id = int(self.customer_var.get().split(":")[0])
        
        order = Order(
            id=self.order_id,
            customer_id=customer_id,
            order_date=self.date_var.get(),
            status=self.status_var.get(),
            items=[
                OrderItem(
                    product_name=item['product_name'],
                    quantity=item['quantity'],
                    price=item['price']
                )
                for item in self.items
            ]
        )
        
        try:
            if self.order_id:
                self.db.update_order(order)
                messagebox.showinfo("Успех", "Заказ обновлен")
                logger.info(f"Обновлен заказ ID: {self.order_id}")
            else:
                self.db.create_order(order)
                messagebox.showinfo("Успех", "Заказ создан")
                logger.info("Создан новый заказ")
            
            self.callback()
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить заказ: {e}")
            logger.error(f"Ошибка сохранения заказа: {e}")

class ItemDialog:
    
    def __init__(self, parent, items, tree, callback):
        self.parent = parent
        self.items = items
        self.tree = tree
        self.callback = callback
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Добавить товар")
        self.dialog.geometry("300x200")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self.create_widgets()
        self.dialog.wait_window()
    
    def create_widgets(self):
        frame = ttk.Frame(self.dialog, padding=10)
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="Название:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.name_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.name_var, width=25).grid(row=0, column=1, pady=5)
        
        ttk.Label(frame, text="Количество:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.quantity_var = tk.IntVar(value=1)
        ttk.Spinbox(
            frame,
            from_=1,
            to=100,
            textvariable=self.quantity_var,
            width=22
        ).grid(row=1, column=1, pady=5)
        
        ttk.Label(frame, text="Цена:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.price_var = tk.DoubleVar(value=0.0)
        ttk.Entry(frame, textvariable=self.price_var, width=25).grid(row=2, column=1, pady=5)
        
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=3, column=0, columnspan=2, pady=10)
        
        ttk.Button(
            btn_frame,
            text="Добавить",
            command=self.add_item
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            btn_frame,
            text="Отмена",
            command=self.dialog.destroy
        ).pack(side=tk.LEFT, padx=5)
    
    def add_item(self):
        if not self.name_var.get():
            messagebox.showerror("Ошибка", "Введите название товара")
            return
        
        item = {
            "product_name": self.name_var.get(),
            "quantity": self.quantity_var.get(),
            "price": self.price_var.get()
        }
        
        self.items.append(item)
        self.tree.insert("", tk.END, values=(
            item['product_name'],
            item['quantity'],
            f"{item['price']:.2f}",
            f"{item['quantity'] * item['price']:.2f}"
        ))
        
        self.callback()
        self.dialog.destroy()

class ReportDialog:
    
    def __init__(self, parent, db):
        self.parent = parent
        self.db = db
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Отчет")
        self.dialog.geometry("500x400")
        self.dialog.transient(parent)
        
        self.create_widgets()
    
    def create_widgets(self):
        frame = ttk.Frame(self.dialog, padding=10)
        frame.pack(fill=tk.BOTH, expand=True)
        
        period_frame = ttk.Frame(frame)
        period_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(period_frame, text="Период:").pack(side=tk.LEFT, padx=5)
        self.period_var = tk.StringVar(value="all")
        period_combo = ttk.Combobox(
            period_frame,
            textvariable=self.period_var,
            values=["all", "day", "week", "month"],
            state="readonly",
            width=15
        )
        period_combo.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            period_frame,
            text="Обновить",
            command=self.update_report
        ).pack(side=tk.LEFT, padx=5)
        
        self.report_text = tk.Text(frame, wrap=tk.WORD, font=("Courier", 10))
        self.report_text.pack(fill=tk.BOTH, expand=True, pady=10)
        
        scrollbar = ttk.Scrollbar(self.report_text)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.report_text.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.report_text.yview)
        
        ttk.Button(
            frame,
            text="Закрыть",
            command=self.dialog.destroy
        ).pack(pady=10)
        
        self.update_report()
    
    def update_report(self):
        try:
            report = self.db.generate_report(self.period_var.get())
            self.report_text.delete(1.0, tk.END)
            self.report_text.insert(1.0, report.format_report())
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка генерации отчета: {e}")
            logger.error(f"Ошибка генерации отчета: {e}")


root = tk.Tk()
app = DeliveryApp(root)
root.mainloop()
