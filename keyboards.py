from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder


def main_menu(in_room: bool) -> ReplyKeyboardMarkup:
    """
    Главное меню внизу, как обычная клавиатура.
    Кнопки цветные через style (Bot API 9.4).
    """

    kb = ReplyKeyboardBuilder()

    if in_room:
        btn_leave = KeyboardButton(text="🚪 Выйти из комнаты")
        btn_leave.__dict__.setdefault("style", "danger")   # красная
        kb.add(btn_leave)
    else:
        btn_join = KeyboardButton(text="✅ Войти в комнату")
        btn_join.__dict__.setdefault("style", "success")   # зелёная
        kb.add(btn_join)

    btn_change = KeyboardButton(text="✏️ Сменить ник")
    btn_change.__dict__.setdefault("style", "primary")     # синяя
    kb.add(btn_change)

    kb.adjust(1)
    return kb.as_markup(resize_keyboard=True)


def ask_nickname_kb() -> ReplyKeyboardMarkup:
    """
    Стартовая клавиатура только с генерацией ника.
    """

    kb = ReplyKeyboardBuilder()
    btn = KeyboardButton(text="🎲 Сгенерировать ник")
    btn.__dict__.setdefault("style", "primary")
    kb.add(btn)
    kb.adjust(1)
    return kb.as_markup(resize_keyboard=True)
