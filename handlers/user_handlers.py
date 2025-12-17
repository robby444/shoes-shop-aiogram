import logging
import database.sqlite_db as db
import keyboards.inline_kb as inline_kb
import keyboards.reply_kb as reply_kb
from states.order_states import OrderProduct
from config_reader import ADMIN_ID

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InputMediaPhoto
from aiogram.fsm.context import FSMContext

logger = logging.getLogger(__name__)

user_router = Router()


@user_router.message(Command("start"))
async def cmd_start(message: Message):
    is_admin = (message.from_user.id == ADMIN_ID)
    
    await message.answer(
        "Вітаємо у магазині взуття! 👟\nОберіть дію в меню знизу",
        reply_markup=reply_kb.get_main_menu(is_admin)
    )

# --- ОБРОБКА КНОПОК ГОЛОВНОГО МЕНЮ ---

@user_router.message(F.text == "👟 Каталог")
@user_router.message(Command("catalog")) 
async def show_brands_menu(message: Message):
    brands = await db.get_all_brands()
    await message.answer("👟 Оберіть бренд взуття:", reply_markup=inline_kb.build_brands_keyboard(brands))

@user_router.callback_query(F.data == "back_to_brands")
async def back_to_brands_callback(call: CallbackQuery):
    brands = await db.get_all_brands()

    # Видаляємо старе повідомлення з фото
    try:
        await call.message.delete()
    except:
        pass # Якщо повідомлення вже видалено або застаріло
    
    # Надсилаємо нове чисте меню
    await call.message.answer(
        "👟 Оберіть бренд взуття:", 
        reply_markup=inline_kb.build_brands_keyboard(brands)
    )
    
    await call.answer()

@user_router.message(F.text == "ℹ️ Контакти")
@user_router.message(Command("contacts"))
async def cmd_contacts(message: Message):
    await message.answer("📞 Наш телефон: +380 99 123 4567\n📧 Email: info@shoes.ua")


@user_router.message(F.text == "📦 Мої замовлення")
@user_router.message(Command("orders"))
async def cmd_my_orders(message: Message):
    orders = await db.get_user_orders(message.from_user.id)
    if not orders:
        return await message.answer("У вас поки немає активних замовлень.")
    
    text = "<b>📦 Ваші замовлення:</b>\n"
    for name, size, status in orders:
        text += f"🔹 {name} (Розмір: {size}) - Статус: <i>{status}</i>\n"
        
    await message.answer(text, parse_mode="HTML")


# --- КАТАЛОГ ТА ПАГІНАЦІЯ (Callback Factory) ---

@user_router.callback_query(inline_kb.CatalogCallback.filter(F.action == "view"))
async def show_product_card(call: CallbackQuery, callback_data: inline_kb.CatalogCallback):
    """Показує картку товару з пагінацією."""
    
    products = await db.get_products_by_brand(callback_data.brand)
    
    if not products:
        return await call.answer("Товарів цього бренду поки немає.")
        
    index = callback_data.product_index % len(products)
    product = products[index] # id, name, price, desc, sizes, photo
    
    product_id, name, price, description, sizes_str, photo_id = product
    
    caption = (
        f"👟 <b>{name}</b> ({callback_data.brand})\n\n"
        f"{description}\n"
        f"💵 Ціна: <b>{price} грн</b>\n"
        f"📏 Доступні розміри: {sizes_str.replace(',', ', ')}"
    )
    
    keyboard = inline_kb.build_product_keyboard(
        brand=callback_data.brand,
        index=index,
        total=len(products),
        product_id=product_id,
        available_sizes=sizes_str
    )
    
    # Використовуємо InputMediaPhoto для редагування повідомлення з фото
    media = InputMediaPhoto(media=photo_id, caption=caption, parse_mode="HTML")
    
    await call.message.edit_media(media=media, reply_markup=keyboard)
    await call.answer()

# --- FSM ДІАЛОГ ЗАМОВЛЕННЯ ---

@user_router.callback_query(inline_kb.CatalogCallback.filter(F.action == "start_order"))
async def start_order_fsm(call: CallbackQuery, callback_data: inline_kb.CatalogCallback, state: FSMContext):
    """Починає діалог замовлення - КРОК 1."""
    
    products = await db.get_products_by_brand(callback_data.brand)
    product = products[callback_data.product_index % len(products)] # id, name, price, desc, sizes, photo
    product_id, name, _, _, sizes_str, _ = product
    
    await state.update_data(product_id=product_id, product_name=name)
    
    keyboard = inline_kb.build_size_keyboard(product_id, sizes_str)
    
    await call.message.edit_caption(
        caption=f"Ви обрали <b>{name}</b>. Оберіть потрібний розмір:", 
        reply_markup=keyboard, 
        parse_mode="HTML"
    )
    
    await state.set_state(OrderProduct.choosing_size)
    await call.answer()

@user_router.callback_query(OrderProduct.choosing_size, inline_kb.SizeCallback.filter())
async def get_size_fsm(call: CallbackQuery, callback_data: inline_kb.SizeCallback, state: FSMContext):
    """Отримуємо розмір - КРОК 2."""
    
    await state.update_data(size=callback_data.size)
    
    # Прибираємо кнопки розмірів з картки товару (щоб не клацали знову)
    # Ми залишаємо фото і підпис, але видаляємо reply_markup
    await call.message.edit_reply_markup(reply_markup=None)
    
    # Відправляємо НОВЕ окреме повідомлення
    await call.message.answer(
        f"✅ Ви обрали розмір: <b>{callback_data.size}</b>\n\n"
        "Тепер введіть ваш номер телефону для зв'язку (наприклад: +380...):",
        parse_mode="HTML"
    )
    
    await state.set_state(OrderProduct.getting_phone)
    await call.answer()

@user_router.message(OrderProduct.getting_phone)
async def get_phone_fsm(message: Message, state: FSMContext):
    """Отримуємо телефон - КРОК 3."""
    
    # Валідація
    phone = message.text.strip()
    if not phone.startswith(tuple(['0', '+380'])) or len(phone) < 9:
        return await message.answer("❌ Будь ласка, введіть коректний номер телефону (наприклад, +380...):")
        
    await state.update_data(phone=phone)
    
    await message.answer("Чудово! Введіть адресу доставки (Місто та номер відділення Нової Пошти):")
    await state.set_state(OrderProduct.getting_address)

@user_router.message(OrderProduct.getting_address)
async def get_address_fsm(message: Message, state: FSMContext):
    """Отримуємо адресу та завершуємо замовлення - КРОК 4."""
    
    data = await state.update_data(address=message.text.strip())
    
    try:
        await db.add_new_order(
            user_id=message.from_user.id,
            product_name=data['product_name'],
            size=data['size'],
            phone=data['phone'],
            address=data['address']
        )
        logger.info(f"New order created! User: {message.from_user.id}, Product: {data['product_name']}")

    except Exception as e:
        logger.exception(f"Failed to save order for user {message.from_user.id}")
        await message.answer("Сталася помилка при збереженні замовлення.")
    
    await message.answer(
        f"✅ <b>Замовлення №{data['product_id']} успішно оформлено!</b>\n"
        f"👟 Товар: {data['product_name']}\n"
        f"📏 Розмір: {data['size']}\n"
        f"📞 Телефон: {data['phone']}\n"
        f"🚚 Адреса: {data['address']}\n\n"
        f"Ми зв'яжемося з вами найближчим часом.", 
        parse_mode="HTML"
    )
    
    await state.clear()