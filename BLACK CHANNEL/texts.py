from typing import TypedDict, NotRequired

class ButtonConfig(TypedDict):
    label: str
    style: str
    custom_id: str

class EmbedConfig(TypedDict):
    title: str
    description: str
    color: int
    buttons: list[ButtonConfig]

CHANNEL_EMBEDS: dict[str, EmbedConfig] = {
    "reports": {
        "title": "Репорт",
        "description": (
            "Вы можете связаться с модераторами при возникновении "
            "всевозможных проблем, начиная от обычных вопросов, заканчивая жалобами на пользователей."
        ),
        "color": 0xFFA500,
        "buttons": [
            {"label": "Связаться", "style": "primary", "custom_id": "create_report"},
            {"label": "Мои жалобы", "style": "secondary", "custom_id": "my_reports"}
        ]
    },
    "interviews": {
        "title": "Обзвон", 
        "description": (
            "Вы можете создать специальную категорию со всеми необходимыми каналами "
            "и требуемым функционалом для удобного проведения обзвонов."
        ),
        "color": 0x9370DB,
        "buttons": [
            {"label": "Создать обзвон", "style": "primary", "custom_id": "create_interview"}
        ]
    },
    "private_rooms": {
        "title": "🔒 Приватные комнаты",
        "description": (
            "Вы можете создать собственную приватную комнату с необходимым названием, "
            "а впоследствии гибко настроить в соответствии с имеющимся функционалом."
        ),
        "color": 0x20B2AA,
        "buttons": [
            {"label": "Создать приватную комнату", "style": "primary", "custom_id": "create_private_room"}
        ]
    }
}

REPORT_TEXTS: dict[str, str] = {
    "modal_title": "Создание репорта",
    "type_label": "Тип репорта", 
    "type_placeholder": "Выберите тип проблемы",
    "message_label": "Описание проблемы",
    "message_placeholder": "Подробно опишите вашу проблему...",
    "success_message": "✅ Ваш репорт успешно отправлен модераторам!",
    "report_title": "📋 Новый репорт",
    "report_field_message": "Описание"
}

INTERVIEW_TEXTS: dict[str, str] = {
    "modal_title": "Создание обзвона",
    "name_label": "Название обзвона",
    "name_placeholder": "Введите название для обзвона...",
    "success_message": "✅ Обзвон '{name}' успешно создан!",
    "interview_title": "🎯 Обзвон создан",
    "voice_channels_field": "Голосовые каналы",
    "text_channel_field": "Текстовый канал", 
    "voice_channels_list": "✅ Ожидание обзвона\n✅ Обзвон\n✅ Ожидание итогов",
    "text_channel_value": "✅ Настройки обзвона",
    "no_permission": "❌ У вас недостаточно прав для создания обзвона"
}

PRIVATE_ROOM_TEXTS: dict[str, str] = {
    "modal_title": "Создание приватной комнаты",
    "name_label": "Название комнаты", 
    "name_placeholder": "Введите название для вашей приватной комнаты...",
    "success_message": "✅ Приватная комната создана!",
    "room_created_title": "🔒 Приватная комната создана",
    "available_commands": "Управление комнатой",
    "select_placeholder": "🎛️ Выберите действие для настройки комнаты...",
    "not_owner_error": "❌ Только владелец комнаты может выполнять это действие",
    "room_not_found": "❌ Приватная комната не найдена",
    "user_not_found": "❌ Пользователь не найден",
    "user_not_in_room": "❌ Пользователь не находится в вашей комнате",
    "room_closed": "🔒 Комната закрыта для всех",
    "room_opened": "🔓 Комната открыта для всех", 
    "limit_set": "✅ Лимит пользователей установлен",
    "access_granted": "✅ Доступ выдан пользователю",
    "access_revoked": "✅ Доступ забран у пользователя",
    "mic_muted": "✅ Микрофон отключен у пользователя",
    "mic_unmuted": "✅ Микрофон включен у пользователя", 
    "user_kicked": "✅ Пользователь выгнан из комнаты",
    "owner_changed": "✅ Новый владелец назначен",
    "room_deleted": "🗑️ Комната удалена",
    "delete_confirm": "⚠️ Вы уверены, что хотите удалить приватную комнату? Это действие нельзя отменить!"
}

GENERAL_TEXTS: dict[str, str] = {
    "footer_user_id": "ID пользователя: {id}",
    "error_generic": "❌ Произошла ошибка",
    "no_permission": "❌ У вас недостаточно прав для выполнения этого действия",
    "feature_in_development": "🛠️ Функция в разработке"
}
