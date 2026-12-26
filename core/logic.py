from dataclasses import dataclass
import os

from core.db import (
    Teacher,
    add_teacher,
    delete_teacher,
    get_teacher,
    list_teachers,
    search_teachers,
    update_teacher,
)


@dataclass(frozen=True)
class Button:
    text: str
    callback_data: str


@dataclass(frozen=True)
class BotResponse:
    text: str
    buttons: list[list[Button]] | None = None


_USER_STATES: dict[str, dict] = {}

_FIELD_LABELS = {
    "full_name": "ФИО",
    "max_link": "ссылку в MAX",
    "department": "кафедру",
    "note": "предметы",
    "aliases": "синонимы для поиска",
}

_OPTIONAL_FIELDS = {"department", "note", "aliases"}


def is_admin(user_id: int | str) -> bool:
    raw = os.getenv("ADMIN_IDS", "")
    admin_ids = {item.strip() for item in raw.split(",") if item.strip()}
    return str(user_id) in admin_ids


def _clear_state(user_id: int | str) -> None:
    _USER_STATES.pop(str(user_id), None)


def _main_menu_buttons(admin: bool) -> list[list[Button]]:
    buttons = [
        [Button(text="📋 Все преподаватели", callback_data="list_all")],
    ]
    if admin:
        buttons.append([Button(text="🛠 Админ-панель", callback_data="admin_menu")])
    return buttons


def _admin_menu_buttons() -> list[list[Button]]:
    return [
        [Button(text="➕ Добавить преподавателя", callback_data="admin_add")],
        [Button(text="📋 Список / редактировать", callback_data="list_all")],
        [Button(text="⬅️ В меню", callback_data="menu")],
    ]


def _back_and_list_buttons() -> list[list[Button]]:
    return [
        [Button(text="📋 Все преподаватели", callback_data="list_all")],
        [Button(text="⬅️ В меню", callback_data="menu")],
    ]


def _teacher_card_buttons(teacher_id: int, admin: bool) -> list[list[Button]]:
    buttons: list[list[Button]] = []
    if admin:
        buttons.append([
            Button(text="✏️ Редактировать", callback_data=f"admin_edit:{teacher_id}"),
            Button(text="🗑 Удалить", callback_data=f"admin_del_ask:{teacher_id}"),
        ])
    buttons.append([Button(text="📋 Все преподаватели", callback_data="list_all")])
    buttons.append([Button(text="⬅️ В меню", callback_data="menu")])
    return buttons


def _back_button() -> list[list[Button]]:
    return [[Button(text="⬅️ В меню", callback_data="menu")]]


def _access_denied(user_id: int | str) -> BotResponse:
    return BotResponse(
        text=(
            "⛔ Нет доступа. Эта команда только для администраторов.\n\n"
            f"Твой ID: {user_id}\n"
            "Чтобы выдать права, добавь этот ID в ADMIN_IDS в файле .env и перезапусти бота."
        ),
        buttons=_back_button(),
    )


def _format_message_template(t: Teacher) -> str:
    full_name = t.full_name.strip()
    return (
        "📝 Шаблон сообщения:\n"
        f"Здравствуйте, {full_name}, пишу вам по поводу (написать свою причину).\n\n"
        "С уважением, студент группы (написать группу), (своё ФИО)"
    )


def _format_teacher(t: Teacher, include_template: bool = True) -> str:
    lines = [
        f"👤 {t.full_name}",
        f"🆔 ID: {t.id}",
    ]
    department = t.department.strip()
    if department:
        lines.append(f"🏛 Кафедра: {department}")
    lines.append(f"🔗 MAX: {t.max_link}")
    if t.note:
        lines.append(f"📚 Предметы: {t.note}")
    text = "\n".join(lines)
    if include_template:
        text = f"{text}\n\n{_format_message_template(t)}"
    return text


def _add_step_prompt(step: str) -> BotResponse:
    if step == "full_name":
        return BotResponse(
            text="➕ Добавление преподавателя\n\nШаг 1/4. Введи ФИО преподавателя:",
            buttons=[[Button(text="❌ Отмена", callback_data="admin_cancel")]],
        )
    if step == "max_link":
        return BotResponse(
            text="Шаг 2/4. Введи ссылку (или заглушку) на MAX:",
            buttons=[[Button(text="❌ Отмена", callback_data="admin_cancel")]],
        )
    if step == "department":
        return BotResponse(
            text="Шаг 3/4. Введи кафедру (или нажми «Пропустить»):",
            buttons=[
                [Button(text="⏭ Пропустить", callback_data="admin_skip")],
                [Button(text="❌ Отмена", callback_data="admin_cancel")],
            ],
        )
    return BotResponse(
        text="Шаг 4/4. Введи предметы (или нажми «Пропустить»):",
        buttons=[
            [Button(text="⏭ Пропустить", callback_data="admin_skip")],
            [Button(text="❌ Отмена", callback_data="admin_cancel")],
        ],
    )


