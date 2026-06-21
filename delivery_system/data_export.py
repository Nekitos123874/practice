import xml.etree.ElementTree as ET
from typing import List
from models import Order, OrderItem
from logger_config import logger

class DataExporter:
    
    @staticmethod
    def export_to_xml(orders: List[Order], file_path: str) -> bool:
        try:
            root = ET.Element("orders")
            
            for order in orders:
                order_elem = ET.SubElement(root, "order")
                ET.SubElement(order_elem, "id").text = str(order.id)
                ET.SubElement(order_elem, "customer_id").text = str(order.customer_id)
                ET.SubElement(order_elem, "order_date").text = order.order_date
                ET.SubElement(order_elem, "status").text = order.status
                ET.SubElement(order_elem, "total").text = str(order.total)
                
                items_elem = ET.SubElement(order_elem, "items")
                for item in order.items:
                    item_elem = ET.SubElement(items_elem, "item")
                    ET.SubElement(item_elem, "product_name").text = item.product_name
                    ET.SubElement(item_elem, "quantity").text = str(item.quantity)
                    ET.SubElement(item_elem, "price").text = str(item.price)
            
            tree = ET.ElementTree(root)
            tree.write(file_path, encoding='utf-8', xml_declaration=True)
            
            logger.info(f"Экспортировано {len(orders)} заказов в XML: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка экспорта в XML: {e}")
            return False
    
    @staticmethod
    def import_from_xml(file_path: str) -> List[Order]:
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()
            
            if root.tag != "orders":
                raise ValueError("Некорректный формат XML: корневой элемент должен быть 'orders'")
            
            orders = []
            for order_elem in root.findall("order"):
                customer_id_elem = order_elem.find("customer_id")
                order_date_elem = order_elem.find("order_date")
                status_elem = order_elem.find("status")
                
                if customer_id_elem is None or order_date_elem is None or status_elem is None:
                    raise ValueError("Отсутствуют обязательные поля в заказе")
                
                customer_id = int(customer_id_elem.text)
                order_date = order_date_elem.text
                status = status_elem.text
                

                items = []
                items_elem = order_elem.find("items")
                if items_elem is not None:
                    for item_elem in items_elem.findall("item"):
                        product_name_elem = item_elem.find("product_name")
                        quantity_elem = item_elem.find("quantity")
                        price_elem = item_elem.find("price")
                        
                        if product_name_elem is None or quantity_elem is None or price_elem is None:
                            continue
                        
                        product_name = product_name_elem.text
                        quantity = int(quantity_elem.text)
                        price = float(price_elem.text)
                        
                        items.append(OrderItem(
                            product_name=product_name,
                            quantity=quantity,
                            price=price
                        ))
                
                order = Order(
                    id=int(order_elem.find("id").text) if order_elem.find("id") is not None else None,
                    customer_id=customer_id,
                    order_date=order_date,
                    status=status,
                    items=items
                )
                orders.append(order)
            
            logger.info(f"Импортировано {len(orders)} заказов из XML: {file_path}")
            return orders
            
        except Exception as e:
            logger.error(f"Ошибка импорта из XML: {e}")
            raise
