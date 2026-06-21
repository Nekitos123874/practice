import pytest
from models import Customer, Order, OrderItem, OrderStatus, Report

class TestCustomer:
    
    def test_create_customer(self):
        customer = Customer(name="Иван", phone="+79161234567", address="ул. Пушкина")
        assert customer.name == "Иван"
        assert customer.phone == "+79161234567"
        assert customer.address == "ул. Пушкина"
        assert customer.id is None
    
    def test_customer_with_id(self):
        customer = Customer(id=1, name="Мария", phone="+79167654321", address="ул. Ленина")
        assert customer.id == 1
        assert customer.name == "Мария"
    
    def test_customer_str(self):
        customer = Customer(id=1, name="Иван")
        assert str(customer) == "Customer(1, Иван)"

class TestOrderItem:
    
    def test_create_order_item(self):
        item = OrderItem(product_name="Пицца", quantity=2, price=750)
        assert item.product_name == "Пицца"
        assert item.quantity == 2
        assert item.price == 750
    
    def test_subtotal_calculation(self):
        item = OrderItem(product_name="Пицца", quantity=2, price=750)
        assert item.subtotal == 1500
    
    def test_subtotal_with_zero_quantity(self):
        item = OrderItem(product_name="Салат", quantity=0, price=300)
        assert item.subtotal == 0

class TestOrder:
    
    def test_create_order(self):
        order = Order(
            customer_id=1,
            order_date="2025-04-20",
            status=OrderStatus.NEW.value
        )
        assert order.customer_id == 1
        assert order.order_date == "2025-04-20"
        assert order.status == "новый"
        assert order.total == 0.0
        assert len(order.items) == 0
    
    def test_add_item(self):
        order = Order(customer_id=1, order_date="2025-04-20")
        item = OrderItem(product_name="Пицца", quantity=2, price=750)
        order.add_item(item)
        
        assert len(order.items) == 1
        assert order.total == 1500
    
    def test_add_multiple_items(self):
        order = Order(customer_id=1, order_date="2025-04-20")
        order.add_item(OrderItem(product_name="Пицца", quantity=1, price=750))
        order.add_item(OrderItem(product_name="Салат", quantity=2, price=300))
        
        assert len(order.items) == 2
        assert order.total == 1350  # 750 + 600
    
    def test_remove_item(self):
        order = Order(customer_id=1, order_date="2025-04-20")
        item1 = OrderItem(id=1, product_name="Пицца", quantity=1, price=750)
        item2 = OrderItem(id=2, product_name="Салат", quantity=2, price=300)
        
        order.add_item(item1)
        order.add_item(item2)
        order.remove_item(1)
        
        assert len(order.items) == 1
        assert order.total == 600
    
    def test_calculate_total(self):
        order = Order(customer_id=1, order_date="2025-04-20")
        order.add_item(OrderItem(product_name="Пицца", quantity=3, price=500))
        
        assert order.calculate_total() == 1500
        assert order.total == 1500
    
    def test_order_str(self):
        order = Order(id=1, customer_id=1, order_date="2025-04-20", status="новый")
        assert str(order) == "Order(1, customer=1, status=новый)"

class TestOrderStatus:
    
    def test_status_values(self):
        assert OrderStatus.NEW.value == "новый"
        assert OrderStatus.DELIVERING.value == "в доставке"
        assert OrderStatus.COMPLETED.value == "выполнен"
        assert OrderStatus.CANCELLED.value == "отменён"
    
    def test_status_enum(self):
        status = OrderStatus.NEW
        assert status == OrderStatus.NEW
        assert status != OrderStatus.COMPLETED

class TestReport:
    
    def test_create_report(self):
        report = Report(
            total_orders=10,
            orders_by_status={"новый": 3, "выполнен": 7},
            top_customers=[("Иван", 15000), ("Мария", 12000)],
            total_revenue=50000.0,
            period="month"
        )
        
        assert report.total_orders == 10
        assert report.orders_by_status["новый"] == 3
        assert len(report.top_customers) == 2
        assert report.total_revenue == 50000.0
        assert report.period == "month"
    
    def test_format_report(self):
        report = Report(
            total_orders=5,
            orders_by_status={"новый": 2, "выполнен": 3},
            top_customers=[("Иван", 10000)],
            total_revenue=25000.0,
            period="week"
        )
        
        report_str = report.format_report()
        assert "ОТЧЕТ ЗА ПЕРИОД: week" in report_str
        assert "Всего заказов: 5" in report_str
        assert "Общая выручка: 25000.00 руб." in report_str
        assert "новый: 2" in report_str
        assert "Иван: 10000.00 руб." in report_str
