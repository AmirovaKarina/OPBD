import pymysql

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',
    'database': 'milk_combine',
    'charset': 'utf8mb4'
}

def init_db():
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    # Таблицы по заданию
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS zakazchiki (
        id VARCHAR(45) PRIMARY KEY,
        name VARCHAR(255),
        inn VARCHAR(45),
        address VARCHAR(25),
        phone VARCHAR(45),
        salesman TINYINT(1),
        buyer TINYINT(1)
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS user (
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(45) NOT NULL UNIQUE,
        password VARCHAR(255) NOT NULL,
        email VARCHAR(255),
        role VARCHAR(45) DEFAULT 'user',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        is_blocked BOOLEAN DEFAULT FALSE,
        failed_attempts INT DEFAULT 0
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS unit_type (
        id INT AUTO_INCREMENT PRIMARY KEY,
        value VARCHAR(25)
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS material (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(45),
        cost INT,
        unit_id INT,
        FOREIGN KEY (unit_id) REFERENCES unit_type(id)
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS product (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(255),
        cost INT,
        count INT,
        unit_id INT,
        FOREIGN KEY (unit_id) REFERENCES unit_type(id)
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS material_prod (
        id INT AUTO_INCREMENT PRIMARY KEY,
        product_id INT,
        material_id INT,
        count INT,
        FOREIGN KEY (product_id) REFERENCES product(id),
        FOREIGN KEY (material_id) REFERENCES material(id)
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS orders_idf (
        id INT AUTO_INCREMENT PRIMARY KEY,
        zazchiki_id VARCHAR(4),
        date DATE
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS `order` (
        id INT AUTO_INCREMENT PRIMARY KEY,
        ordered_id INT,
        product_id INT,
        count INT,
        FOREIGN KEY (ordered_id) REFERENCES orders_idf(id),
        FOREIGN KEY (product_id) REFERENCES product(id)
    )
    ''')
    
    # Тестовые данные
    cursor.execute("INSERT IGNORE INTO unit_type (id, value) VALUES (1, 'шт'), (2, 'кг')")
    cursor.execute("INSERT IGNORE INTO material (id, name, cost, unit_id) VALUES (1, 'Древесина', 150, 1), (2, 'Металл', 300, 1)")
    cursor.execute("INSERT IGNORE INTO product (id, name, cost, count, unit_id) VALUES (1, 'Стул', 0, 10, 1), (2, 'Стол', 0, 5, 1)")
    cursor.execute("INSERT IGNORE INTO material_prod (product_id, material_id, count) VALUES (1, 1, 4), (1, 2, 2), (2, 1, 8), (2, 2, 4)")
    cursor.execute("INSERT IGNORE INTO zakazchiki (id, name) VALUES ('C001', 'ООО Ромашка'), ('C002', 'ИП Иванов')")
    cursor.execute("INSERT IGNORE INTO orders_idf (id, zazchiki_id, date) VALUES (1, 'C001', '2025-01-10'), (2, 'C002', '2025-01-15')")
    cursor.execute("INSERT IGNORE INTO `order` (ordered_id, product_id, count) VALUES (1, 1, 3), (1, 2, 1), (2, 1, 5)")
    
    # Пользователи: пароли в открытом виде
    cursor.execute("INSERT IGNORE INTO user (username, password, role) VALUES ('admin', 'admin123', 'admin')")
    cursor.execute("INSERT IGNORE INTO user (username, password, role) VALUES ('user1', 'user123', 'user')")
    
    conn.commit()
    cursor.close()
    conn.close()
    print("База данных инициализирована")

if __name__ == '__main__':
    init_db()