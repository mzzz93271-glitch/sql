import sys
import psycopg2
from psycopg2.extras import DictCursor
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QTabWidget, QTableWidget, QTableWidgetItem, 
                             QPushButton, QMessageBox, QDialog, QFormLayout, 
                             QLineEdit, QDialogButtonBox, QComboBox)
from PyQt6.QtCore import Qt
import matplotlib.pyplot as plt

# 1. КЛАСС ДЛЯ РАБОТЫ С БАЗОЙ 
class DBManager:
    def __init__(self):
        try:
            self.conn = psycopg2.connect(
                host="127.0.0.1", user="postgres", password="5432",
                port="5432", dbname="магазин"
            )
        except Exception as e:
            QMessageBox.critical(None, "Ошибка БД", f"Не удалось подключиться:\n{e}")
            sys.exit(1)

    def execute_query(self, query, params=None, fetch=False):
        with self.conn.cursor(cursor_factory=DictCursor) as cur:
            try:
                cur.execute(query, params)
                if fetch:
                    return cur.fetchall()
                self.conn.commit()
                return True
            except psycopg2.errors.ForeignKeyViolation:
                self.conn.rollback()
                QMessageBox.warning(None, "Ошибка", "Нельзя удалить запись, она используется в других таблицах.")
                return False
            except Exception as e:
                self.conn.rollback()
                QMessageBox.critical(None, "Ошибка SQL", str(e))
                return False

# 2. ДИАЛОГОВЫЕ ОКНА

class ProductDialog(QDialog):
    def __init__(self, parent=None, data=None):
        super().__init__(parent)
        self.setWindowTitle("Товар")
        layout = QFormLayout(self)
        self.name_input = QLineEdit()
        self.price_input = QLineEdit()
        self.qty_input = QLineEdit()
        layout.addRow("Название:", self.name_input)
        layout.addRow("Цена:", self.price_input)
        layout.addRow("Количество:", self.qty_input)
        if data:
            self.name_input.setText(data['name'])
            self.price_input.setText(str(data['price']))
            self.qty_input.setText(str(data['quantity']))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

class ClientDialog(QDialog):
    def __init__(self, parent=None, data=None):
        super().__init__(parent)
        self.setWindowTitle("Клиент")
        layout = QFormLayout(self)
        self.name_input = QLineEdit()
        self.mail_input = QLineEdit()
        self.phone_input = QLineEdit()
        layout.addRow("Имя:", self.name_input)
        layout.addRow("Email:", self.mail_input)
        layout.addRow("Телефон:", self.phone_input)
        if data:
            self.name_input.setText(data['name'])
            self.mail_input.setText(data['mail'])
            self.phone_input.setText(data['phone'])
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

class WorkerDialog(QDialog):
    def __init__(self, parent=None, data=None):
        super().__init__(parent)
        self.setWindowTitle("Работник")
        layout = QFormLayout(self)
        self.name_input = QLineEdit()
        self.mail_input = QLineEdit()
        self.schedule_input = QLineEdit()
        layout.addRow("Имя:", self.name_input)
        layout.addRow("Email:", self.mail_input)
        layout.addRow("График:", self.schedule_input)
        if data:
            self.name_input.setText(data['name'])
            self.mail_input.setText(data['mail'])
            self.schedule_input.setText(data['work_days'])
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

