from aiogram.fsm.state import State, StatesGroup

# Стани для оформлення замовлення
class OrderProduct(StatesGroup):
    choosing_size = State()
    getting_phone = State()
    getting_address = State()

# Стани для додавання товару адміном
class AddProduct(StatesGroup):
    waiting_brand = State()
    waiting_name = State()
    waiting_description = State()
    waiting_price = State()
    waiting_sizes = State()
    waiting_photo = State()