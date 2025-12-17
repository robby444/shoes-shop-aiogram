import logging
import io
import database.sqlite_db as db
import keyboards.inline_kb as kb
from states.order_states import AddProduct 
from config_reader import ADMIN_ID
from ai_service import analyze_shoe_image

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

logger = logging.getLogger(__name__)

admin_router = Router()

# Фільтр, щоб пропускати тільки повідомлення від адміна
admin_router.message.filter(F.from_user.id == ADMIN_ID)
admin_router.callback_query.filter(F.from_user.id == ADMIN_ID)

# --- АДМІН ПАНЕЛЬ ---

@admin_router.message(F.text == "🔐 Адмін-панель")
async def open_admin_panel(message: Message):
    await message.answer(
        "Ви увійшли в режим адміністратора.", 
        reply_markup=kb.get_admin_keyboard() 
    )

@admin_router.callback_query(kb.AdminCallback.filter(F.action == "view_orders"))
async def view_all_orders(call: CallbackQuery):
    """Показує список усіх замовлень."""
    orders = await db.get_all_orders()
    
    if not orders:
        return await call.message.answer("Активних замовлень немає.")
        
    text = "<b>📋 ВСІ ЗАМОВЛЕННЯ:</b>\n\n"
    for order_id, user_id, prod_name, size, phone, status in orders:
        text += (
            f"№{order_id} | Користувач: {user_id}\n"
            f"👟 {prod_name} ({size})\n"
            f"📞 {phone} | Статус: {status}\n---\n"
        )
        
    await call.message.answer(text, parse_mode="HTML")
    await call.answer()


# --- FSM ДОДАВАННЯ ТОВАРУ ---

@admin_router.callback_query(kb.AdminCallback.filter(F.action == "add_product"))
async def cmd_add_item_smart(call: CallbackQuery, state: FSMContext):
    await state.set_state(AddProduct.waiting_photo)
    await call.message.answer(
        "📸 Розумний режим\n"
        "Надішліть фото взуття, і я автоматично заповню картку товару за допомогою Gemini Flash."
    )
    await call.answer()

@admin_router.message(AddProduct.waiting_photo, F.photo)
async def process_photo_smart(message: Message, state: FSMContext):
    logger.info(f"Admin {message.from_user.id} started AI processing")

    status_msg = await message.answer("🤖 ШІ аналізує фото... (Це може зайняти 2-3 сек)")
    
    # Завантажуємо фото
    photo_id = message.photo[-1].file_id
    file_info = await message.bot.get_file(photo_id)
    
    # Завантажуємо в буфер пам'яті
    photo_binary = io.BytesIO()
    await message.bot.download_file(file_info.file_path, photo_binary)
    photo_bytes = photo_binary.getvalue() # Отримуємо чисті байти
    
    try:
        ai_product = await analyze_shoe_image(photo_bytes)
        
        await status_msg.delete()

        if not ai_product:
            logger.warning("AI failed to recognize the image (returned None)")
            await message.answer("❌ Не вдалося розпізнати фото. Спробуйте інше або введіть дані вручну.")
            return
        
        logger.info(f"AI successfully recognized: {ai_product.name}")
    
    except Exception as e:
        logger.exception("Error during AI image analysis")
        await message.answer("Сталася критична помилка при обробці фото.")


    brand = ai_product.brand
    name = ai_product.name
    desc = ai_product.description

    await state.update_data(photo=photo_id, brand=brand, name=name, description=desc)
    
    await message.answer_photo(
        photo=photo_id,
        caption=f"🧐 <b>Результат аналізу:</b>\n\n"
                f"🏷 <b>Бренд:</b> {brand}\n"
                f"👟 <b>Модель:</b> {name}\n"
                f"📝 <b>Опис:</b> {desc}\n\n"
                f"👇 Якщо все вірно, введіть <b>ЦІНУ</b> (числом).",
        parse_mode="HTML"
    )
    
    await state.set_state(AddProduct.waiting_price)

@admin_router.message(AddProduct.waiting_price)
async def process_price(message: Message, state: FSMContext):
    try:
        price = int(message.text.strip())
        await state.update_data(price=price)
        await state.set_state(AddProduct.waiting_sizes)
        await message.answer("Введіть доступні розміри через кому (наприклад, 38,39,40,41):")
    except ValueError:
        await message.answer("❌ Некоректний формат ціни. Введіть лише число.")

@admin_router.message(AddProduct.waiting_sizes)
async def process_sizes(message: Message, state: FSMContext):
    data = await state.update_data(sizes=message.text.strip())

    await db.add_new_product(data)
    
    await message.answer(f"✅ Товар '{data['name']}' успішно додано в каталог!")
    await state.clear()
