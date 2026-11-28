import asyncio
import logging
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

# Твои данные
TOKEN = "9162514293:AAHDKfgIZGJiKRUMLKMlxHdGn9Ftt3gPgyg"
CHANNEL_ID = -1005679790193
ADMIN_ID = 2005129871

logging.basicConfig(level=logging.INFO)
router = Router()


class Form(StatesGroup):
    waiting_for_confess = State()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    if message.chat.type != "private":
        return
    await state.set_state(Form.waiting_for_confess)
    await message.answer(
        "Привет! Отправь мне свой тейк (сообщение, картинку или видео), "
        "и я передам его на модерацию анонимно."
    )


@router.message(F.chat.type == "private", ~F.text.startswith("/"))
async def process_confess(message: Message, bot: Bot):
    # Клавиатура модерации для тебя
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Опубликовать",
                    callback_data=f"pub_{message.from_user.id}_{message.message_id}",
                ),
                InlineKeyboardButton(text="❌ Отклонить", callback_data="rej"),
            ]
        ]
    )

    # Пересылаем тейк тебе в личку с кнопками
    try:
        if message.text:
            await bot.send_message(
                ADMIN_ID,
                f"📩 **Новый тейк от пользователя:**\n\n{message.text}",
                reply_markup=keyboard,
            )
        elif message.photo:
            await bot.send_photo(
                ADMIN_ID,
                photo=message.photo[-1].file_id,
                caption=f"📩 **Новый тейк (фото):**\n{message.caption or ''}",
                reply_markup=keyboard,
            )
        elif message.video:
            await bot.send_video(
                ADMIN_ID,
                video=message.video.file_id,
                caption=f"📩 **Новый тейк (видео):**\n{message.caption or ''}",
                reply_markup=keyboard,
            )
        else:
            await message.answer(
                "Пока поддерживаются только текст, фото и видео."
            )
            return

        await message.answer(
            "✅ Твой тейк отправлен на модерацию! Если он пройдет проверку, он появится в канале."
        )
    except Exception as e:
        logging.error(f"Ошибка при отправке админу: {e}")
        await message.answer(
            "Произошла ошибка при отправке тейка. Попробуй позже."
        )


@router.callback_query(F.data.startswith("pub_"))
async def publish_confess(callback: CallbackQuery, bot: Bot):
    # Одобряем и публикуем в канал
    try:
        # Убираем кнопки у сообщения у админа
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer("✅ Тейк опубликован в канал!")

        # Публикуем в канал (чистый текст/медиа без автора)
        if callback.message.text:
            # Убираем плашку "Новый тейк от пользователя" и оставляем только текст
            text_to_publish = callback.message.text.split(
                "📩 **Новый тейк от пользователя:**\n\n"
            )[-1]
            await bot.send_message(CHANNEL_ID, text=text_to_publish)
        elif callback.message.caption:
            caption_to_publish = callback.message.caption.split(
                "📩 **Новый тейк (фото/видео):**\n"
            )[-1]
            if callback.message.photo:
                await bot.send_photo(
                    CHANNEL_ID,
                    photo=callback.message.photo[-1].file_id,
                    caption=caption_to_publish,
                )
            elif callback.message.video:
                await bot.send_video(
                    CHANNEL_ID,
                    video=callback.message.video.file_id,
                    caption=caption_to_publish,
                )
        await callback.answer()
    except Exception as e:
        logging.error(f"Ошибка публикации: {e}")
        await callback.answer("Ошибка при публикации!", show_alert=True)


@router.callback_query(F.data == "rej")
async def reject_confess(callback: CallbackQuery):
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer("❌ Тейк отклонен.")
    await callback.answer()


async def main():
    bot = Bot(token=TOKEN, parse_mode="Markdown")
    dp = Dispatcher()
    dp.include_router(router)

    await bot.delete_webhook(drop_pending_updates=True)
    print("Бот запущен и готов принимать тейки!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
