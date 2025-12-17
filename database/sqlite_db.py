import aiosqlite
from config_reader import DB_NAME

async def db_start():
    """Створює таблиці та додає тестові дані."""
    async with aiosqlite.connect(DB_NAME) as db:
        
        # Таблиця товарів
        await db.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                brand TEXT,
                name TEXT,
                description TEXT,
                price INTEGER,
                sizes TEXT,
                photo TEXT 
            )
        """)
        
        # Таблиця замовлень
        await db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                product_name TEXT,
                size TEXT,
                phone TEXT,
                address TEXT,
                status TEXT DEFAULT 'Нове'
            )
        """)
        await db.commit()

# --- ФУНКЦІЇ ДЛЯ КОРИСТУВАЧА ---

async def get_all_brands():
    """Повертає унікальні бренди для каталогу."""
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT DISTINCT brand FROM products") as cursor:
            return [row[0] for row in await cursor.fetchall()]

async def get_products_by_brand(brand):
    """Повертає всі товари конкретного бренду."""
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT id, name, price, description, sizes, photo FROM products WHERE brand = ?", (brand,)) as cursor:
            return await cursor.fetchall()
            
async def add_new_order(user_id, product_name, size, phone, address):
    """Зберігає нове замовлення."""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("INSERT INTO orders (user_id, product_name, size, phone, address) VALUES (?, ?, ?, ?, ?)",
                         (user_id, product_name, size, phone, address))
        await db.commit()

async def get_user_orders(user_id):
    """Повертає історію замовлень користувача."""
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT product_name, size, status FROM orders WHERE user_id = ?", (user_id,)) as cursor:
            return await cursor.fetchall()

# --- ФУНКЦІЇ ДЛЯ АДМІНА ---

async def add_new_product(data):
    """Додає новий товар в каталог (з FSM)."""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("INSERT INTO products (brand, name, description, price, sizes, photo) VALUES (?, ?, ?, ?, ?, ?)",
                         (data['brand'], data['name'], data['description'], data['price'], data['sizes'], data['photo']))
        await db.commit()

async def get_all_orders():
    """Повертає всі замовлення для адмінки."""
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT id, user_id, product_name, size, phone, status FROM orders") as cursor:
            return await cursor.fetchall()