from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def get_main_menu(is_admin: bool = False):
    """
    Генерує головне меню.
    Якщо is_admin=True, додає кнопку для адміна.
    """
    keyboard = [
        [
            KeyboardButton(text="👟 Каталог"),
            KeyboardButton(text="📦 Мої замовлення")
        ],
        [
            KeyboardButton(text="ℹ️ Контакти")
        ]
    ]
    
    # Додаємо кнопку адмінки, якщо це адмін
    if is_admin:
        keyboard.append([KeyboardButton(text="🔐 Адмін-панель")])
        
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True, # Робить кнопки компактними
        input_field_placeholder="Оберіть дію з меню"
    )