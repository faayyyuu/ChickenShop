import sys
import os
from datetime import datetime, date, timedelta
from fpdf import FPDF
import mysql.connector
from mysql.connector import Error
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QTableWidget, QTableWidgetItem, QLabel, QLineEdit, QTextEdit,
                             QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox, QMessageBox, QGroupBox,
                             QFormLayout, QHeaderView, QGridLayout, QSplitter, QListWidget, QDialog,
                             QDialogButtonBox, QCheckBox)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QIcon, QFont, QPalette, QColor, QPixmap

class MySQLDatabase:
    def __init__(self):
        self.host = "localhost"
        self.user = "root"
        self.port = 3306
        self.charset = "utf8mb4" 
        self.password = ""  # Set your MySQL password here
        self.database = "chicken_shop"
        self.init_database()
    
    def get_connection(self):
        """Create and return a database connection"""
        try:
            connection = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                charset=self.charset,
                database=self.database
            )
            return connection
        except Error as e:
            print(f"Error connecting to MySQL: {e}")
            raise
    
    def init_database(self):
        """Initialize database and tables if they don't exist"""
        try:
            # First connect without database to create it
            connection = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                charset=self.charset  
            )
            cursor = connection.cursor()
            
            # Create database with UTF-8 encoding
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.database} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            cursor.execute(f"USE {self.database}")
            
            # Create tables
            tables = [
                """
                CREATE TABLE IF NOT EXISTS customers (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    phone VARCHAR(20),
                    address TEXT,
                    type VARCHAR(50) DEFAULT 'Regular',
                    credit_balance DECIMAL(10,2) DEFAULT 0,
                    join_date DATE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS employees (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    phone VARCHAR(20),
                    address TEXT,
                    position VARCHAR(100),
                    salary DECIMAL(10,2),
                    join_date DATE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS products (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    price DECIMAL(10,2) NOT NULL,
                    unit VARCHAR(50),
                    category VARCHAR(100),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS sales (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    customer_id INT,
                    date DATETIME,
                    total_amount DECIMAL(10,2),
                    paid_amount DECIMAL(10,2),
                    due_amount DECIMAL(10,2),
                    payment_method VARCHAR(50),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE SET NULL
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS sale_items (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    sale_id INT NOT NULL,
                    product_name VARCHAR(255),
                    quantity DECIMAL(10,2),
                    price DECIMAL(10,2),
                    unit VARCHAR(50),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (sale_id) REFERENCES sales(id) ON DELETE CASCADE
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS expenses (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    date DATE,
                    type VARCHAR(100),
                    description TEXT,
                    amount DECIMAL(10,2),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS feed_purchases (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    date DATE,
                    supplier VARCHAR(255),
                    quantity DECIMAL(10,2),
                    price_per_unit DECIMAL(10,2),
                    total_amount DECIMAL(10,2),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS mortality_records (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    date DATE,
                    count INT,
                    reason TEXT,
                    loss_amount DECIMAL(10,2),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            ]
            
            for table_sql in tables:
                cursor.execute(table_sql)
            
            # Insert default products if table is empty
            cursor.execute("SELECT COUNT(*) FROM products")
            if cursor.fetchone()[0] == 0:
                default_products = [
                    ("Whole Chicken", 200.0, "kg", "Chicken"),
                    ("Chicken Legs", 250.0, "kg", "Chicken"),
                    ("Chicken Breast", 300.0, "kg", "Chicken"),
                    ("Chicken Wings", 180.0, "kg", "Chicken"),
                    ("Eggs", 7.0, "piece", "Eggs")
                ]
                cursor.executemany(
                    "INSERT INTO products (name, price, unit, category) VALUES (%s, %s, %s, %s)",
                    default_products
                )
            
            connection.commit()
            cursor.close()
            connection.close()
            print("Database initialized successfully")
            
        except Error as e:
            print(f"Error initializing database: {e}")
            raise

class ChickenShopManagement:
    def __init__(self):
        self.db = MySQLDatabase()
        self.reports_dir = "reports"
        self.invoices_dir = "invoices"
        self.templates_dir = "templates"
        
        # Create directories if they don't exist
        for directory in [self.reports_dir, self.invoices_dir, self.templates_dir]:
            os.makedirs(directory, exist_ok=True)
    
    # Product Management
    def add_product(self, name, price, unit, category):
        connection = self.db.get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO products (name, price, unit, category) VALUES (%s, %s, %s, %s)",
            (name, price, unit, category)
        )
        connection.commit()
        product_id = cursor.lastrowid
        cursor.close()
        connection.close()
        return product_id
    
    def update_product(self, product_id, name, price, unit, category):
        connection = self.db.get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE products SET name = %s, price = %s, unit = %s, category = %s WHERE id = %s",
            (name, price, unit, category, product_id)
        )
        connection.commit()
        cursor.close()
        connection.close()
        return True
    
    def delete_product(self, product_id):
        connection = self.db.get_connection()
        cursor = connection.cursor()
        cursor.execute("DELETE FROM products WHERE id = %s", (product_id,))
        connection.commit()
        cursor.close()
        connection.close()
        return True
    
    def get_products(self):
        connection = self.db.get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products ORDER BY name")
        products = cursor.fetchall()
        cursor.close()
        connection.close()
        return products
    
    def get_product(self, product_id):
        connection = self.db.get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
        product = cursor.fetchone()
        cursor.close()
        connection.close()
        return product
    
    # Customer Management
    def add_customer(self, name, phone, address, customer_type="Regular"):
        connection = self.db.get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO customers (name, phone, address, type, join_date) VALUES (%s, %s, %s, %s, %s)",
            (name, phone, address, customer_type, date.today().strftime("%Y-%m-%d"))
        )
        connection.commit()
        customer_id = cursor.lastrowid
        cursor.close()
        connection.close()
        return customer_id
    
    def get_customers(self):
        connection = self.db.get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM customers ORDER BY name")
        customers = cursor.fetchall()
        cursor.close()
        connection.close()
        return customers
    
    def get_customer(self, customer_id):
        connection = self.db.get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM customers WHERE id = %s", (customer_id,))
        customer = cursor.fetchone()
        cursor.close()
        connection.close()
        return customer
    
    def update_customer_credit(self, customer_id, amount):
        connection = self.db.get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE customers SET credit_balance = credit_balance + %s WHERE id = %s",
            (amount, customer_id)
        )
        connection.commit()
        cursor.close()
        connection.close()
        return True
    
    def add_credit_payment(self, customer_id, amount, payment_date):
        customer = self.get_customer(customer_id)
        if customer and customer['credit_balance'] >= amount:
            self.update_customer_credit(customer_id, -amount)
            self.add_expense("Credit Payment", f"Credit payment from {customer['name']}", -amount, payment_date)
            return True
        return False
    
    # Sales Management
    def add_sale(self, customer_id, items, total_amount, paid_amount, payment_method="Cash"):
        connection = self.db.get_connection()
        cursor = connection.cursor()
        
        try:
            # Add sale
            due_amount = total_amount - paid_amount
            cursor.execute(
                "INSERT INTO sales (customer_id, date, total_amount, paid_amount, due_amount, payment_method) VALUES (%s, %s, %s, %s, %s, %s)",
                (customer_id if customer_id != 0 else None, datetime.now(), total_amount, paid_amount, due_amount, payment_method)
            )
            sale_id = cursor.lastrowid
            
            # Add sale items with safe string encoding
            for item in items:
                product_name = self.safe_string(item['name'])
                unit = self.safe_string(item.get('unit', ''))
                
                cursor.execute(
                    "INSERT INTO sale_items (sale_id, product_name, quantity, price, unit) VALUES (%s, %s, %s, %s, %s)",
                    (sale_id, product_name, item['quantity'], item['price'], unit)
                )
            
            # Update customer credit if any due amount
            if due_amount > 0 and customer_id != 0:
                self.update_customer_credit(customer_id, due_amount)
            
            connection.commit()
            print(f"Sale recorded successfully with ID: {sale_id}")  # Debug print
            
            # Generate invoice AFTER successful commit
            try:
                invoice_path = self.generate_invoice(sale_id, customer_id, items, total_amount, paid_amount, due_amount, payment_method)
                print(f"Invoice generated at: {invoice_path}")  # Debug print
            except Exception as invoice_error:
                print(f"Warning: Invoice generation failed but sale was recorded: {invoice_error}")
                # Don't raise the error - sale should still be recorded even if invoice fails
            
            return sale_id
            
        except Error as e:
            connection.rollback()
            error_msg = f"Error adding sale: {e}"
            print(error_msg)
            raise Exception(error_msg)
        finally:
            cursor.close()
            connection.close()



    def add_sale(self, customer_id, items, total_amount, paid_amount, payment_method="Cash"):
        connection = self.db.get_connection()
        cursor = connection.cursor()
        
        try:
            # Add sale
            due_amount = total_amount - paid_amount
            cursor.execute(
                "INSERT INTO sales (customer_id, date, total_amount, paid_amount, due_amount, payment_method) VALUES (%s, %s, %s, %s, %s, %s)",
                (customer_id if customer_id != 0 else None, datetime.now(), total_amount, paid_amount, due_amount, payment_method)
            )
            sale_id = cursor.lastrowid
            
           # Add sale items
           # Add sale items - encode product names to handle special characters
            for item in items:
                # Ensure product name is properly encoded
                product_name = item['name'].encode('utf-8').decode('utf-8') if item['name'] else item['name']
                unit = item.get('unit', '').encode('utf-8').decode('utf-8') if item.get('unit') else item.get('unit', '')
                
                cursor.execute(
                    "INSERT INTO sale_items (sale_id, product_name, quantity, price, unit) VALUES (%s, %s, %s, %s, %s)",
                    (sale_id, product_name, item['quantity'], item['price'], unit)
                )
            
            # Update customer credit if any due amount
            if due_amount > 0 and customer_id != 0:
                self.update_customer_credit(customer_id, due_amount)
            
            connection.commit()
            
            # Generate invoice
            self.generate_invoice(sale_id, customer_id, items, total_amount, paid_amount, due_amount, payment_method)
            
            return sale_id
            
        except Error as e:
            connection.rollback()
            print(f"Error adding sale: {e}")
            raise
        finally:
            cursor.close()
            connection.close()
    
    def get_sales(self, limit=10):
        connection = self.db.get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute('''
            SELECT s.*, c.name as customer_name 
            FROM sales s 
            LEFT JOIN customers c ON s.customer_id = c.id 
            ORDER BY s.date DESC 
            LIMIT %s
        ''', (limit,))
        sales = cursor.fetchall()
        cursor.close()
        connection.close()
        return sales
    
    # Invoice Generation
    def generate_invoice(self, sale_id, customer_id, items, total_amount, paid_amount, due_amount, payment_method):
        customer = self.get_customer(customer_id) if customer_id else None
        
        pdf = FPDF()
        pdf.add_page()
        
        # Add title
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(0, 10, "CHICKEN SHOP INVOICE", 0, 1, 'C')
        pdf.ln(10)
        
        # Add shop details
        pdf.set_font("Arial", '', 12)
        pdf.cell(0, 10, "Shop Name: Fresh Chicken Shop", 0, 1)
        pdf.cell(0, 10, "Address: 123 Main Street, City", 0, 1)
        pdf.cell(0, 10, "Phone: +1234567890", 0, 1)
        pdf.ln(5)
        
        # Add invoice details
        pdf.cell(0, 10, f"Invoice #: {sale_id}", 0, 1)
        pdf.cell(0, 10, f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 0, 1)
        pdf.ln(5)
        
        # Add customer details
        if customer:
            pdf.cell(0, 10, f"Customer: {customer['name']}", 0, 1)
            pdf.cell(0, 10, f"Phone: {customer['phone']}", 0, 1)
            pdf.cell(0, 10, f"Address: {customer['address']}", 0, 1)
        pdf.ln(5)
        
        # Add items table
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(100, 10, "Item", 1, 0, 'C')
        pdf.cell(45, 10, "Quantity", 1, 0, 'C')
        pdf.cell(45, 10, "Price", 1, 1, 'C')
        
        pdf.set_font("Arial", '', 12)
        for item in items:
            pdf.cell(100, 10, item['name'], 1, 0)
            pdf.cell(45, 10, f"{item['quantity']} {item.get('unit', '')}", 1, 0, 'C')
            pdf.cell(45, 10, "₹{:.2f}".format(item['price']), 1, 1, 'R')
        
        pdf.ln(5)
        
        # Add totals
        pdf.cell(145, 10, "Total Amount:", 0, 0, 'R')
        pdf.cell(45, 10, "₹{:.2f}".format(total_amount), 0, 1, 'R')
        
        pdf.cell(145, 10, "Paid Amount:", 0, 0, 'R')
        pdf.cell(45, 10, "₹{:.2f}".format(paid_amount), 0, 1, 'R')
        
        pdf.cell(145, 10, "Due Amount:", 0, 0, 'R')
        pdf.cell(45, 10, "₹{:.2f}".format(due_amount), 0, 1, 'R')
        
        pdf.cell(145, 10, "Payment Method:", 0, 0, 'R')
        pdf.cell(45, 10, payment_method, 0, 1, 'R')
        
        # Save the invoice
        invoice_path = os.path.join(self.invoices_dir, f"invoice_{sale_id}.pdf")
        pdf.output(invoice_path)
        
        return invoice_path
    
    # Employee Management
    def add_employee(self, name, phone, address, position, salary):
        connection = self.db.get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO employees (name, phone, address, position, salary, join_date) VALUES (%s, %s, %s, %s, %s, %s)",
            (name, phone, address, position, salary, date.today().strftime("%Y-%m-%d"))
        )
        connection.commit()
        employee_id = cursor.lastrowid
        cursor.close()
        connection.close()
        return employee_id
    
    def get_employees(self):
        connection = self.db.get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM employees ORDER BY name")
        employees = cursor.fetchall()
        cursor.close()
        connection.close()
        return employees
    
    # Feed Purchase Tracking
    def add_feed_purchase(self, supplier, quantity, price_per_unit, total_amount, purchase_date):
        connection = self.db.get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO feed_purchases (date, supplier, quantity, price_per_unit, total_amount) VALUES (%s, %s, %s, %s, %s)",
            (purchase_date, supplier, quantity, price_per_unit, total_amount)
        )
        connection.commit()
        purchase_id = cursor.lastrowid
        cursor.close()
        connection.close()
        
        # Add to expenses
        self.add_expense("Feed Purchase", f"Feed purchase from {supplier}", total_amount, purchase_date)
        
        return purchase_id
    
    def get_feed_purchases(self):
        connection = self.db.get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM feed_purchases ORDER BY date DESC")
        purchases = cursor.fetchall()
        cursor.close()
        connection.close()
        return purchases
    
    # Mortality Tracking
    def add_mortality_record(self, record_date, count, reason, loss_amount):
        connection = self.db.get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO mortality_records (date, count, reason, loss_amount) VALUES (%s, %s, %s, %s)",
            (record_date, count, reason, loss_amount)
        )
        connection.commit()
        record_id = cursor.lastrowid
        cursor.close()
        connection.close()
        
        # Add to expenses if loss amount is specified
        if loss_amount > 0:
            self.add_expense("Mortality Loss", f"Mortality: {reason}", loss_amount, record_date)
            
        return record_id
    
    def get_mortality_records(self):
        connection = self.db.get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM mortality_records ORDER BY date DESC")
        records = cursor.fetchall()
        cursor.close()
        connection.close()
        return records
    
    # Miscellaneous Expenses
    def add_expense(self, expense_type, description, amount, expense_date):
        connection = self.db.get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO expenses (date, type, description, amount) VALUES (%s, %s, %s, %s)",
            (expense_date, expense_type, description, amount)
        )
        connection.commit()
        expense_id = cursor.lastrowid
        cursor.close()
        connection.close()
        return expense_id
    
    def get_expenses(self):
        connection = self.db.get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM expenses ORDER BY date DESC")
        expenses = cursor.fetchall()
        cursor.close()
        connection.close()
        return expenses
    
    # Reports
    def generate_daily_report(self, report_date):
        connection = self.db.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Get daily sales
        cursor.execute("SELECT * FROM sales WHERE DATE(date) = %s", (report_date,))
        daily_sales = cursor.fetchall()
        
        # Get daily expenses
        cursor.execute("SELECT * FROM expenses WHERE date = %s", (report_date,))
        daily_expenses = cursor.fetchall()
        
        cursor.close()
        connection.close()
        
        total_sales = sum(sale['total_amount'] for sale in daily_sales)
        total_cash = sum(sale['paid_amount'] for sale in daily_sales if sale['payment_method'] == 'Cash')
        total_credit = sum(sale['due_amount'] for sale in daily_sales)
        total_expenses = sum(expense['amount'] for expense in daily_expenses)
        profit = total_sales - total_expenses
        
        report = {
            'date': report_date,
            'total_sales': total_sales,
            'total_cash': total_cash,
            'total_credit': total_credit,
            'total_expenses': total_expenses,
            'profit': profit,
            'sales_count': len(daily_sales),
            'expenses_count': len(daily_expenses)
        }
        
        return report
    
    def generate_monthly_report(self, year, month):
        connection = self.db.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Get monthly sales
        cursor.execute("SELECT * FROM sales WHERE YEAR(date) = %s AND MONTH(date) = %s", (year, month))
        monthly_sales = cursor.fetchall()
        
        # Get monthly expenses
        cursor.execute("SELECT * FROM expenses WHERE YEAR(date) = %s AND MONTH(date) = %s", (year, month))
        monthly_expenses = cursor.fetchall()
        
        cursor.close()
        connection.close()
        
        total_sales = sum(sale['total_amount'] for sale in monthly_sales)
        total_cash = sum(sale['paid_amount'] for sale in monthly_sales if sale['payment_method'] == 'Cash')
        total_credit = sum(sale['due_amount'] for sale in monthly_sales)
        total_expenses = sum(expense['amount'] for expense in monthly_expenses)
        profit = total_sales - total_expenses
        
        report = {
            'year': year,
            'month': month,
            'total_sales': total_sales,
            'total_cash': total_cash,
            'total_credit': total_credit,
            'total_expenses': total_expenses,
            'profit': profit,
            'sales_count': len(monthly_sales),
            'expenses_count': len(monthly_expenses)
        }
        
        return report
    
    # Dashboard Summary
    def get_dashboard_summary(self):
        today = date.today().strftime("%Y-%m-%d")
        
        # Today's sales
        daily_report = self.generate_daily_report(today)
        
        # Total customers
        customers = self.get_customers()
        total_customers = len(customers)
        
        # Total employees
        employees = self.get_employees()
        total_employees = len(employees)
        
        # Total credit due
        total_credit_due = sum(customer['credit_balance'] for customer in customers)
        
        # This month's report
        current_date = datetime.now()
        monthly_report = self.generate_monthly_report(current_date.year, current_date.month)
        
        summary = {
            'today_sales': daily_report['total_sales'],
            'today_expenses': daily_report['total_expenses'],
            'today_profit': daily_report['profit'],
            'total_customers': total_customers,
            'total_employees': total_employees,
            'total_credit_due': total_credit_due,
            'month_sales': monthly_report['total_sales'],
            'month_expenses': monthly_report['total_expenses'],
            'month_profit': monthly_report['profit']
        }
        
        return summary

# The rest of your UI classes (CreditPaymentDialog, DashboardTab, SalesTab, etc.) remain the same
# They will automatically work with the MySQL backend since the method signatures are the same

class CreditPaymentDialog(QDialog):
    def __init__(self, manager, customer_id, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.customer_id = customer_id
        self.customer = manager.get_customer(customer_id)
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle(f"Credit Payment - {self.customer['name']}")
        self.setModal(True)
        layout = QVBoxLayout()
        
        # Customer info
        info_layout = QFormLayout()
        self.balance_label = QLabel("₹{:.2f}".format(self.customer['credit_balance']))
        info_layout.addRow("Current Balance:", self.balance_label)
        
        self.amount_input = QDoubleSpinBox()
        self.amount_input.setMaximum(self.customer['credit_balance'])
        self.amount_input.setValue(self.customer['credit_balance'])
        self.amount_input.setPrefix("₹")
        info_layout.addRow("Payment Amount:", self.amount_input)
        
        self.date_input = QDateEdit()
        self.date_input.setDate(QDate.currentDate())
        self.date_input.setCalendarPopup(True)
        info_layout.addRow("Payment Date:", self.date_input)
        
        layout.addLayout(info_layout)
        
        # Buttons
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
    
    def accept(self):
        amount = self.amount_input.value()
        date = self.date_input.date().toString("yyyy-MM-dd")
        
        if amount <= 0:
            QMessageBox.warning(self, "Error", "Payment amount must be greater than zero.")
            return
        
        if self.manager.add_credit_payment(self.customer_id, amount, date):
            QMessageBox.information(self, "Success", "Payment recorded successfully.")
            super().accept()
        else:
            QMessageBox.warning(self, "Error", "Failed to record payment.")




class DashboardTab(QWidget):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("Dashboard Summary")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        layout.addWidget(title)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh Dashboard")
        refresh_btn.clicked.connect(self.refresh_data)
        layout.addWidget(refresh_btn)
        
        # Dashboard cards
        grid = QGridLayout()
        
        self.cards = {}
        card_data = [
            ("Today's Sales", "today_sales", 0, 0),
            ("Today's Expenses", "today_expenses", 0, 1),
            ("Today's Profit", "today_profit", 0, 2),
            ("Total Customers", "total_customers", 1, 0),
            ("Total Employees", "total_employees", 1, 1),
            ("Total Credit Due", "total_credit_due", 1, 2),
            ("Month's Sales", "month_sales", 2, 0),
            ("Month's Expenses", "month_expenses", 2, 1),
            ("Month's Profit", "month_profit", 2, 2),
        ]
        
        for label, key, row, col in card_data:
            card = QGroupBox(label)
            card_layout = QVBoxLayout()
            value_label = QLabel("0")
            value_label.setFont(QFont("Arial", 20, QFont.Bold))
            card_layout.addWidget(value_label)
            card.setLayout(card_layout)
            grid.addWidget(card, row, col)
            self.cards[key] = value_label
        
        layout.addLayout(grid)
        self.setLayout(layout)
        
        # Initial data load
        self.refresh_data()
    
    def refresh_data(self):
        try:
            summary = self.manager.get_dashboard_summary()
            for key, value in summary.items():
                if key in ["today_sales", "today_expenses", "today_profit", "total_credit_due", 
                          "month_sales", "month_expenses", "month_profit"]:
                    self.cards[key].setText("₹{:.2f}".format(value))
                else:
                    self.cards[key].setText(str(value))
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load dashboard data: {str(e)}")

class CustomersTab(QWidget):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.initUI()
        
    def initUI(self):
        layout = QHBoxLayout()
        
        # Left side - form
        form_widget = QWidget()
        form_layout = QVBoxLayout()
        
        # Title
        title = QLabel("Add New Customer")
        title.setFont(QFont("Arial", 14, QFont.Bold))
        form_layout.addWidget(title)
        
        # Customer form
        customer_form = QFormLayout()
        
        self.name_input = QLineEdit()
        customer_form.addRow("Name:", self.name_input)
        
        self.phone_input = QLineEdit()
        customer_form.addRow("Phone:", self.phone_input)
        
        self.address_input = QTextEdit()
        self.address_input.setMaximumHeight(80)
        customer_form.addRow("Address:", self.address_input)
        
        self.type_combo = QComboBox()
        self.type_combo.addItems(["Regular", "Fixed"])
        customer_form.addRow("Type:", self.type_combo)
        
        form_layout.addLayout(customer_form)
        
        # Submit button
        submit_btn = QPushButton("Add Customer")
        submit_btn.clicked.connect(self.add_customer)
        form_layout.addWidget(submit_btn)
        
        form_widget.setLayout(form_layout)
        layout.addWidget(form_widget, 1)
        
        # Right side - customer list
        list_widget = QWidget()
        list_layout = QVBoxLayout()        
        list_title = QLabel("Customers")
        list_title.setFont(QFont("Arial", 14, QFont.Bold))
        list_layout.addWidget(list_title)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh Customers")
        refresh_btn.clicked.connect(self.refresh_customers)
        list_layout.addWidget(refresh_btn)
        
        # Customer table
        self.customers_table = QTableWidget()
        self.customers_table.setColumnCount(6)
        self.customers_table.setHorizontalHeaderLabels(["ID", "Name", "Phone", "Type", "Credit Balance", "Actions"])
        self.customers_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        list_layout.addWidget(self.customers_table)
        
        list_widget.setLayout(list_layout)
        layout.addWidget(list_widget, 2)
        
        self.setLayout(layout)
        
        self.refresh_customers()
    
    def add_customer(self):
        name = self.name_input.text()
        phone = self.phone_input.text()
        address = self.address_input.toPlainText()
        customer_type = self.type_combo.currentText()
        
        if not name:
            QMessageBox.warning(self, "Warning", "Please enter a customer name.")
            return
        
        try:
            customer_id = self.manager.add_customer(name, phone, address, customer_type)
            QMessageBox.information(self, "Success", f"Customer added successfully! ID: {customer_id}")
            
            # Clear form
            self.name_input.clear()
            self.phone_input.clear()
            self.address_input.clear()
            
            self.refresh_customers()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to add customer: {str(e)}")
    
    def refresh_customers(self):
        try:
            self.customers_table.setRowCount(0)
            customers = self.manager.get_customers()
            
            for customer in customers:
                row = self.customers_table.rowCount()
                self.customers_table.insertRow(row)
                
                self.customers_table.setItem(row, 0, QTableWidgetItem(str(customer['id'])))
                self.customers_table.setItem(row, 1, QTableWidgetItem(customer['name']))
                self.customers_table.setItem(row, 2, QTableWidgetItem(customer['phone']))
                self.customers_table.setItem(row, 3, QTableWidgetItem(customer['type']))
                self.customers_table.setItem(row, 4, QTableWidgetItem("₹{:.2f}".format(customer['credit_balance'])))
                
                # Add payment button
                payment_btn = QPushButton("Receive Payment")
                payment_btn.clicked.connect(lambda checked, cid=customer['id']: self.receive_payment(cid))
                self.customers_table.setCellWidget(row, 5, payment_btn)
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load customers: {str(e)}")
    
    def receive_payment(self, customer_id):
        dialog = CreditPaymentDialog(self.manager, customer_id, self)
        if dialog.exec_():
            self.refresh_customers()

class EmployeesTab(QWidget):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.initUI()
        
    def initUI(self):
        layout = QHBoxLayout()
        
        # Left side - form
        form_widget = QWidget()
        form_layout = QVBoxLayout()
        
        # Title
        title = QLabel("Add New Employee")
        title.setFont(QFont("Arial", 14, QFont.Bold))
        form_layout.addWidget(title)
        
        # Employee form
        employee_form = QFormLayout()
        
        self.name_input = QLineEdit()
        employee_form.addRow("Name:", self.name_input)
        
        self.phone_input = QLineEdit()
        employee_form.addRow("Phone:", self.phone_input)
        
        self.address_input = QTextEdit()
        self.address_input.setMaximumHeight(80)
        employee_form.addRow("Address:", self.address_input)
        
        self.position_input = QLineEdit()
        employee_form.addRow("Position:", self.position_input)
        
        self.salary_input = QDoubleSpinBox()
        self.salary_input.setMaximum(100000)
        self.salary_input.setValue(0)
        self.salary_input.setPrefix("₹")
        employee_form.addRow("Salary:", self.salary_input)
        
        form_layout.addLayout(employee_form)
        
        # Submit button
        submit_btn = QPushButton("Add Employee")
        submit_btn.clicked.connect(self.add_employee)
        form_layout.addWidget(submit_btn)
        
        form_widget.setLayout(form_layout)
        layout.addWidget(form_widget, 1)
        
        # Right side - employee list
        list_widget = QWidget()
        list_layout = QVBoxLayout()
        
        list_title = QLabel("Employees")
        list_title.setFont(QFont("Arial", 14, QFont.Bold))
        list_layout.addWidget(list_title)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh Employees")
        refresh_btn.clicked.connect(self.refresh_employees)
        list_layout.addWidget(refresh_btn)
        
        self.employees_table = QTableWidget()
        self.employees_table.setColumnCount(5)
        self.employees_table.setHorizontalHeaderLabels(["ID", "Name", "Phone", "Position", "Salary"])
        self.employees_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        list_layout.addWidget(self.employees_table)
        
        list_widget.setLayout(list_layout)
        layout.addWidget(list_widget, 2)
        
        self.setLayout(layout)
        
        self.refresh_employees()
    
    def add_employee(self):
        name = self.name_input.text()
        phone = self.phone_input.text()
        address = self.address_input.toPlainText()
        position = self.position_input.text()
        salary = self.salary_input.value()
        
        if not name or not position:
            QMessageBox.warning(self, "Warning", "Please enter employee name and position.")
            return
        
        try:
            employee_id = self.manager.add_employee(name, phone, address, position, salary)
            QMessageBox.information(self, "Success", f"Employee added successfully! ID: {employee_id}")
            
            # Clear form
            self.name_input.clear()
            self.phone_input.clear()
            self.address_input.clear()
            self.position_input.clear()
            self.salary_input.setValue(0)
            
            self.refresh_employees()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to add employee: {str(e)}")
    
    def refresh_employees(self):
        try:
            self.employees_table.setRowCount(0)
            employees = self.manager.get_employees()
            
            for employee in employees:
                row = self.employees_table.rowCount()
                self.employees_table.insertRow(row)
                
                self.employees_table.setItem(row, 0, QTableWidgetItem(str(employee['id'])))
                self.employees_table.setItem(row, 1, QTableWidgetItem(employee['name']))
                self.employees_table.setItem(row, 2, QTableWidgetItem(employee['phone']))
                self.employees_table.setItem(row, 3, QTableWidgetItem(employee['position']))
                self.employees_table.setItem(row, 4, QTableWidgetItem("₹{:.2f}".format(employee['salary'])))
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load employees: {str(e)}")

class FeedTab(QWidget):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.initUI()
        
    def initUI(self):
        layout = QHBoxLayout()
        
        # Left side - form
        form_widget = QWidget()
        form_layout = QVBoxLayout()
        
        # Title
        title = QLabel("Add Feed Purchase")
        title.setFont(QFont("Arial", 14, QFont.Bold))
        form_layout.addWidget(title)
        
        # Feed form
        feed_form = QFormLayout()
        
        self.supplier_input = QLineEdit()
        feed_form.addRow("Supplier:", self.supplier_input)
        
        self.quantity_input = QDoubleSpinBox()
        self.quantity_input.setMaximum(10000)
        self.quantity_input.setValue(0)
        feed_form.addRow("Quantity (kg):", self.quantity_input)
        
        self.price_input = QDoubleSpinBox()
        self.price_input.setMaximum(1000)
        self.price_input.setValue(0)
        self.price_input.setPrefix("₹")
        feed_form.addRow("Price per kg:", self.price_input)
        
        self.total_label = QLabel("₹0.00")
        feed_form.addRow("Total Amount:", self.total_label)
        
        self.date_input = QDateEdit()
        self.date_input.setDate(QDate.currentDate())
        self.date_input.setCalendarPopup(True)
        feed_form.addRow("Date:", self.date_input)
        
        form_layout.addLayout(feed_form)
        
        # Connect signals
        self.quantity_input.valueChanged.connect(self.update_total)
        self.price_input.valueChanged.connect(self.update_total)
        
        # Submit button
        submit_btn = QPushButton("Record Purchase")
        submit_btn.clicked.connect(self.record_purchase)
        form_layout.addWidget(submit_btn)
        
        form_widget.setLayout(form_layout)
        layout.addWidget(form_widget, 1)
        
        # Right side - feed purchases list
        list_widget = QWidget()
        list_layout = QVBoxLayout()
        
        list_title = QLabel("Feed Purchases")
        list_title.setFont(QFont("Arial", 14, QFont.Bold))
        list_layout.addWidget(list_title)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh Purchases")
        refresh_btn.clicked.connect(self.refresh_feed_purchases)
        list_layout.addWidget(refresh_btn)
        
        self.feed_table = QTableWidget()
        self.feed_table.setColumnCount(6)
        self.feed_table.setHorizontalHeaderLabels(["ID", "Date", "Supplier", "Quantity", "Price/kg", "Total"])
        self.feed_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        list_layout.addWidget(self.feed_table)
        
        list_widget.setLayout(list_layout)
        layout.addWidget(list_widget, 2)
        
        self.setLayout(layout)
        
        self.refresh_feed_purchases()
    
    def update_total(self):
        quantity = self.quantity_input.value()
        price = self.price_input.value()
        total = quantity * price
        self.total_label.setText("₹{:.2f}".format(total))
    
    def record_purchase(self):
        supplier = self.supplier_input.text()
        quantity = self.quantity_input.value()
        price_per_unit = self.price_input.value()
        total_amount = quantity * price_per_unit
        date = self.date_input.date().toString("yyyy-MM-dd")
        
        if not supplier or quantity <= 0 or price_per_unit <= 0:
            QMessageBox.warning(self, "Warning", "Please fill all fields with valid values.")
            return
        
        try:
            purchase_id = self.manager.add_feed_purchase(supplier, quantity, price_per_unit, total_amount, date)
            QMessageBox.information(self, "Success", f"Feed purchase recorded successfully! ID: {purchase_id}")
            
            # Clear form
            self.supplier_input.clear()
            self.quantity_input.setValue(0)
            self.price_input.setValue(0)
            
            self.refresh_feed_purchases()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to record purchase: {str(e)}")
    
    def refresh_feed_purchases(self):
        try:
            self.feed_table.setRowCount(0)
            purchases = self.manager.get_feed_purchases()
            
            for purchase in purchases:
                row = self.feed_table.rowCount()
                self.feed_table.insertRow(row)
                
                self.feed_table.setItem(row, 0, QTableWidgetItem(str(purchase['id'])))
                self.feed_table.setItem(row, 1, QTableWidgetItem(str(purchase['date'])))
                self.feed_table.setItem(row, 2, QTableWidgetItem(purchase['supplier']))
                self.feed_table.setItem(row, 3, QTableWidgetItem(str(purchase['quantity'])))
                self.feed_table.setItem(row, 4, QTableWidgetItem("₹{:.2f}".format(purchase['price_per_unit'])))
                self.feed_table.setItem(row, 5, QTableWidgetItem("₹{:.2f}".format(purchase['total_amount'])))
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load feed purchases: {str(e)}")

class MortalityTab(QWidget):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.initUI()
        
    def initUI(self):
        layout = QHBoxLayout()
        
        # Left side - form
        form_widget = QWidget()
        form_layout = QVBoxLayout()
        
        # Title
        title = QLabel("Add Mortality Record")
        title.setFont(QFont("Arial", 14, QFont.Bold))
        form_layout.addWidget(title)
        
        # Mortality form
        mortality_form = QFormLayout()
        
        self.count_input = QSpinBox()
        self.count_input.setMaximum(1000)
        self.count_input.setValue(0)
        mortality_form.addRow("Number of Chickens:", self.count_input)
        
        self.reason_input = QLineEdit()
        mortality_form.addRow("Reason:", self.reason_input)
        
        self.loss_input = QDoubleSpinBox()
        self.loss_input.setMaximum(100000)
        self.loss_input.setValue(0)
        self.loss_input.setPrefix("₹")
        mortality_form.addRow("Loss Amount:", self.loss_input)
        
        self.date_input = QDateEdit()
        self.date_input.setDate(QDate.currentDate())
        self.date_input.setCalendarPopup(True)
        mortality_form.addRow("Date:", self.date_input)
        
        form_layout.addLayout(mortality_form)
        
        # Submit button
        submit_btn = QPushButton("Record Mortality")
        submit_btn.clicked.connect(self.record_mortality)
        form_layout.addWidget(submit_btn)
        
        form_widget.setLayout(form_layout)
        layout.addWidget(form_widget, 1)
        
        # Right side - mortality records list
        list_widget = QWidget()
        list_layout = QVBoxLayout()
        
        list_title = QLabel("Mortality Records")
        list_title.setFont(QFont("Arial", 14, QFont.Bold))
        list_layout.addWidget(list_title)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh Records")
        refresh_btn.clicked.connect(self.refresh_mortality_records)
        list_layout.addWidget(refresh_btn)
        
        self.mortality_table = QTableWidget()
        self.mortality_table.setColumnCount(5)
        self.mortality_table.setHorizontalHeaderLabels(["ID", "Date", "Count", "Reason", "Loss Amount"])
        self.mortality_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        list_layout.addWidget(self.mortality_table)
        
        list_widget.setLayout(list_layout)
        layout.addWidget(list_widget, 2)
        
        self.setLayout(layout)
        
        self.refresh_mortality_records()
    
    def record_mortality(self):
        count = self.count_input.value()
        reason = self.reason_input.text()
        loss_amount = self.loss_input.value()
        date = self.date_input.date().toString("yyyy-MM-dd")
        
        if count <= 0:
            QMessageBox.warning(self, "Warning", "Please enter a valid number of chickens.")
            return
        
        try:
            record_id = self.manager.add_mortality_record(date, count, reason, loss_amount)
            QMessageBox.information(self, "Success", f"Mortality recorded successfully! ID: {record_id}")
            
            # Clear form
            self.count_input.setValue(0)
            self.reason_input.clear()
            self.loss_input.setValue(0)
            
            self.refresh_mortality_records()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to record mortality: {str(e)}")
    
    def refresh_mortality_records(self):
        try:
            self.mortality_table.setRowCount(0)
            records = self.manager.get_mortality_records()
            
            for record in records:
                row = self.mortality_table.rowCount()
                self.mortality_table.insertRow(row)
                
                self.mortality_table.setItem(row, 0, QTableWidgetItem(str(record['id'])))
                self.mortality_table.setItem(row, 1, QTableWidgetItem(str(record['date'])))
                self.mortality_table.setItem(row, 2, QTableWidgetItem(str(record['count'])))
                self.mortality_table.setItem(row, 3, QTableWidgetItem(record['reason']))
                self.mortality_table.setItem(row, 4, QTableWidgetItem("₹{:.2f}".format(record['loss_amount'])))
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load mortality records: {str(e)}")

class ExpensesTab(QWidget):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.initUI()
        
    def initUI(self):
        layout = QHBoxLayout()
        
        # Left side - form
        form_widget = QWidget()
        form_layout = QVBoxLayout()
        
        # Title
        title = QLabel("Add Expense")
        title.setFont(QFont("Arial", 14, QFont.Bold))
        form_layout.addWidget(title)
        
        # Expense form
        expense_form = QFormLayout()
        
        self.type_input = QComboBox()
        self.type_input.addItems(["Rent", "Utilities", "Salaries", "Maintenance", "Transport", "Other"])
        expense_form.addRow("Type:", self.type_input)
        
        self.description_input = QLineEdit()
        expense_form.addRow("Description:", self.description_input)
        
        self.amount_input = QDoubleSpinBox()
        self.amount_input.setMaximum(100000)
        self.amount_input.setValue(0)
        self.amount_input.setPrefix("₹")
        expense_form.addRow("Amount:", self.amount_input)
        
        self.date_input = QDateEdit()
        self.date_input.setDate(QDate.currentDate())
        self.date_input.setCalendarPopup(True)
        expense_form.addRow("Date:", self.date_input)
        
        form_layout.addLayout(expense_form)
        
        # Submit button
        submit_btn = QPushButton("Record Expense")
        submit_btn.clicked.connect(self.record_expense)
        form_layout.addWidget(submit_btn)
        
        form_widget.setLayout(form_layout)
        layout.addWidget(form_widget, 1)
        
        # Right side - expenses list
        list_widget = QWidget()
        list_layout = QVBoxLayout()
        
        list_title = QLabel("Expenses")
        list_title.setFont(QFont("Arial", 14, QFont.Bold))
        list_layout.addWidget(list_title)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh Expenses")
        refresh_btn.clicked.connect(self.refresh_expenses)
        list_layout.addWidget(refresh_btn)
        
        self.expenses_table = QTableWidget()
        self.expenses_table.setColumnCount(5)
        self.expenses_table.setHorizontalHeaderLabels(["ID", "Date", "Type", "Description", "Amount"])
        self.expenses_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        list_layout.addWidget(self.expenses_table)
        
        list_widget.setLayout(list_layout)
        layout.addWidget(list_widget, 2)
        
        self.setLayout(layout)
        
        self.refresh_expenses()
    
    def record_expense(self):
        expense_type = self.type_input.currentText()
        description = self.description_input.text()
        amount = self.amount_input.value()
        date = self.date_input.date().toString("yyyy-MM-dd")
        
        if amount <= 0:
            QMessageBox.warning(self, "Warning", "Please enter a valid amount.")
            return
        
        try:
            expense_id = self.manager.add_expense(expense_type, description, amount, date)
            QMessageBox.information(self, "Success", f"Expense recorded successfully! ID: {expense_id}")
            
            # Clear form
            self.description_input.clear()
            self.amount_input.setValue(0)
            
            self.refresh_expenses()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to record expense: {str(e)}")
    
    def refresh_expenses(self):
        try:
            self.expenses_table.setRowCount(0)
            expenses = self.manager.get_expenses()
            
            for expense in expenses:
                row = self.expenses_table.rowCount()
                self.expenses_table.insertRow(row)
                
                self.expenses_table.setItem(row, 0, QTableWidgetItem(str(expense['id'])))
                self.expenses_table.setItem(row, 1, QTableWidgetItem(str(expense['date'])))
                self.expenses_table.setItem(row, 2, QTableWidgetItem(expense['type']))
                self.expenses_table.setItem(row, 3, QTableWidgetItem(expense['description']))
                self.expenses_table.setItem(row, 4, QTableWidgetItem("₹{:.2f}".format(expense['amount'])))
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load expenses: {str(e)}")

class ReportsTab(QWidget):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("Reports")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        layout.addWidget(title)
        
        # Report type selection
        report_layout = QHBoxLayout()
        report_layout.addWidget(QLabel("Report Type:"))
        
        self.report_type = QComboBox()
        self.report_type.addItems(["Daily Report", "Monthly Report"])
        report_layout.addWidget(self.report_type)
        
        # Date selection
        report_layout.addWidget(QLabel("Date:"))
        self.date_input = QDateEdit()
        self.date_input.setDate(QDate.currentDate())
        self.date_input.setCalendarPopup(True)
        report_layout.addWidget(self.date_input)
        
        # Month and year selection (hidden by default)
        self.month_input = QComboBox()
        self.month_input.addItems(["January", "February", "March", "April", "May", "June", 
                                  "July", "August", "September", "October", "November", "December"])
        self.month_input.setCurrentIndex(datetime.now().month - 1)
        self.month_input.hide()
        report_layout.addWidget(self.month_input)
        
        self.year_input = QSpinBox()
        self.year_input.setRange(2000, 2100)
        self.year_input.setValue(datetime.now().year)
        self.year_input.hide()
        report_layout.addWidget(self.year_input)
        
        # Generate button
        generate_btn = QPushButton("Generate Report")
        generate_btn.clicked.connect(self.generate_report)
        report_layout.addWidget(generate_btn)
        
        layout.addLayout(report_layout)
        
        # Connect signal
        self.report_type.currentTextChanged.connect(self.on_report_type_changed)
        
        # Report display
        self.report_table = QTableWidget()
        self.report_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.report_table)
        
        self.setLayout(layout)
        
        # Set initial report type
        self.on_report_type_changed()
    
    def on_report_type_changed(self):
        if self.report_type.currentText() == "Daily Report":
            self.date_input.show()
            self.month_input.hide()
            self.year_input.hide()
        else:
            self.date_input.hide()
            self.month_input.show()
            self.year_input.show()
    
    def generate_report(self):
        try:
            if self.report_type.currentText() == "Daily Report":
                date = self.date_input.date().toString("yyyy-MM-dd")
                report = self.manager.generate_daily_report(date)
                
                self.report_table.setColumnCount(2)
                self.report_table.setHorizontalHeaderLabels(["Metric", "Value"])
                self.report_table.setRowCount(7)
                
                metrics = [
                    ("Date", report['date']),
                    ("Total Sales", "₹{:.2f}".format(report['total_sales'])),
                    ("Cash Sales", "₹{:.2f}".format(report['total_cash'])),
                    ("Credit Sales", "₹{:.2f}".format(report['total_credit'])),
                    ("Total Expenses", "₹{:.2f}".format(report['total_expenses'])),
                    ("Profit", "₹{:.2f}".format(report['profit'])),
                    ("Number of Sales", str(report['sales_count']))
                ]
                
                for row, (metric, value) in enumerate(metrics):
                    self.report_table.setItem(row, 0, QTableWidgetItem(metric))
                    self.report_table.setItem(row, 1, QTableWidgetItem(value))
                    
            else:  # Monthly Report
                month = self.month_input.currentIndex() + 1
                year = self.year_input.value()
                report = self.manager.generate_monthly_report(year, month)
                
                self.report_table.setColumnCount(2)
                self.report_table.setHorizontalHeaderLabels(["Metric", "Value"])
                self.report_table.setRowCount(8)
                
                metrics = [
                    ("Month", f"{self.month_input.currentText()} {year}"),
                    ("Total Sales", "₹{:.2f}".format(report['total_sales'])),
                    ("Cash Sales", "₹{:.2f}".format(report['total_cash'])),
                    ("Credit Sales", "₹{:.2f}".format(report['total_credit'])),
                    ("Total Expenses", "₹{:.2f}".format(report['total_expenses'])),
                    ("Profit", "₹{:.2f}".format(report['profit'])),
                    ("Number of Sales", str(report['sales_count'])),
                    ("Number of Expenses", str(report['expenses_count']))
                ]
                
                for row, (metric, value) in enumerate(metrics):
                    self.report_table.setItem(row, 0, QTableWidgetItem(metric))
                    self.report_table.setItem(row, 1, QTableWidgetItem(value))
                    
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate report: {str(e)}")




# Update the ProductsTab to include refresh functionality
class ProductsTab(QWidget):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.initUI()
        
    def initUI(self):
        layout = QHBoxLayout()
        
        # Left side - form
        form_widget = QWidget()
        form_layout = QVBoxLayout()
        
        # Title
        title = QLabel("Add New Product")
        title.setFont(QFont("Arial", 14, QFont.Bold))
        form_layout.addWidget(title)
        
        # Product form
        product_form = QFormLayout()
        
        self.name_input = QLineEdit()
        product_form.addRow("Name:", self.name_input)
        
        self.price_input = QDoubleSpinBox()
        self.price_input.setMaximum(10000)
        self.price_input.setValue(0)
        self.price_input.setPrefix("₹")
        product_form.addRow("Price:", self.price_input)
        
        self.unit_input = QLineEdit()
        self.unit_input.setText("kg")
        product_form.addRow("Unit:", self.unit_input)
        
        self.category_input = QComboBox()
        self.category_input.addItems(["Chicken", "Eggs", "Feed", "Other"])
        product_form.addRow("Category:", self.category_input)
        
        form_layout.addLayout(product_form)
        
        # Submit button
        submit_btn = QPushButton("Add Product")
        submit_btn.clicked.connect(self.add_product)
        form_layout.addWidget(submit_btn)
        
        form_widget.setLayout(form_layout)
        layout.addWidget(form_widget, 1)
        
        # Right side - product list
        list_widget = QWidget()
        list_layout = QVBoxLayout()
        
        list_title = QLabel("Products")
        list_title.setFont(QFont("Arial", 14, QFont.Bold))
        list_layout.addWidget(list_title)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh Products")
        refresh_btn.clicked.connect(self.refresh_products)
        list_layout.addWidget(refresh_btn)
        
        self.products_table = QTableWidget()
        self.products_table.setColumnCount(6)
        self.products_table.setHorizontalHeaderLabels(["ID", "Name", "Price", "Unit", "Category", "Actions"])
        self.products_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        list_layout.addWidget(self.products_table)
        
        list_widget.setLayout(list_layout)
        layout.addWidget(list_widget, 2)
        
        self.setLayout(layout)
        
        self.refresh_products()
    
    def add_product(self):
        name = self.name_input.text()
        price = self.price_input.value()
        unit = self.unit_input.text()
        category = self.category_input.currentText()
        
        if not name or price <= 0:
            QMessageBox.warning(self, "Warning", "Please enter a product name and valid price.")
            return
        
        try:
            product_id = self.manager.add_product(name, price, unit, category)
            QMessageBox.information(self, "Success", f"Product added successfully! ID: {product_id}")
            
            # Clear form
            self.name_input.clear()
            self.price_input.setValue(0)
            
            # Refresh product list
            self.refresh_products()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to add product: {str(e)}")
    
    def refresh_products(self):
        try:
            self.products_table.setRowCount(0)
            products = self.manager.get_products()
            
            for product in products:
                row = self.products_table.rowCount()
                self.products_table.insertRow(row)
                
                self.products_table.setItem(row, 0, QTableWidgetItem(str(product['id'])))
                self.products_table.setItem(row, 1, QTableWidgetItem(product['name']))
                self.products_table.setItem(row, 2, QTableWidgetItem("₹{:.2f}".format(product['price'])))
                self.products_table.setItem(row, 3, QTableWidgetItem(product['unit']))
                self.products_table.setItem(row, 4, QTableWidgetItem(product['category']))
                
                # Add edit and delete buttons
                btn_widget = QWidget()
                btn_layout = QHBoxLayout()
                btn_layout.setContentsMargins(0, 0, 0, 0)
                
                edit_btn = QPushButton("Edit")
                edit_btn.clicked.connect(lambda checked, pid=product['id']: self.edit_product(pid))
                btn_layout.addWidget(edit_btn)
                
                delete_btn = QPushButton("Delete")
                delete_btn.clicked.connect(lambda checked, pid=product['id']: self.delete_product(pid))
                btn_layout.addWidget(delete_btn)
                
                btn_widget.setLayout(btn_layout)
                self.products_table.setCellWidget(row, 5, btn_widget)
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load products: {str(e)}")
    
    def edit_product(self, product_id):
        product = self.manager.get_product(product_id)
        if not product:
            return
        
        dialog = ProductEditDialog(self.manager, product_id, self)
        if dialog.exec_():
            self.refresh_products()
    
    def delete_product(self, product_id):
        reply = QMessageBox.question(self, "Confirm Delete", 
                                   "Are you sure you want to delete this product?",
                                   QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                self.manager.delete_product(product_id)
                QMessageBox.information(self, "Success", "Product deleted successfully.")
                self.refresh_products()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to delete product: {str(e)}")

class ProductEditDialog(QDialog):
    def __init__(self, manager, product_id, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.product_id = product_id
        self.product = manager.get_product(product_id)
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle(f"Edit Product - {self.product['name']}")
        self.setModal(True)
        layout = QVBoxLayout()
        
        # Product form
        product_form = QFormLayout()
        
        self.name_input = QLineEdit(self.product['name'])
        product_form.addRow("Name:", self.name_input)
        
        self.price_input = QDoubleSpinBox()
        self.price_input.setMaximum(10000)
        self.price_input.setValue(float(self.product['price']))
        self.price_input.setPrefix("₹")
        product_form.addRow("Price:", self.price_input)
        
        self.unit_input = QLineEdit(self.product['unit'])
        product_form.addRow("Unit:", self.unit_input)
        
        self.category_input = QComboBox()
        self.category_input.addItems(["Chicken", "Eggs", "Feed", "Other"])
        self.category_input.setCurrentText(self.product['category'])
        product_form.addRow("Category:", self.category_input)
        
        layout.addLayout(product_form)
        
        # Buttons
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
    
    def accept(self):
        name = self.name_input.text()
        price = self.price_input.value()
        unit = self.unit_input.text()
        category = self.category_input.currentText()
        
        if not name or price <= 0:
            QMessageBox.warning(self, "Warning", "Please enter a product name and valid price.")
            return
        
        try:
            self.manager.update_product(self.product_id, name, price, unit, category)
            QMessageBox.information(self, "Success", "Product updated successfully.")
            super().accept()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to update product: {str(e)}")

# Update other tabs similarly with refresh buttons
# For example, update SalesTab to refresh customer and product lists

class SalesTab(QWidget):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager
        self.initUI()
        
    def initUI(self):
        layout = QHBoxLayout()
        
        # Left side - form
        form_widget = QWidget()
        form_layout = QVBoxLayout()
        
        # Title
        title = QLabel("Add New Sale")
        title.setFont(QFont("Arial", 14, QFont.Bold))
        form_layout.addWidget(title)
        
        # Refresh customers button
        refresh_customers_btn = QPushButton("Refresh Customers")
        refresh_customers_btn.clicked.connect(self.refresh_customers)
        form_layout.addWidget(refresh_customers_btn)
        
        # Customer selection
        form_layout.addWidget(QLabel("Customer:"))
        self.customer_combo = QComboBox()
        self.customer_combo.addItem("Walk-in Customer", 0)
        self.refresh_customers()
        form_layout.addWidget(self.customer_combo)
        
        # Items form
        form_layout.addWidget(QLabel("Items:"))
        self.items_table = QTableWidget()
        self.items_table.setColumnCount(4)
        self.items_table.setHorizontalHeaderLabels(["Product", "Quantity", "Unit Price", "Total"])
        self.items_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        form_layout.addWidget(self.items_table)
        
        # Add item button
        add_item_btn = QPushButton("Add Item")
        add_item_btn.clicked.connect(self.add_item_row)
        form_layout.addWidget(add_item_btn)
        
        # Payment details
        form_layout.addWidget(QLabel("Payment Details:"))
        
        payment_layout = QFormLayout()
        self.payment_method = QComboBox()
        self.payment_method.addItems(["Cash", "Card", "Mobile Payment"])
        self.payment_method.currentTextChanged.connect(self.on_payment_method_changed)
        payment_layout.addRow("Method:", self.payment_method)
        
        self.paid_amount = QDoubleSpinBox()
        self.paid_amount.setMaximum(100000)
        self.paid_amount.setValue(0)
        self.paid_amount.setPrefix("₹")
        self.paid_amount.valueChanged.connect(self.on_paid_amount_changed)
        payment_layout.addRow("Paid Amount:", self.paid_amount)
        
        self.due_amount_label = QLabel("₹0.00")
        payment_layout.addRow("Due Amount:", self.due_amount_label)
        
        form_layout.addLayout(payment_layout)
        
        # Total amount
        self.total_label = QLabel("Total: ₹0.00")
        form_layout.addWidget(self.total_label)
        
        # Submit button
        submit_btn = QPushButton("Record Sale")
        submit_btn.clicked.connect(self.record_sale)
        form_layout.addWidget(submit_btn)
        
        form_widget.setLayout(form_layout)
        layout.addWidget(form_widget, 1)
        
        # Right side - recent sales
        sales_widget = QWidget()
        sales_layout = QVBoxLayout()
        
        sales_title = QLabel("Recent Sales")
        sales_title.setFont(QFont("Arial", 14, QFont.Bold))
        sales_layout.addWidget(sales_title)
        
        # Refresh sales button
        refresh_sales_btn = QPushButton("Refresh Sales")
        refresh_sales_btn.clicked.connect(self.update_recent_sales)
        sales_layout.addWidget(refresh_sales_btn)
        
        self.sales_table = QTableWidget()
        self.sales_table.setColumnCount(6)
        self.sales_table.setHorizontalHeaderLabels(["ID", "Date", "Customer", "Amount", "Paid", "Due"])
        self.sales_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        sales_layout.addWidget(self.sales_table)
        
        sales_widget.setLayout(sales_layout)
        layout.addWidget(sales_widget, 1)
        
        self.setLayout(layout)
        
        # Add initial item row
        self.add_item_row()
        self.update_recent_sales()
    
    def refresh_customers(self):
        self.customer_combo.clear()
        self.customer_combo.addItem("Walk-in Customer", 0)
        customers = self.manager.get_customers()
        for customer in customers:
            self.customer_combo.addItem(customer['name'], customer['id'])
    
    def add_item_row(self):
        row = self.items_table.rowCount()
        self.items_table.insertRow(row)
        
        product_combo = QComboBox()
        products = self.manager.get_products()
        for product in products:
            product_combo.addItem(f"{product['name']} (₹{product['price']}/{product['unit']})", product)
        product_combo.currentIndexChanged.connect(self.update_item_price)
        
        quantity_input = QDoubleSpinBox()
        quantity_input.setMaximum(1000)
        quantity_input.setValue(1)
        quantity_input.valueChanged.connect(self.update_item_total)
        
        price_input = QDoubleSpinBox()
        price_input.setMaximum(1000)
        price_input.setValue(0)
        price_input.setPrefix("₹")
        price_input.valueChanged.connect(self.update_item_total)
        
        total_label = QLabel("₹0.00")
        
        self.items_table.setCellWidget(row, 0, product_combo)
        self.items_table.setCellWidget(row, 1, quantity_input)
        self.items_table.setCellWidget(row, 2, price_input)
        self.items_table.setCellWidget(row, 3, total_label)
        
        # Set the price based on the selected product
        if product_combo.count() > 0:
            product = product_combo.currentData()
            price_input.setValue(product['price'])
    
    def update_item_price(self):
        sender = self.sender()
        if not sender:
            return
        
        row = self.get_widget_row(sender)
        if row is None:
            return
        
        product_combo = self.items_table.cellWidget(row, 0)
        price_input = self.items_table.cellWidget(row, 2)
        
        product = product_combo.currentData()
        if product:
            price_input.setValue(product['price'])
    
    def update_item_total(self):
        sender = self.sender()
        if not sender:
            return
        
        row = self.get_widget_row(sender)
        if row is None:
            return
        
        quantity_input = self.items_table.cellWidget(row, 1)
        price_input = self.items_table.cellWidget(row, 2)
        total_label = self.items_table.cellWidget(row, 3)
        
        quantity = quantity_input.value()
        price = price_input.value()
        total = quantity * price
        
        total_label.setText("₹{:.2f}".format(total))
        self.update_total()
    
    def get_widget_row(self, widget):
        for row in range(self.items_table.rowCount()):
            for col in range(self.items_table.columnCount()):
                if self.items_table.cellWidget(row, col) == widget:
                    return row
        return None
    
    def update_total(self):
        total = 0
        for row in range(self.items_table.rowCount()):
            total_label = self.items_table.cellWidget(row, 3)
            total_text = total_label.text().replace("₹", "").replace(",", "")
            try:
                total += float(total_text)
            except ValueError:
                pass
        
        self.total_label.setText("Total: ₹{:.2f}".format(total))
        self.on_paid_amount_changed()
    
    def on_paid_amount_changed(self):
        total_text = self.total_label.text().replace("Total: ₹", "").replace(",", "")
        try:
            total = float(total_text)
            paid = self.paid_amount.value()
            due = max(0, total - paid)
            self.due_amount_label.setText("₹{:.2f}".format(due))
        except ValueError:
            self.due_amount_label.setText("₹0.00")
    
    def on_payment_method_changed(self, method):
        if method == "Cash":
            self.paid_amount.setValue(float(self.total_label.text().replace("Total: ₹", "").replace(",", "")))
            self.paid_amount.setEnabled(False)
        else:
            self.paid_amount.setEnabled(True)
    
    def record_sale(self):
        # Get items
        items = []
        for row in range(self.items_table.rowCount()):
            product_combo = self.items_table.cellWidget(row, 0)
            quantity_input = self.items_table.cellWidget(row, 1)
            price_input = self.items_table.cellWidget(row, 2)
            
            product = product_combo.currentData()
            quantity = quantity_input.value()
            price = price_input.value()
            
            if product and quantity > 0 and price >= 0:
                items.append({
                    'name': product['name'],
                    'quantity': quantity,
                    'price': price,
                    'unit': product['unit']
                })
        
        if not items:
            QMessageBox.warning(self, "Warning", "Please add at least one item to the sale.")
            return
        
        total_amount = sum(item['quantity'] * item['price'] for item in items)
        paid_amount = self.paid_amount.value()
        payment_method = self.payment_method.currentText()
        customer_id = self.customer_combo.currentData()
        
        # Record sale
        try:
            sale_id = self.manager.add_sale(customer_id, items, total_amount, paid_amount, payment_method)
            QMessageBox.information(self, "Success", f"Sale recorded successfully! Invoice #{sale_id}")
            
            # Clear form
            self.items_table.setRowCount(0)
            self.add_item_row()
            self.paid_amount.setValue(0)
            self.update_recent_sales()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to record sale: {str(e)}")
    
    def update_recent_sales(self):
        self.sales_table.setRowCount(0)
        recent_sales = self.manager.get_sales(10)
        
        for sale in recent_sales:
            row = self.sales_table.rowCount()
            self.sales_table.insertRow(row)
            
            customer_name = sale['customer_name'] if sale['customer_name'] else "Walk-in"
            
            self.sales_table.setItem(row, 0, QTableWidgetItem(str(sale['id'])))
            self.sales_table.setItem(row, 1, QTableWidgetItem(sale['date'].strftime('%Y-%m-%d')))
            self.sales_table.setItem(row, 2, QTableWidgetItem(customer_name))
            self.sales_table.setItem(row, 3, QTableWidgetItem("₹{:.2f}".format(sale['total_amount'])))
            self.sales_table.setItem(row, 4, QTableWidgetItem("₹{:.2f}".format(sale['paid_amount'])))
            self.sales_table.setItem(row, 5, QTableWidgetItem("₹{:.2f}".format(sale['due_amount'])))

# Similarly update other tabs (CustomersTab, EmployeesTab, etc.) with refresh functionality

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        try:
            self.manager = ChickenShopManagement()
            self.initUI()
        except Exception as e:
            QMessageBox.critical(None, "Database Error", 
                               f"Failed to connect to MySQL database:\n{str(e)}\n\n"
                               "Please ensure MySQL is running and check your database configuration.")
            sys.exit(1)
        
    def initUI(self):
        self.setWindowTitle("Chicken Shop Management System - MySQL")
        self.setGeometry(100, 100, 1200, 800)
        
        # Create tabs
        self.tabs = QTabWidget()
        
        self.dashboard_tab = DashboardTab(self.manager)
        self.sales_tab = SalesTab(self.manager)
        self.customers_tab = CustomersTab(self.manager)
        self.employees_tab = EmployeesTab(self.manager)
        self.products_tab = ProductsTab(self.manager)
        self.feed_tab = FeedTab(self.manager)
        self.mortality_tab = MortalityTab(self.manager)
        self.expenses_tab = ExpensesTab(self.manager)
        self.reports_tab = ReportsTab(self.manager)
        
        self.tabs.addTab(self.dashboard_tab, "Dashboard")
        self.tabs.addTab(self.sales_tab, "Sales")
        self.tabs.addTab(self.customers_tab, "Customers")
        self.tabs.addTab(self.employees_tab, "Employees")
        self.tabs.addTab(self.products_tab, "Products")
        self.tabs.addTab(self.feed_tab, "Feed")
        self.tabs.addTab(self.mortality_tab, "Mortality")
        self.tabs.addTab(self.expenses_tab, "Expenses")
        self.tabs.addTab(self.reports_tab, "Reports")
        
        self.setCentralWidget(self.tabs)
        
        # Create menu bar
        menubar = self.menuBar()
        file_menu = menubar.addMenu('File')
        
        exit_action = file_menu.addAction('Exit')
        exit_action.triggered.connect(self.close)
        
        # Show the window
        self.show()

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()