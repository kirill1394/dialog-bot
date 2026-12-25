import telebot
from telebot.apihelper import ApiTelegramException
from telebot.types import BotCommand, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from core.db import init_db
from core.logic import (
    Button,
    handle_add,
    handle_admin,
    handle_callback,
    handle_delete,
    handle_list,
    handle_myid,
    handle_start,
    handle_text,
)


def _build_markup(buttons: list[list[Button]] | None) -> InlineKeyboardMarkup | None:
    if not buttons:
        return None
    markup = InlineKeyboardMarkup()
    for row in buttons:
        markup.row(
            *[
                InlineKeyboardButton(text=btn.text, callback_data=btn.callback_data)
                for btn in row
            ]
        )
    return markup


def _user_name(user) -> str:
    if not user:
        return "друг"
    return user.first_name or user.username or "друг"


def _user_id(user) -> int | str:
    return user.id if user else ""


def _command_args(text: str | None) -> str:
    if not text:
        return ""
    parts = text.split(maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else ""


def run_telegram_bot(token: str) -> None:
    init_db()
    bot = telebot.TeleBot(token)

    @bot.message_handler(commands=["start", "menu"])
    def on_start(message: Message) -> None:
        resp = handle_start(_user_name(message.from_user), _user_id(message.from_user))
        bot.send_message(
            message.chat.id,
            resp.text,
            reply_markup=_build_markup(resp.buttons),
        )

    @bot.message_handler(commands=["myid"])
    def on_myid(message: Message) -> None:
        resp = handle_myid(_user_id(message.from_user))
        bot.send_message(
            message.chat.id,
            resp.text,
            reply_markup=_build_markup(resp.buttons),
        )

    @bot.message_handler(commands=["admin"])
    def on_admin(message: Message) -> None:
        resp = handle_admin(_user_id(message.from_user))
        bot.send_message(
            message.chat.id,
            resp.text,
            reply_markup=_build_markup(resp.buttons),
        )

    @bot.message_handler(commands=["list"])
    def on_list(message: Message) -> None:
        resp = handle_list(_user_id(message.from_user))
        bot.send_message(
            message.chat.id,
            resp.text,
            reply_markup=_build_markup(resp.buttons),
        )

    @bot.message_handler(commands=["add"])
    def on_add(message: Message) -> None:
        resp = handle_add(_command_args(message.text), _user_id(message.from_user))
        bot.send_message(
            message.chat.id,
            resp.text,
            reply_markup=_build_markup(resp.buttons),
        )

    @bot.message_handler(commands=["del"])
    def on_del(message: Message) -> None:
        resp = handle_delete(_command_args(message.text), _user_id(message.from_user))
        bot.send_message(
            message.chat.id,
            resp.text,
            reply_markup=_build_markup(resp.buttons),
        )

    @bot.callback_query_handler(func=lambda call: True)
    def on_callback(call: CallbackQuery) -> None:
        resp = handle_callback(
            call.data or "",
            _user_name(call.from_user),
            _user_id(call.from_user),
        )
        bot.answer_callback_query(call.id)
        try:
            bot.edit_message_text(
                resp.text,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=_build_markup(resp.buttons),
            )
        except ApiTelegramException:
            bot.send_message(
                call.message.chat.id,
                resp.text,
                reply_markup=_build_markup(resp.buttons),
            )

    @bot.message_handler(content_types=["text"])
    def on_text(message: Message) -> None:
        resp = handle_text(
            message.text or "",
            _user_name(message.from_user),
            _user_id(message.from_user),
        )
        bot.send_message(
            message.chat.id,
            resp.text,
            reply_markup=_build_markup(resp.buttons),
        )

    bot.delete_my_commands()
    bot.set_my_commands([
        BotCommand("start", "Запустить бота"),
        BotCommand("menu", "Главное меню"),
        BotCommand("list", "Список преподавателей"),
        BotCommand("admin", "Админ-панель"),
        BotCommand("myid", "Узнать свой ID"),
    ])

    me = bot.get_me()
    print(f"Bot started: @{me.username} (id={me.id})", flush=True)
    bot.infinity_polling(skip_pending=True)