# 3. ВКЛАДКИ
class ProductsTab(QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db
        layout = QVBoxLayout(self)
        
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "Название", "Цена", "Кол-во"])
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("Добавить")
        self.btn_edit = QPushButton("Изменить")
        self.btn_delete = QPushButton("Удалить")
        self.btn_refresh = QPushButton("Обновить")
        self.btn_chart = QPushButton("📊 Построить график продаж") # НОВАЯ КНОПКА
        
        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addWidget(self.btn_chart)
        layout.addLayout(btn_layout)

        self.btn_add.clicked.connect(self.add_item)
        self.btn_edit.clicked.connect(self.edit_item)
        self.btn_delete.clicked.connect(self.delete_item)
        self.btn_refresh.clicked.connect(self.load_data)
        self.btn_chart.clicked.connect(self.show_chart) # Привязка графика
        self.load_data()

    def load_data(self):
        self.table.setRowCount(0)
        data = self.db.execute_query("SELECT * FROM products ORDER BY id", fetch=True)
        if data:
            for row_idx, row_data in enumerate(data):
                self.table.insertRow(row_idx)
                self.table.setItem(row_idx, 0, QTableWidgetItem(str(row_data['id'])))
                self.table.setItem(row_idx, 1, QTableWidgetItem(row_data['name']))
                self.table.setItem(row_idx, 2, QTableWidgetItem(str(row_data['price'])))
                self.table.setItem(row_idx, 3, QTableWidgetItem(str(row_data['quantity'])))

    def add_item(self):
        dialog = ProductDialog(self)
        if dialog.exec():
            self.db.execute_query("INSERT INTO products (name, price, quantity) VALUES (%s, %s, %s)", 
                                  (dialog.name_input.text(), dialog.price_input.text(), dialog.qty_input.text()))
            self.load_data()

    def edit_item(self):
        row = self.table.currentRow()
        if row < 0: return
        prod_id = int(self.table.item(row, 0).text())
        data = {'name': self.table.item(row, 1).text(), 'price': self.table.item(row, 2).text(), 'quantity': self.table.item(row, 3).text()}
        dialog = ProductDialog(self, data)
        if dialog.exec():
            self.db.execute_query("UPDATE products SET name=%s, price=%s, quantity=%s WHERE id=%s", 
                                  (dialog.name_input.text(), dialog.price_input.text(), dialog.qty_input.text(), prod_id))
            self.load_data()

    def delete_item(self):
        row = self.table.currentRow()
        if row < 0: return
        prod_id = int(self.table.item(row, 0).text())
        if QMessageBox.question(self, 'Удаление', 'Удалить товар?') == QMessageBox.StandardButton.Yes:
            self.db.execute_query("DELETE FROM products WHERE id=%s", (prod_id,))
            self.load_data()

    def show_chart(self):
        # Запрос: берем название товара и сумму проданных штук
        query = """
            SELECT p.name, SUM(s.quantity_sold) as total_sold
            FROM shop s
            JOIN products p ON s.product_id = p.id
            GROUP BY p.name
            ORDER BY total_sold DESC
            LIMIT 5
        """
        data = self.db.execute_query(query, fetch=True)
        
        if not data:
            QMessageBox.information(self, "График", "Пока нет данных о продажах.")
            return

        names = [row['name'] for row in data]
        counts = [row['total_sold'] for row in data]

        # Строим график через matplotlib
        plt.figure(figsize=(8, 5))
        plt.bar(names, counts, color='skyblue')
        plt.title('Топ-5 самых продаваемых товаров')
        plt.xlabel('Товар')
        plt.ylabel('Продано (шт.)')
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        plt.show()


class ClientsTab(QWidget):
    
    def __init__(self, db):
        super().__init__()
        self.db = db
        layout = QVBoxLayout(self)
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "Имя", "Email", "Телефон"])
        layout.addWidget(self.table)
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("Добавить")
        self.btn_edit = QPushButton("Изменить")
        self.btn_delete = QPushButton("Удалить")
        self.btn_refresh = QPushButton("Обновить")
        btn_layout.addWidget(self.btn_add); btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_delete); btn_layout.addWidget(self.btn_refresh)
        layout.addLayout(btn_layout)
        self.btn_add.clicked.connect(self.add_item)
        self.btn_edit.clicked.connect(self.edit_item)
        self.btn_delete.clicked.connect(self.delete_item)
        self.btn_refresh.clicked.connect(self.load_data)
        self.load_data()

    def load_data(self):
        self.table.setRowCount(0)
        data = self.db.execute_query("SELECT * FROM client ORDER BY id", fetch=True)
        if data:
            for row_idx, row_data in enumerate(data):
                self.table.insertRow(row_idx)
                self.table.setItem(row_idx, 0, QTableWidgetItem(str(row_data['id'])))
                self.table.setItem(row_idx, 1, QTableWidgetItem(row_data['name']))
                self.table.setItem(row_idx, 2, QTableWidgetItem(row_data['mail']))
                self.table.setItem(row_idx, 3, QTableWidgetItem(row_data['phone']))

    def add_item(self):
        dialog = ClientDialog(self)
        if dialog.exec():
            self.db.execute_query("INSERT INTO client (name, mail, phone) VALUES (%s, %s, %s)", 
                                  (dialog.name_input.text(), dialog.mail_input.text(), dialog.phone_input.text()))
            self.load_data()

    def edit_item(self):
        row = self.table.currentRow()
        if row < 0: return
        client_id = int(self.table.item(row, 0).text())
        data = {'name': self.table.item(row, 1).text(), 'mail': self.table.item(row, 2).text(), 'phone': self.table.item(row, 3).text()}
        dialog = ClientDialog(self, data)
        if dialog.exec():
            self.db.execute_query("UPDATE client SET name=%s, mail=%s, phone=%s WHERE id=%s", 
                                  (dialog.name_input.text(), dialog.mail_input.text(), dialog.phone_input.text(), client_id))
            self.load_data()

    def delete_item(self):
        row = self.table.currentRow()
        if row < 0: return
        client_id = int(self.table.item(row, 0).text())
        if QMessageBox.question(self, 'Удаление', 'Удалить клиента?') == QMessageBox.StandardButton.Yes:
            self.db.execute_query("DELETE FROM client WHERE id=%s", (client_id,))
            self.load_data()


