from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum

class OrderStatus(Enum):
    NEW = "новый"
    DELIVERING = "в доставке"
    COMPLETED = "выполнен"
    CANCELLED = "отменён"

@dataclass
class Customer:
    name: str
    phone: str = ""
    address: str = ""
    id: Optional[int] = None
    
    def __str__(self):
        return f"Customer({self.id}, {self.name})"
    
    def __repr__(self):
        return self.__str__()

@dataclass
class OrderItem:
    product_name: str
    quantity: int
    price: float
    id: Optional[int] = None
    order_id: Optional[int] = None
    
    @property
    def subtotal(self) -> float:
        return self.quantity * self.price

@dataclass
class Order:
    customer_id: int
    order_date: str
    status: str = OrderStatus.NEW.value
    items: List[OrderItem] = field(default_factory=list)
    id: Optional[int] = None
    total: float = 0.0
    
    def __post_init__(self):
        if not self.total and self.items:
            self.total = self.calculate_total()
    
    def calculate_total(self) -> float:
        return sum(item.subtotal for item in self.items)
    
    def add_item(self, item: OrderItem):
        self.items.append(item)
        self.total = self.calculate_total()
    
    def remove_item(self, item_id: int):
        self.items = [item for item in self.items if item.id != item_id]
        self.total = self.calculate_total()
    
    def __str__(self):
        return f"Order({self.id}, customer={self.customer_id}, status={self.status})"
    
    def __repr__(self):
        return self.__str__()

@dataclass
class Report:
    total_orders: int = 0
    orders_by_status: dict = field(default_factory=dict)
    top_customers: List[tuple] = field(default_factory=list)
    total_revenue: float = 0.0
    period: str = "all"
    
    def format_report(self) -> str:
        report = [
            "=" * 50,
            f"ОТЧЕТ ЗА ПЕРИОД: {self.period}",
            "=" * 50,
            f"\nВсего заказов: {self.total_orders}",
            f"Общая выручка: {self.total_revenue:.2f} руб.",
            "\nЗаказы по статусам:"
        ]
        
        for status, count in self.orders_by_status.items():
            report.append(f"  - {status}: {count}")
        
        if self.top_customers:
            report.append("\nТоп-3 клиента по сумме заказов:")
            for i, (name, total) in enumerate(self.top_customers, 1):
                report.append(f"  {i}. {name}: {total:.2f} руб.")
        
        report.append("=" * 50)
        return "\n".join(report)
