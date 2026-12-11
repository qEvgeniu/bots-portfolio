import discord
from discord import Embed

def create_embed(title, description="", color=0x00ff00):
    embed = Embed(title=title, description=description, color=color)
    return embed

def error_embed(description):
    return create_embed("❌ Ошибка", description, 0xff0000)

def success_embed(description):
    return create_embed("✅ Успех", description, 0x00ff00)

def info_embed(description):
    return create_embed("ℹ️ Информация", description, 0x0099ff)

def format_money(amount):
    return f"{amount} 🪙"

def get_server_settings(db, guild_id):
    try:
        result = db.execute_query(
            "SELECT * FROM server_settings WHERE guild_id = ?",
            (guild_id,)
        )
        return result[0] if result else None
    except Exception as e:
        print(f"Ошибка при получении настроек сервера: {e}")
        return None