def _finish_add(user_id: int | str, data: dict) -> BotResponse:
    _clear_state(user_id)
    teacher = add_teacher(
        data.get("full_name", ""),
        data.get("max_link", ""),
        data.get("department", ""),
        data.get("note", ""),
    )
    return BotResponse(
        text=f"✅ Преподаватель добавлен!\n\n{_format_teacher(teacher)}",
        buttons=_teacher_card_buttons(teacher.id, admin=True),
    )


def handle_start(user_name: str, user_id: int | str = "") -> BotResponse:
    _clear_state(user_id)
    name = user_name or "друг"
    admin = is_admin(user_id)
    return BotResponse(
        text=(
            f"Привет, {name}!\n\n"
            "Просто напиши фамилию преподавателя (или кафедру/предмет) — "
            "я найду его контакт и выдам ссылку на MAX."
        ),
        buttons=_main_menu_buttons(admin),
    )


def handle_myid(user_id: int | str) -> BotResponse:
    admin = is_admin(user_id)
    status = (
        "Статус: Администратор ✅"
        if admin
        else "Чтобы выдать права, добавь этот ID в ADMIN_IDS в файле .env и перезапусти бота."
    )
    return BotResponse(
        text=f"🆔 Твой ID: {user_id}\n{status}",
        buttons=_back_button(),
    )


def handle_admin(user_id: int | str) -> BotResponse:
    _clear_state(user_id)
    if not is_admin(user_id):
        return _access_denied(user_id)

    total = len(list_teachers())
    return BotResponse(
        text=(
            "🛠 Админ-панель\n\n"
            f"Преподавателей в базе: {total}\n"
            "Выбери действие (или просто напиши фамилию для поиска и редактирования):"
        ),
        buttons=_admin_menu_buttons(),
    )


def handle_list(user_id: int | str = "") -> BotResponse:
    _clear_state(user_id)
    teachers = list_teachers()
    if not teachers:
        buttons = (
            [[Button(text="➕ Добавить преподавателя", callback_data="admin_add")]]
            if is_admin(user_id)
            else []
        )
        buttons.append([Button(text="⬅️ В меню", callback_data="menu")])
        return BotResponse(
            text="База преподавателей пока пуста.",
            buttons=buttons,
        )

    buttons = [
        [Button(text=t.full_name, callback_data=f"teacher:{t.id}")]
        for t in teachers
    ]
    if is_admin(user_id):
        buttons.append([Button(text="➕ Добавить преподавателя", callback_data="admin_add")])
    buttons.append([Button(text="⬅️ В меню", callback_data="menu")])
    return BotResponse(
        text=f"📋 Всего преподавателей в базе: {len(teachers)}\nВыбери нужного:",
        buttons=buttons,
    )


def handle_text(text: str, user_name: str, user_id: int | str = "") -> BotResponse:
    value = text.strip()
    if not value:
        return handle_start(user_name, user_id)

    uid = str(user_id)
    state = _USER_STATES.get(uid)
    if state and is_admin(user_id):
        if state["action"] == "add":
            step = state["step"]
            data = state["data"]
            data[step] = value

            if step == "full_name":
                state["step"] = "max_link"
                return _add_step_prompt("max_link")
            if step == "max_link":
                state["step"] = "department"
                return _add_step_prompt("department")
            if step == "department":
                state["step"] = "note"
                return _add_step_prompt("note")
            return _finish_add(user_id, data)

        if state["action"] == "edit":
            teacher_id = state["teacher_id"]
            field = state["field"]
            _clear_state(user_id)
            teacher = update_teacher(teacher_id, **{field: value})
            if not teacher:
                return BotResponse(
                    text="Преподаватель не найден (возможно, уже удалён).",
                    buttons=_back_and_list_buttons(),
                )
            return BotResponse(
                text=f"✅ Обновлено!\n\n{_format_teacher(teacher)}",
                buttons=_teacher_card_buttons(teacher.id, admin=True),
            )

    results = search_teachers(value)
    if not results:
        return BotResponse(
            text=(
                f"По запросу «{value}» никого не нашёл.\n"
                "Проверь написание фамилии или посмотри весь список."
            ),
            buttons=_back_and_list_buttons(),
        )

    if len(results) == 1:
        t = results[0]
        return BotResponse(
            text=_format_teacher(t),
            buttons=_teacher_card_buttons(t.id, admin=is_admin(user_id)),
        )

    buttons = [
        [Button(text=t.full_name, callback_data=f"teacher:{t.id}")]
        for t in results
    ]
    buttons.append([Button(text="⬅️ В меню", callback_data="menu")])
    return BotResponse(
        text="Нашлось несколько преподавателей — выбери нужного:",
        buttons=buttons,
    )