class WorkersTab(QWidget):
    # ... (код работников остается таким же, как в прошлом сообщении) ...
    def __init__(self, db):
        super().__init__()
        self.db = db
        layout = QVBoxLayout(self)
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "Имя", "Email", "График"])
        layout.addWidget(self.table)
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("Добавить")
        self.btn_edit = QPushButton("Изменить")
        self.btn_delete = QPushButton("Удалить")
        self.btn_refresh = QPushButton("Обновить")
        btn_layout.addWidget(self.btn_add); btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_delete); btn_layout.addWidget(self.btn_refresh)
        layout.addLayout(btn_layout)
        self.btn_add.clicked.connect(self.add_item)
        self.btn_edit.clicked.connect(self.edit_item)
        self.btn_delete.clicked.connect(self.delete_item)
        self.btn_refresh.clicked.connect(self.load_data)
        self.load_data()

    def load_data(self):
        self.table.setRowCount(0)
        data = self.db.execute_query("SELECT * FROM workers ORDER BY id", fetch=True)
        if data:
            for row_idx, row_data in enumerate(data):
                self.table.insertRow(row_idx)
                self.table.setItem(row_idx, 0, QTableWidgetItem(str(row_data['id'])))
                self.table.setItem(row_idx, 1, QTableWidgetItem(row_data['name']))
                self.table.setItem(row_idx, 2, QTableWidgetItem(row_data['mail']))
                self.table.setItem(row_idx, 3, QTableWidgetItem(row_data['work_days']))

    def add_item(self):
        dialog = WorkerDialog(self)
        if dialog.exec():
            self.db.execute_query("INSERT INTO workers (name, mail, work_days) VALUES (%s, %s, %s)", 
                                  (dialog.name_input.text(), dialog.mail_input.text(), dialog.schedule_input.text()))
            self.load_data()

    def edit_item(self):
        row = self.table.currentRow()
        if row < 0: return
        worker_id = int(self.table.item(row, 0).text())
        data = {'name': self.table.item(row, 1).text(), 'mail': self.table.item(row, 2).text(), 'work_days': self.table.item(row, 3).text()}
        dialog = WorkerDialog(self, data)
        if dialog.exec():
            self.db.execute_query("UPDATE workers SET name=%s, mail=%s, work_days=%s WHERE id=%s", 
                                  (dialog.name_input.text(), dialog.mail_input.text(), dialog.schedule_input.text(), worker_id))
            self.load_data()

    def delete_item(self):
        row = self.table.currentRow()
        if row < 0: return
        worker_id = int(self.table.item(row, 0).text())
        if QMessageBox.question(self, 'Удаление', 'Удалить работника?') == QMessageBox.StandardButton.Yes:
            self.db.execute_query("DELETE FROM workers WHERE id=%s", (worker_id,))
            self.load_data()

