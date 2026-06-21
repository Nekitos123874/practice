import pytest
import os
from database import Database
from models import Customer, Order, OrderItem, OrderStatus

@pytest.fixture
def db():
    db_path = "data/test_delivery.db"
    
    if os.path.exists(db_path):
        os.remove(db_path)
    
    database = Database(db_path)
    yield database
    database.close()
    
    if os.path.exists(db_path):
        os.remove(db_path)

class TestCustomerOperations:
    
    def test_create_customer(self, db):
        customer = Customer(name="Иван", phone="+79161234567", address="ул. Пушкина")
        customer_id = db.create_customer(customer)
        
        assert customer_id > 0
        
        saved_customer = db.get_customer(customer_id)
        assert saved_customer is not None
        assert saved_customer.name == "Иван"
        assert saved_customer.phone == "+79161234567"
        assert saved_customer.address == "ул. Пушкина"
    
    def test_get_nonexistent_customer(self, db):
        customer = db.get_customer(999)
        assert customer is None
    
    def test_get_all_customers(self, db):
        db.create_customer(Customer(name="Иван"))
        db.create_customer(Customer(name="Мария"))
        db.create_customer(Customer(name="Петр"))
        
        customers = db.get_all_customers()
        assert len(customers) == 3
    
    def test_update_customer(self, db):
        customer_id = db.create_customer(Customer(name="Иван"))
        
        updated_customer = Customer(
            id=customer_id,
            name="Иван Петров",
            phone="+79161234567",
            address="ул. Новая"
        )
        
        success = db.update_customer(updated_customer)
        assert success
        
        customer = db.get_customer(customer_id)
        assert customer.name == "Иван Петров"
        assert customer.address == "ул. Новая"
    
    def test_delete_customer_without_orders(self, db):
        customer_id = db.create_customer(Customer(name="Иван"))
        success = db.delete_customer(customer_id)
        assert success
        assert db.get_customer(customer_id) is None
    
    def test_delete_customer_with_orders(self, db):
        customer_id = db.create_customer(Customer(name="Иван"))
        
        order = Order(
            customer_id=customer_id,
            order_date="2025-04-20",
            status=OrderStatus.NEW.value
        )
        db.create_order(order)
        
        with pytest.raises(ValueError, match="Невозможно удалить клиента"):
            db.delete_customer(customer_id)

class TestOrderOperations:
    
    def test_create_order(self, db):
        customer_id = db.create_customer(Customer(name="Иван"))
        
        order = Order(
            customer_id=customer_id,
            order_date="2025-04-20",
            status=OrderStatus.NEW.value,
            items=[
                OrderItem(product_name="Пицца", quantity=2, price=750),
                OrderItem(product_name="Салат", quantity=1, price=300)
            ]
        )
        
        order_id = db.create_order(order)
        assert order_id > 0
        
        saved_order = db.get_order(order_id)
        assert saved_order is not None
        assert saved_order.customer_id == customer_id
        assert saved_order.status == "новый"
        assert len(saved_order.items) == 2
        assert saved_order.total == 1800
    
    def test_get_all_orders(self, db):
        customer_id = db.create_customer(Customer(name="Иван"))
        
        for i in range(3):
            order = Order(
                customer_id=customer_id,
                order_date=f"2025-04-2{i}",
                status=OrderStatus.NEW.value
            )
            db.create_order(order)
        
        orders = db.get_all_orders()
        assert len(orders) == 3
    
    def test_filter_orders_by_status(self, db):
        customer_id = db.create_customer(Customer(name="Иван"))
        
        db.create_order(Order(customer_id=customer_id, order_date="2025-04-20", status="новый"))
        db.create_order(Order(customer_id=customer_id, order_date="2025-04-21", status="выполнен"))
        
        new_orders = db.get_all_orders(status="новый")
        assert len(new_orders) == 1
        assert new_orders[0].status == "новый"
        
        completed_orders = db.get_all_orders(status="выполнен")
        assert len(completed_orders) == 1
        assert completed_orders[0].status == "выполнен"
    
    def test_update_order(self, db):
        customer_id = db.create_customer(Customer(name="Иван"))
        order_id = db.create_order(Order(
            customer_id=customer_id,
            order_date="2025-04-20",
            status="новый"
        ))
        
        updated_order = Order(
            id=order_id,
            customer_id=customer_id,
            order_date="2025-04-21",
            status="выполнен",
            items=[OrderItem(product_name="Пицца", quantity=1, price=750)]
        )
        
        success = db.update_order(updated_order)
        assert success
        
        order = db.get_order(order_id)
        assert order.order_date == "2025-04-21"
        assert order.status == "выполнен"
        assert len(order.items) == 1
        assert order.total == 750
    
    def test_delete_order(self, db):
        customer_id = db.create_customer(Customer(name="Иван"))
        order_id = db.create_order(Order(
            customer_id=customer_id,
            order_date="2025-04-20"
        ))
        
        success = db.delete_order(order_id)
        assert success
        assert db.get_order(order_id) is None

class TestReports:
    
    def test_generate_report_empty(self, db):
        report = db.generate_report()
        assert report.total_orders == 0
        assert report.total_revenue == 0
        assert len(report.orders_by_status) == 0
        assert len(report.top_customers) == 0
    
    def test_generate_report_with_data(self, db):
        customer1_id = db.create_customer(Customer(name="Иван"))
        customer2_id = db.create_customer(Customer(name="Мария"))
        
        db.create_order(Order(
            customer_id=customer1_id,
            order_date="2025-04-20",
            status="выполнен",
            items=[OrderItem(product_name="Пицца", quantity=1, price=1000)]
        ))
        
        db.create_order(Order(
            customer_id=customer2_id,
            order_date="2025-04-21",
            status="новый",
            items=[OrderItem(product_name="Салат", quantity=2, price=500)]
        ))
        
        db.create_order(Order(
            customer_id=customer1_id,
            order_date="2025-04-22",
            status="выполнен",
            items=[OrderItem(product_name="Напиток", quantity=3, price=200)]
        ))
        
        report = db.generate_report()
        assert report.total_orders == 3
        assert report.total_revenue == 2600
        assert report.orders_by_status["выполнен"] == 2
        assert report.orders_by_status["новый"] == 1
        assert len(report.top_customers) == 2
        assert report.top_customers[0][0] == "Иван"
        assert report.top_customers[0][1] == 1600