def handle_callback(data: str, user_name: str, user_id: int | str = "") -> BotResponse:
    admin = is_admin(user_id)

    if data == "menu":
        return handle_start(user_name, user_id)

    if data == "list_all":
        return handle_list(user_id)

    if data == "admin_menu":
        return handle_admin(user_id)

    if data == "admin_cancel":
        _clear_state(user_id)
        return handle_admin(user_id) if admin else handle_start(user_name, user_id)

    if data == "admin_add":
        if not admin:
            return _access_denied(user_id)
        _USER_STATES[str(user_id)] = {"action": "add", "step": "full_name", "data": {}}
        return _add_step_prompt("full_name")

    if data == "admin_skip":
        if not admin:
            return _access_denied(user_id)
        state = _USER_STATES.get(str(user_id))
        if not state or state.get("action") != "add":
            return handle_admin(user_id)
        step = state["step"]
        if step == "department":
            state["data"]["department"] = ""
            state["step"] = "note"
            return _add_step_prompt("note")
        if step == "note":
            state["data"]["note"] = ""
            return _finish_add(user_id, state["data"])
        return _add_step_prompt(step)

    if data == "admin_clear_field":
        if not admin:
            return _access_denied(user_id)
        state = _USER_STATES.get(str(user_id))
        if not state or state.get("action") != "edit":
            return handle_admin(user_id)
        teacher_id = state["teacher_id"]
        field = state["field"]
        _clear_state(user_id)
        teacher = update_teacher(teacher_id, **{field: ""})
        if not teacher:
            return BotResponse(
                text="Преподаватель не найден (возможно, уже удалён).",
                buttons=_back_and_list_buttons(),
            )
        return BotResponse(
            text=f"✅ Поле очищено!\n\n{_format_teacher(teacher)}",
            buttons=_teacher_card_buttons(teacher.id, admin=True),
        )

    if data.startswith("admin_edit:"):
        if not admin:
            return _access_denied(user_id)
        raw_id = data.split(":", 1)[1]
        if raw_id.isdigit():
            teacher = get_teacher(int(raw_id))
            if teacher:
                alias_line = (
                    f"\n🏷 Синонимы поиска: {teacher.aliases}"
                    if teacher.aliases
                    else ""
                )
                return BotResponse(
                    text=f"✏️ Что изменить?\n\n{_format_teacher(teacher, include_template=False)}{alias_line}",
                    buttons=[
                        [
                            Button(text="👤 ФИО", callback_data=f"admin_edit_field:{teacher.id}:full_name"),
                            Button(text="🔗 MAX", callback_data=f"admin_edit_field:{teacher.id}:max_link"),
                        ],
                        [
                            Button(text="🏛 Кафедра", callback_data=f"admin_edit_field:{teacher.id}:department"),
                            Button(text="📚 Предметы", callback_data=f"admin_edit_field:{teacher.id}:note"),
                        ],
                        [Button(text="🏷 Синонимы поиска", callback_data=f"admin_edit_field:{teacher.id}:aliases")],
                        [Button(text="⬅️ К карточке", callback_data=f"teacher:{teacher.id}")],
                    ],
                )
        return BotResponse(
            text="Этот преподаватель не найден (возможно, уже удалён).",
            buttons=_back_and_list_buttons(),
        )

    if data.startswith("admin_edit_field:"):
        if not admin:
            return _access_denied(user_id)
        parts = data.split(":")
        if len(parts) == 3 and parts[1].isdigit() and parts[2] in _FIELD_LABELS:
            teacher_id = int(parts[1])
            field = parts[2]
            teacher = get_teacher(teacher_id)
            if not teacher:
                return BotResponse(
                    text="Преподаватель не найден (возможно, уже удалён).",
                    buttons=_back_and_list_buttons(),
                )
            _USER_STATES[str(user_id)] = {
                "action": "edit",
                "teacher_id": teacher_id,
                "field": field,
            }
            buttons: list[list[Button]] = []
            if field in _OPTIONAL_FIELDS:
                buttons.append([Button(text="🧹 Очистить поле", callback_data="admin_clear_field")])
            buttons.append([Button(text="❌ Отмена", callback_data="admin_cancel")])
            return BotResponse(
                text=f"✏️ {teacher.full_name}\n\nВведи новое значение ({_FIELD_LABELS[field]}):",
                buttons=buttons,
            )
        return handle_admin(user_id)

    if data.startswith("admin_del_ask:"):
        if not admin:
            return _access_denied(user_id)
        raw_id = data.split(":", 1)[1]
        if raw_id.isdigit():
            teacher = get_teacher(int(raw_id))
            if teacher:
                return BotResponse(
                    text=f"🗑 Точно удалить преподавателя?\n\n{_format_teacher(teacher, include_template=False)}",
                    buttons=[
                        [Button(text="✅ Да, удалить", callback_data=f"admin_del_yes:{teacher.id}")],
                        [Button(text="❌ Отмена", callback_data=f"teacher:{teacher.id}")],
                    ],
                )
        return BotResponse(
            text="Этот преподаватель не найден (возможно, уже удалён).",
            buttons=_back_and_list_buttons(),
        )

    if data.startswith("admin_del_yes:"):
        if not admin:
            return _access_denied(user_id)
        raw_id = data.split(":", 1)[1]
        if raw_id.isdigit() and delete_teacher(int(raw_id)):
            return BotResponse(
                text=f"🗑 Преподаватель с ID {raw_id} удалён.",
                buttons=[
                    [Button(text="📋 Все преподаватели", callback_data="list_all")],
                    [Button(text="🛠 Админ-панель", callback_data="admin_menu")],
                ],
            )
        return BotResponse(
            text="Этот преподаватель не найден (возможно, уже удалён).",
            buttons=_back_and_list_buttons(),
        )

    if data.startswith("teacher:"):
        raw_id = data.split(":", 1)[1]
        if raw_id.isdigit():
            teacher = get_teacher(int(raw_id))
            if teacher:
                return BotResponse(
                    text=_format_teacher(teacher),
                    buttons=_teacher_card_buttons(teacher.id, admin=admin),
                )
        return BotResponse(
            text="Этот преподаватель не найден (возможно, уже удалён).",
            buttons=_back_and_list_buttons(),
        )

    return BotResponse(
        text=f"Неизвестная кнопка: {data}",
        buttons=_back_button(),
    )


