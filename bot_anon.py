import asyncio
import logging
import random

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode, ContentType
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from config import BOT_TOKEN
from db import (
    init_db,
    get_user,
    create_or_update_user,
    set_in_room,
    get_room_members,
    count_room_members,
)
from keyboards import main_menu, ask_nickname_kb

logging.basicConfig(level=logging.INFO)

dp = Dispatcher()


# -------- Список смешных ников --------

FUNNY_NICKS = [
    "Пепе_Смайл",
    "Анонимный_Кот",
    "Ночной_Пельмень",
    "Секретный_Чебурек",
    "Теневой_Хомяк",
    "Грустный_Смайлик",
    "Кибер_Шаурма",
    "Летающий_Барсик",
    "Тёмный_Сосисон",
    "Пиксельный_Гусь",
    "Мистер_БезНика",
    "Крипто_Краб",
    "Неизвестный_Феникс",
    "Тайный_Ёж",
    "Сырный_Ниндзя",
    "Космический_Вареник",
    "Кряк_Инкогнито",
    "Призрак_Онлайна",
    "Скрытый_Тигр",
    "Молочный_Демон",
]


# -------- FSM --------

class ChangeNick(StatesGroup):
    waiting_nick = State()


# -------- Вспомогательные --------

def generate_random_nick(message: Message) -> str:
    # Просто случайный ник из списка, без цифр
    return random.choice(FUNNY_NICKS)


def render_nick(user: dict) -> str:
    return f"<b>{user['nickname']}</b>"


# -------- Команды --------

@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    user = await get_user(message.from_user.id)
    if not user:
        nickname = generate_random_nick(message)
        await create_or_update_user(message.from_user.id, nickname, in_room=False)
        text = (
            "👋 Добро пожаловать в анонимный чат!\n\n"
            "Здесь все общаются через никнеймы.\n"
            "Сначала выбери себе ник, а потом заходи в общую комнату."
        )
        await message.answer(
            text + f"\n\nТвой текущий ник: {nickname}\n\n"
            "Можешь ввести свой ник или нажать кнопку ниже.",
            reply_markup=ask_nickname_kb(),
        )
    else:
        text = (
            "Снова привет! 🌌\n\n"
            f"Твой ник: {render_nick(user)}\n"
            "Используй меню ниже, чтобы войти в комнату или сменить ник."
        )
        await message.answer(text, reply_markup=main_menu(user["in_room"]))


@dp.message(Command("users"))
async def cmd_users(message: Message):
    count = await count_room_members()
    await message.answer(f"Сейчас в комнате: {count} человек(а).")


# -------- Кнопки меню (reply) --------

@dp.message(F.text == "✅ Войти в комнату")
async def join_room(message: Message, state: FSMContext):
    await state.clear()
    user = await get_user(message.from_user.id)
    if not user:
        nickname = generate_random_nick(message)
        await create_or_update_user(message.from_user.id, nickname, in_room=True)
        user = {"nickname": nickname, "in_room": True}
    else:
        await set_in_room(message.from_user.id, True)
        user["in_room"] = True

    count = await count_room_members()
    await message.answer(
        "Ты вошёл в общую комнату. Всё, что ты напишешь, увидят другие.\n\n"
        f"Сейчас в комнате: {count} человек(а).",
        reply_markup=main_menu(in_room=True),
    )


@dp.message(F.text == "🚪 Выйти из комнаты")
async def leave_room(message: Message, state: FSMContext):
    await state.clear()
    await set_in_room(message.from_user.id, False)
    count = await count_room_members()
    await message.answer(
        "Ты вышёл из комнаты. Твои сообщения больше не будут рассылаться другим.\n\n"
        f"Сейчас в комнате: {count} человек(а).",
        reply_markup=main_menu(in_room=False),
    )


@dp.message(F.text == "✏️ Сменить ник")
async def change_nick(message: Message, state: FSMContext):
    await state.set_state(ChangeNick.waiting_nick)
    await message.answer(
        "Напиши новый ник, который будут видеть другие участники.\n"
        "Он не будет отправлен в комнату, только сохранится.",
        reply_markup=ask_nickname_kb(),
    )


# -------- Генерация ника --------

@dp.message(F.text == "🎲 Сгенерировать ник")
async def random_nick(message: Message, state: FSMContext):
    await state.clear()
    nickname = generate_random_nick(message)
    user = await get_user(message.from_user.id)
    in_room = bool(user["in_room"]) if user else False
    await create_or_update_user(message.from_user.id, nickname, in_room=in_room)
    await message.answer(
        f"Твой новый ник: {nickname}\n\n"
        "Можешь продолжать общаться.",
        reply_markup=main_menu(in_room),
    )


