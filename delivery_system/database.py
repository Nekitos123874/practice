import sqlite3
import os
from datetime import datetime, timedelta
from typing import List, Optional
from models import Customer, Order, OrderItem, Report
from logger_config import logger

class Database:
    
    def __init__(self, db_path: str = "data/delivery.db"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._create_tables()
        logger.info(f"База данных инициализирована: {db_path}")
    
    def _create_tables(self):
        cursor = self.conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT,
                address TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                order_date TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('новый','в доставке','выполнен','отменён')),
                total REAL NOT NULL DEFAULT 0,
                FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE RESTRICT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
            )
        """)
        
        self.conn.commit()
        logger.info("Таблицы созданы/проверены")
    
    
    def create_customer(self, customer: Customer) -> int:
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO customers (name, phone, address) VALUES (?, ?, ?)",
            (customer.name, customer.phone, customer.address)
        )
        self.conn.commit()
        customer_id = cursor.lastrowid
        logger.info(f"Создан клиент: {customer.name} (ID: {customer_id})")
        return customer_id
    
    def get_customer(self, customer_id: int) -> Optional[Customer]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM customers WHERE id = ?", (customer_id,))
        row = cursor.fetchone()
        
        if row:
            return Customer(
                id=row['id'],
                name=row['name'],
                phone=row['phone'],
                address=row['address']
            )
        return None
    
    def get_all_customers(self) -> List[Customer]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM customers ORDER BY name")
        return [
            Customer(
                id=row['id'],
                name=row['name'],
                phone=row['phone'],
                address=row['address']
            )
            for row in cursor.fetchall()
        ]
    
    def update_customer(self, customer: Customer) -> bool:
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE customers SET name = ?, phone = ?, address = ? WHERE id = ?",
            (customer.name, customer.phone, customer.address, customer.id)
        )
        self.conn.commit()
        success = cursor.rowcount > 0
        if success:
            logger.info(f"Обновлен клиент ID: {customer.id}")
        return success
    
    def delete_customer(self, customer_id: int) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("SELECT COUNT(*) as count FROM orders WHERE customer_id = ?", (customer_id,))
        if cursor.fetchone()['count'] > 0:
            raise ValueError(f"Невозможно удалить клиента ID {customer_id}: есть связанные заказы")
        
        cursor.execute("DELETE FROM customers WHERE id = ?", (customer_id,))
        self.conn.commit()
        success = cursor.rowcount > 0
        if success:
            logger.info(f"Удален клиент ID: {customer_id}")
        return success
    
    def create_order(self, order: Order) -> int:
        cursor = self.conn.cursor()
        
        cursor.execute(
            "INSERT INTO orders (customer_id, order_date, status, total) VALUES (?, ?, ?, ?)",
            (order.customer_id, order.order_date, order.status, order.total or 0)
        )
        order_id = cursor.lastrowid
        
        for item in order.items:
            cursor.execute(
                "INSERT INTO order_items (order_id, product_name, quantity, price) VALUES (?, ?, ?, ?)",
                (order_id, item.product_name, item.quantity, item.price)
            )
        
        cursor.execute(
            "UPDATE orders SET total = COALESCE((SELECT SUM(quantity * price) FROM order_items WHERE order_id = ?), 0) WHERE id = ?",
            (order_id, order_id)
        )
        
        self.conn.commit()
        logger.info(f"Создан заказ ID: {order_id}")
        return order_id
    
    def get_order(self, order_id: int) -> Optional[Order]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        order_row = cursor.fetchone()
        
        if not order_row:
            return None
        
        cursor.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,))
        items = [
            OrderItem(
                id=row['id'],
                order_id=row['order_id'],
                product_name=row['product_name'],
                quantity=row['quantity'],
                price=row['price']
            )
            for row in cursor.fetchall()
        ]
        
        return Order(
            id=order_row['id'],
            customer_id=order_row['customer_id'],
            order_date=order_row['order_date'],
            status=order_row['status'],
            total=order_row['total'],
            items=items
        )
    
    def get_all_orders(self, status: Optional[str] = None, 
                       date_from: Optional[str] = None, 
                       date_to: Optional[str] = None) -> List[Order]:
        cursor = self.conn.cursor()
        
        query = "SELECT * FROM orders WHERE 1=1"
        params = []
        
        if status:
            query += " AND status = ?"
            params.append(status)
        
        if date_from:
            query += " AND order_date >= ?"
            params.append(date_from)
        
        if date_to:
            query += " AND order_date <= ?"
            params.append(date_to)
        
        query += " ORDER BY order_date DESC"
        
        cursor.execute(query, params)
        orders = []
        
        for order_row in cursor.fetchall():
            cursor.execute("SELECT * FROM order_items WHERE order_id = ?", (order_row['id'],))
            items = [
                OrderItem(
                    id=row['id'],
                    order_id=row['order_id'],
                    product_name=row['product_name'],
                    quantity=row['quantity'],
                    price=row['price']
                )
                for row in cursor.fetchall()
            ]
            
            orders.append(Order(
                id=order_row['id'],
                customer_id=order_row['customer_id'],
                order_date=order_row['order_date'],
                status=order_row['status'],
                total=order_row['total'],
                items=items
            ))
        
        return orders
    
    def update_order(self, order: Order) -> bool:
        cursor = self.conn.cursor()
        
        cursor.execute(
            "UPDATE orders SET customer_id = ?, order_date = ?, status = ? WHERE id = ?",
            (order.customer_id, order.order_date, order.status, order.id)
        )
        
        cursor.execute("DELETE FROM order_items WHERE order_id = ?", (order.id,))
        
        for item in order.items:
            cursor.execute(
                "INSERT INTO order_items (order_id, product_name, quantity, price) VALUES (?, ?, ?, ?)",
                (order.id, item.product_name, item.quantity, item.price)
            )
        
        cursor.execute(
            "UPDATE orders SET total = (SELECT SUM(quantity * price) FROM order_items WHERE order_id = ?) WHERE id = ?",
            (order.id, order.id)
        )
        
        self.conn.commit()
        logger.info(f"Обновлен заказ ID: {order.id}")
        return True
    
    def delete_order(self, order_id: int) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM orders WHERE id = ?", (order_id,))
        self.conn.commit()
        success = cursor.rowcount > 0
        if success:
            logger.info(f"Удален заказ ID: {order_id}")
        return success
    
    def generate_report(self, period: str = "all") -> Report:

        cursor = self.conn.cursor()
        
        date_from = None
        now = datetime.now()
        
        if period == "day":
            date_from = now.strftime("%Y-%m-%d")
        elif period == "week":
            date_from = (now - timedelta(days=7)).strftime("%Y-%m-%d")
        elif period == "month":
            date_from = (now - timedelta(days=30)).strftime("%Y-%m-%d")
        
        if date_from:
            cursor.execute(
                "SELECT COUNT(*) as count, COALESCE(SUM(total), 0) as revenue FROM orders WHERE order_date >= ?",
                (date_from,)
            )
        else:
            cursor.execute("SELECT COUNT(*) as count, COALESCE(SUM(total), 0) as revenue FROM orders")
        
        row = cursor.fetchone()
        report = Report(
            total_orders=row['count'],
            total_revenue=row['revenue'],
            period=period
        )
        
        if date_from:
            cursor.execute(
                "SELECT status, COUNT(*) as count FROM orders WHERE order_date >= ? GROUP BY status",
                (date_from,)
            )
        else:
            cursor.execute("SELECT status, COUNT(*) as count FROM orders GROUP BY status")
        
        report.orders_by_status = {row['status']: row['count'] for row in cursor.fetchall()}
        
        if date_from:
            cursor.execute("""
                SELECT c.name, SUM(o.total) as total_sum
                FROM orders o
                JOIN customers c ON o.customer_id = c.id
                WHERE o.order_date >= ?
                GROUP BY o.customer_id
                ORDER BY total_sum DESC
                LIMIT 3
            """, (date_from,))
        else:
            cursor.execute("""
                SELECT c.name, SUM(o.total) as total_sum
                FROM orders o
                JOIN customers c ON o.customer_id = c.id
                GROUP BY o.customer_id
                ORDER BY total_sum DESC
                LIMIT 3
            """)
        
        report.top_customers = [(row['name'], row['total_sum']) for row in cursor.fetchall()]
        
        logger.info(f"Отчет за период: {period}")
        return report
    
    def close(self):
        self.conn.close()
        logger.info("Соединение с базой данных закрыто")
