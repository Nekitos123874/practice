import argparse
import os
from database import Database
from data_export import DataExporter
from logger_config import logger

def cmd_report(db: Database, args):
    try:
        report = db.generate_report(args.period)
        print(report.format_report())
        logger.info(f"Отчет сгенерирован для периода: {args.period}")
    except Exception as e:
        logger.error(f"Ошибка генерации отчета: {e}")
        print(f"Ошибка: {e}")

def cmd_export(db: Database, args):
    try:
        orders = db.get_all_orders()
        
        if not orders:
            print("Нет заказов для экспорта")
            return
        
        if not args.file.endswith('.xml'):
            print("Предупреждение: Рекомендуется использовать расширение .xml для файла экспорта")
        
        success = DataExporter.export_to_xml(orders, args.file)
        
        if success:
            print(f"Успешно экспортировано {len(orders)} заказов в {args.file}")
        else:
            print("Ошибка экспорта")
            
    except Exception as e:
        logger.error(f"Ошибка экспорта: {e}")
        print(f"Ошибка: {e}")

def cmd_import(db: Database, args):
    try:
        file_path = args.file
        
        if not os.path.exists(file_path):
            print(f"Ошибка: Файл {file_path} не найден")
            return
        
        orders = DataExporter.import_from_xml(file_path)
        
        imported_count = 0
        for order in orders:
            try:
                customer = db.get_customer(order.customer_id)
                if not customer:
                    print(f"Предупреждение: Клиент с ID {order.customer_id} не найден, пропускаем заказ")
                    continue
                
                db.create_order(order)
                imported_count += 1
            except Exception as e:
                logger.error(f"Ошибка импорта заказа: {e}")
                print(f"Ошибка импорта заказа: {e}")
        
        print(f"Успешно импортировано {imported_count} из {len(orders)} заказов")
        
    except Exception as e:
        logger.error(f"Ошибка импорта: {e}")
        print(f"Ошибка: {e}")

parser = argparse.ArgumentParser(
    description='Система учета заказов "Быстрая доставка" - CLI режим'
)
    
subparsers = parser.add_subparsers(dest='command', help='Доступные команды')
    
report_parser = subparsers.add_parser('report', help='Генерация отчета')
report_parser.add_argument(
    '--period',
    choices=['day', 'week', 'month', 'all'],
    default='all',
    help='Период отчета (по умолчанию: all)'
)

export_parser = subparsers.add_parser('export', help='Экспорт заказов в XML')
export_parser.add_argument(
    '--file',
    required=True,
    help='Путь к файлу для экспорта (.xml)'
)
    
import_parser = subparsers.add_parser('import', help='Импорт заказов из XML')
import_parser.add_argument(
    '--file',
    required=True,
    help='Путь к файлу для импорта (.xml)'
)
    
args = parser.parse_args()
    
if not args.command:
    parser.print_help()
    return
    
db = Database()
    
try:
    if args.command == 'report':
        cmd_report(db, args)
    elif args.command == 'export':
        cmd_export(db, args)
    elif args.command == 'import':
        cmd_import(db, args)
finally:
    db.close()
