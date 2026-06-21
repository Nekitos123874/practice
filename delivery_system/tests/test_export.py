import pytest
import os
import xml.etree.ElementTree as ET
from models import Order, OrderItem
from data_export import DataExporter

@pytest.fixture
def sample_orders():
    return [
        Order(
            id=1,
            customer_id=1,
            order_date="2025-04-20",
            status="новый",
            items=[
                OrderItem(product_name="Пицца", quantity=2, price=750),
                OrderItem(product_name="Салат", quantity=1, price=300)
            ]
        ),
        Order(
            id=2,
            customer_id=2,
            order_date="2025-04-21",
            status="выполнен",
            items=[
                OrderItem(product_name="Напиток", quantity=3, price=150)
            ]
        )
    ]

class TestXMLExport:
    
    def test_export_to_xml(self, sample_orders, tmp_path):
        file_path = tmp_path / "test_export.xml"
        success = DataExporter.export_to_xml(sample_orders, str(file_path))
        
        assert success
        assert file_path.exists()
        
        tree = ET.parse(file_path)
        root = tree.getroot()
        
        assert root.tag == "orders"
        assert len(root.findall("order")) == 2
    
    def test_import_from_xml(self, sample_orders, tmp_path):
        file_path = tmp_path / "test_import.xml"
        DataExporter.export_to_xml(sample_orders, str(file_path))
        
        imported_orders = DataExporter.import_from_xml(str(file_path))
        
        assert len(imported_orders) == 2
        assert imported_orders[0].id == 1
        assert imported_orders[0].customer_id == 1
        assert len(imported_orders[0].items) == 2
    
    def test_import_invalid_xml(self, tmp_path):
        file_path = tmp_path / "invalid.xml"
        file_path.write_text("<invalid>content</invalid>")
        
        with pytest.raises(ValueError, match="корневой элемент должен быть 'orders'"):
            DataExporter.import_from_xml(str(file_path))
    
    def test_round_trip_xml(self, sample_orders, tmp_path):
        export_path = tmp_path / "export.xml"
        DataExporter.export_to_xml(sample_orders, str(export_path))
        
        imported_orders = DataExporter.import_from_xml(str(export_path))
        
        assert len(imported_orders) == len(sample_orders)
        for original, imported in zip(sample_orders, imported_orders):
            assert original.customer_id == imported.customer_id
            assert original.status == imported.status
            assert original.total == imported.total
            assert len(original.items) == len(imported.items)
    
    def test_export_empty_orders(self, tmp_path):
        file_path = tmp_path / "empty.xml"
        DataExporter.export_to_xml([], str(file_path))
        
        assert file_path.exists()
        
        tree = ET.parse(file_path)
        root = tree.getroot()
        assert root.tag == "orders"
        assert len(root.findall("order")) == 0
    
    def test_import_xml_with_missing_fields(self, tmp_path):
        xml_content = '<?xml version="1.0" encoding="utf-8"?><orders><order><id>1</id><status>новый</status></order></orders>'
    
        file_path = tmp_path / "missing_fields.xml"
        file_path.write_text(xml_content)
    
        with pytest.raises(ValueError, match="Отсутствуют обязательные поля"):
            DataExporter.import_from_xml(str(file_path))
    
    def test_import_nonexistent_file(self):
        with pytest.raises(FileNotFoundError):
            DataExporter.import_from_xml("nonexistent.xml")
    
    def test_export_preserves_data(self, sample_orders, tmp_path):
        file_path = tmp_path / "preserve_test.xml"
        DataExporter.export_to_xml(sample_orders, str(file_path))
        
        tree = ET.parse(file_path)
        root = tree.getroot()
        
        first_order = root.find("order")
        assert first_order.find("customer_id").text == "1"
        assert first_order.find("order_date").text == "2025-04-20"
        assert first_order.find("status").text == "новый"
        
        items = first_order.find("items")
        assert len(items.findall("item")) == 2