#4. НОВАЯ ВКЛАДКА: ПРОДАЖИ
class SalesTab(QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db
        layout = QVBoxLayout(self)

        # Форма оформления продажи
        form_layout = QFormLayout()
        self.client_combo = QComboBox()
        self.product_combo = QComboBox()
        self.worker_combo = QComboBox()
        self.qty_input = QLineEdit()
        
        form_layout.addRow("Клиент:", self.client_combo)
        form_layout.addRow("Товар:", self.product_combo)
        form_layout.addRow("Работник:", self.worker_combo)
        form_layout.addRow("Количество:", self.qty_input)
        layout.addLayout(form_layout)

        self.btn_sell = QPushButton("Оформить продажу")
        self.btn_sell.clicked.connect(self.make_sale)
        layout.addWidget(self.btn_sell)

        # Таблица истории продаж
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["ID", "Клиент", "Товар", "Кол-во", "Дата"])
        layout.addWidget(self.table)

        self.load_combos()
        self.load_history()

    def load_combos(self):
        """Загружаем списки клиентов, товаров и работников в выпадающие списки"""
        self.client_combo.clear()
        self.product_combo.clear()
        self.worker_combo.clear()

        clients = self.db.execute_query("SELECT id, name FROM client", fetch=True)
        for c in clients: self.client_combo.addItem(c['name'], c['id'])

        products = self.db.execute_query("SELECT id, name FROM products", fetch=True)
        for p in products: self.product_combo.addItem(p['name'], p['id'])

        workers = self.db.execute_query("SELECT id, name FROM workers", fetch=True)
        for w in workers: self.worker_combo.addItem(w['name'], w['id'])

    def load_history(self):
        self.table.setRowCount(0)
        # Читаем сразу из новой таблицы, без JOIN
        query = "SELECT * FROM sales_history ORDER BY id DESC"
        data = self.db.execute_query(query, fetch=True)
        if data:
            for row_idx, row in enumerate(data):
                self.table.insertRow(row_idx)
                self.table.setItem(row_idx, 0, QTableWidgetItem(str(row['id'])))
                self.table.setItem(row_idx, 1, QTableWidgetItem(row['client_name']))
                self.table.setItem(row_idx, 2, QTableWidgetItem(row['product_name']))
                self.table.setItem(row_idx, 3, QTableWidgetItem(str(row['quantity_sold'])))
                self.table.setItem(row_idx, 4, QTableWidgetItem(str(row['sale_date'])))

    def make_sale(self):
        client_id = self.client_combo.currentData()
        product_id = self.product_combo.currentData()
        worker_id = self.worker_combo.currentData()
        try:
            qty = int(self.qty_input.text())
        except ValueError:
            QMessageBox.warning(self, "Ошибка", "Введите целое число для количества.")
            return

        # 1. Проверяем, есть ли столько товара на складе
        check = self.db.execute_query("SELECT quantity FROM products WHERE id = %s", (product_id,), fetch=True)
        if check[0]['quantity'] < qty:
            QMessageBox.warning(self, "Ошибка", "На складе недостаточно товара!")
            return

        # 2. Записываем продажу в shop
        success = self.db.execute_query(
            "INSERT INTO shop (client_id, product_id, worker_id, quantity_sold) VALUES (%s, %s, %s, %s)",
            (client_id, product_id, worker_id, qty)
        )
        
        # 3. Если записалось, списываем товар со склада и пишем в историю
        if success:
            self.db.execute_query("UPDATE products SET quantity = quantity - %s WHERE id = %s", (qty, product_id))
            
          
            # Берем имена из выпадающих списков
            client_name = self.client_combo.currentText()
            product_name = self.product_combo.currentText()
            worker_name = self.worker_combo.currentText()
            
            # Считаем общую сумму (цена * количество)
            price_data = self.db.execute_query("SELECT price FROM products WHERE id = %s", (product_id,), fetch=True)
            price = price_data[0]['price']
            total = price * qty

            # Записываем в новую таблицу sales_history
            self.db.execute_query(
                "INSERT INTO sales_history (client_name, product_name, worker_name, quantity_sold, total_price) VALUES (%s, %s, %s, %s, %s)",
                (client_name, product_name, worker_name, qty, total)
            )
           
            
            QMessageBox.information(self, "Успех", "Продажа оформлена!")
            self.qty_input.clear()
            self.load_history()

#  5. ГЛАВНОЕ ОКНО 
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Управление магазином")
        self.resize(900, 700)
        
        # Темная тема (опционально)
        # self.setStyleSheet("background-color: #1e1e1e; color: white;")

        self.db = DBManager()
        self.tabs = QTabWidget()
        
        self.tabs.addTab(ProductsTab(self.db), "Товары")
        self.tabs.addTab(ClientsTab(self.db), "Клиенты")
        self.tabs.addTab(WorkersTab(self.db), "Работники")
        self.tabs.addTab(SalesTab(self.db), "🛒 Продажи") # Новая вкладка

        self.setCentralWidget(self.tabs)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())




























# # Блок обработки ошибок: если сервер выключен или пароль неверный, 
# # программа не упадет, а перейдет в блок except


#     # 2. Создание курсора (DictCursor позволяет обращаться к колонкам по имени, например news['title'])
#     cursor = conn.cursor(cursor_factory=DictCursor)
    
#     # 3. Получение данных от пользователя
#     title = input("введите заголовок:  ")
#     preview = input("введите анонс:  ")
    
#     # 4. Вставка новой записи в базу (через %s для защиты от SQL-инъекций)
#     sql1 = "INSERT INTO news(title, preview) VALUES(%s, %s)"
#     cursor.execute(sql1, (title, preview))
#     conn.commit() # Обязательно сохраняем изменения в базе!

#     # 5. Чтение всех записей из таблицы
#     cursor.execute("SELECT * FROM news")
#     result = cursor.fetchall()
    
#     # 6. Вывод типов данных (для отладки) и самих заголовков в консоль
#     print(type(result))
#     print(type(result[0]))
#     for news in result:
#         print(news['title'])

#     # 7. Закрытие соединения 
#     cursor.close()
#     conn.close()

# # Блок, который сработает ТОЛЬКО при ошибке (например, сервер недоступен)
# except Exception as e:
#     print(f"\nОшибка: сервер недоступен или произошел сбой.")
#     print(f"Детали: {e}") # Выводим техническую причину ошибки