# -------- Ввод ника в состоянии ChangeNick --------

@dp.message(ChangeNick.waiting_nick, F.text)
async def set_new_nick(message: Message, state: FSMContext):
    nickname = message.text.strip()
    if not nickname or len(nickname) > 32:
        await message.answer("Ник должен быть от 1 до 32 символов. Введи другой.")
        return

    user = await get_user(message.from_user.id)
    in_room = bool(user["in_room"]) if user else False

    await create_or_update_user(message.from_user.id, nickname, in_room=in_room)
    user = await get_user(message.from_user.id)

    await state.clear()
    await message.answer(
        f"Ник обновлён: {render_nick(user)}\n\n"
        "Теперь можешь продолжать общаться.",
        reply_markup=main_menu(in_room),
    )


# -------- Основной текст: ник / чат --------

@dp.message(
    F.text
    & ~F.text.in_({
        "🎲 Сгенерировать ник",
        "✅ Войти в комнату",
        "🚪 Выйти из комнаты",
        "✏️ Сменить ник",
    })
)
async def handle_text(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state == ChangeNick.waiting_nick.state:
        return  # ник ловится в set_new_nick

    user = await get_user(message.from_user.id)

    # Новый пользователь — ввод ника
    if not user:
        nickname = message.text.strip()
        if not nickname or len(nickname) > 32:
            await message.answer("Ник должен быть от 1 до 32 символов. Введи другой.")
            return

        await create_or_update_user(message.from_user.id, nickname, in_room=False)
        await message.answer(
            f"Отлично, твой ник: {nickname}\n\n"
            "Теперь можешь зайти в комнату и начать общаться.",
            reply_markup=main_menu(in_room=False),
        )
        return

    # Не в комнате — текст не уходит в чат
    if not user["in_room"]:
        await message.answer(
            "Ты ещё не в комнате. Нажми «✅ Войти в комнату», чтобы начать общаться.",
            reply_markup=main_menu(in_room=False),
        )
        return

    # Уже в комнате — текст в общий чат
    text = message.text.strip()
    if not text:
        return

    user = await get_user(message.from_user.id)
    nick_part = render_nick(user)
    formatted = f"{nick_part}: {text}"

    members = await get_room_members(exclude_user_id=message.from_user.id)

    for m in members:
        try:
            await message.bot.send_message(
                chat_id=m["user_id"],
                text=formatted,
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            continue


# -------- Медиа: фото, стикеры, голосовые, кружки и т.д. --------

@dp.message(F.content_type.in_({
    ContentType.PHOTO,
    ContentType.STICKER,
    ContentType.VOICE,
    ContentType.VIDEO_NOTE,
    ContentType.VIDEO,
    ContentType.ANIMATION,
    ContentType.DOCUMENT,
}))
async def handle_media(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state == ChangeNick.waiting_nick.state:
        return

    user = await get_user(message.from_user.id)
    if not user or not user["in_room"]:
        return

    nick_part = render_nick(user)
    members = await get_room_members(exclude_user_id=message.from_user.id)

    for m in members:
        try:
            # 1) подпись с ником
            await message.bot.send_message(
                chat_id=m["user_id"],
                text=f"{nick_part}:",
                parse_mode=ParseMode.HTML,
            )

            # 2) отправляем медиа "как своё", без forward
            if message.photo:
                file_id = message.photo[-1].file_id
                await message.bot.send_photo(chat_id=m["user_id"], photo=file_id)
            elif message.sticker:
                await message.bot.send_sticker(
                    chat_id=m["user_id"],
                    sticker=message.sticker.file_id,
                )
            elif message.voice:
                await message.bot.send_voice(
                    chat_id=m["user_id"],
                    voice=message.voice.file_id,
                )
            elif message.video_note:
                await message.bot.send_video_note(
                    chat_id=m["user_id"],
                    video_note=message.video_note.file_id,
                )
            elif message.video:
                await message.bot.send_video(
                    chat_id=m["user_id"],
                    video=message.video.file_id,
                    caption=message.caption or None,
                )
            elif message.animation:
                await message.bot.send_animation(
                    chat_id=m["user_id"],
                    animation=message.animation.file_id,
                    caption=message.caption or None,
                )
            elif message.document:
                await message.bot.send_document(
                    chat_id=m["user_id"],
                    document=message.document.file_id,
                    caption=message.caption or None,
                )
        except Exception:
            continue


# -------- main --------

async def main():
    await init_db()
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
