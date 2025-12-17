from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# Схема даних для пагінації та замовлення
class CatalogCallback(CallbackData, prefix="cat"):
    brand: str
    product_index: int
    action: str  # 'next', 'prev', 'order'

# Схема даних для вибору розміру
class SizeCallback(CallbackData, prefix="size"):
    product_id: int
    size: str

# Схема даних для адмінки
class AdminCallback(CallbackData, prefix="adm"):
    action: str  # 'view_orders', 'add_product'


# --- ФУНКЦІЇ СТВОРЕННЯ КЛАВІАТУР ---

def build_brands_keyboard(brands: list) -> InlineKeyboardMarkup:
    """Клавіатура з брендами."""
    buttons = [
        [InlineKeyboardButton(text=brand, callback_data=CatalogCallback(brand=brand, product_index=0, action="view").pack())]
        for brand in brands
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def build_product_keyboard(brand: str, index: int, total: int, product_id: int, available_sizes: str) -> InlineKeyboardMarkup:
    """Клавіатура товару з пагінацією та кнопкою "Замовити"."""
    
    # Кнопки пагінації
    nav_row = [
        InlineKeyboardButton(text="⬅️ Назад", callback_data=CatalogCallback(brand=brand, product_index=index - 1, action="view").pack()) if index > 0 else InlineKeyboardButton(text=" ", callback_data="ignore"),
        InlineKeyboardButton(text=f"{index + 1}/{total}", callback_data="ignore"),
        InlineKeyboardButton(text="Вперед ➡️", callback_data=CatalogCallback(brand=brand, product_index=index + 1, action="view").pack()) if index < total - 1 else InlineKeyboardButton(text=" ", callback_data="ignore"),
    ]
    
    # Кнопка Замовити
    order_row = [
        InlineKeyboardButton(text="🛒 Замовити", callback_data=CatalogCallback(brand=brand, product_index=index, action="start_order").pack())
    ]
    
    # Кнопка Назад до брендів
    back_row = [
        InlineKeyboardButton(text="🔙 До брендів", callback_data="back_to_brands")
    ]
    
    return InlineKeyboardMarkup(inline_keyboard=[nav_row, order_row, back_row])


def build_size_keyboard(product_id: int, sizes_str: str) -> InlineKeyboardMarkup:
    """Клавіатура для вибору розміру."""
    sizes = sizes_str.split(',')
    buttons = [
        InlineKeyboardButton(text=size.strip(), callback_data=SizeCallback(product_id=product_id, size=size.strip()).pack())
        for size in sizes
    ]
    # Розбиваємо на ряди по 4 кнопки
    keyboard = [buttons[i:i + 4] for i in range(0, len(buttons), 4)]
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_admin_keyboard():
    """Клавіатура адмін панелі."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📦 Переглянути замовлення", callback_data=AdminCallback(action="view_orders").pack())],
        [InlineKeyboardButton(text="➕ Додати товар", callback_data=AdminCallback(action="add_product").pack())]
    ])