def handle_add(args_text: str, user_id: int | str = "") -> BotResponse:
    if not is_admin(user_id):
        return _access_denied(user_id)

    parts = [p.strip() for p in args_text.split("|")]
    if len(parts) < 2 or not parts[0] or not parts[1]:
        return BotResponse(
            text=(
                "Неверный формат. Используй:\n"
                "/add ФИО | ссылка_на_MAX | кафедра | предметы\n\n"
                "Или нажми «➕ Добавить преподавателя» в /admin — там по шагам."
            ),
            buttons=[[Button(text="🛠 Админ-панель", callback_data="admin_menu")]],
        )

    full_name = parts[0]
    max_link = parts[1]
    department = parts[2] if len(parts) > 2 else ""
    note = parts[3] if len(parts) > 3 else ""

    teacher = add_teacher(full_name, max_link, department, note)
    return BotResponse(
        text=f"✅ Преподаватель добавлен!\n\n{_format_teacher(teacher)}",
        buttons=_teacher_card_buttons(teacher.id, admin=True),
    )


def handle_delete(args_text: str, user_id: int | str = "") -> BotResponse:
    if not is_admin(user_id):
        return _access_denied(user_id)

    raw = args_text.strip()
    if not raw.isdigit():
        return BotResponse(
            text="Укажи числовой ID. Пример: /del 1\nID можно посмотреть через /list.",
            buttons=_back_and_list_buttons(),
        )

    teacher_id = int(raw)
    if delete_teacher(teacher_id):
        return BotResponse(
            text=f"🗑 Преподаватель с ID {teacher_id} удалён.",
            buttons=_back_and_list_buttons(),
        )
    return BotResponse(
        text=f"Преподаватель с ID {teacher_id} не найден.",
        buttons=_back_and_list_buttons(),
    )
