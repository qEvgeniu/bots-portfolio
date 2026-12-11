import discord
from discord.ext import commands
import config
from database import db
import sys
import asyncio
import signal

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.dm_messages = True
intents.messages = True
intents.guilds = True

bot = commands.Bot(command_prefix='!', intents=intents)

def signal_handler(signum, frame):
    print("\n👋 Получен сигнал остановки...")
    asyncio.create_task(bot.close())
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

@bot.event
async def on_ready():
    print('=' * 50)
    print(f'✅ {config.BOT_NAME} v{config.BOT_VERSION} успешно запущен!')
    print(f'📊 Имя бота: {bot.user.name}')
    print(f'🆔 ID бота: {bot.user.id}')
    
    for guild in bot.guilds:
        me = guild.me
        if me.guild_permissions.kick_members:
            print(f'✅ Есть права на кик на сервере: {guild.name}')
        else:
            print(f'⚠️ НЕТ ПРАВ НА КИК на сервере: {guild.name}')
        
        if me.guild_permissions.send_messages:
            print(f'✅ Есть права на отправку сообщений на сервере: {guild.name}')
    
    print('=' * 50)
    print('\n📋 Доступные команды:')
    print('  !verify_panel - создать панель верификации (админ)')
    print('  !set_verify_channel #канал - установить канал верификации (админ)')
    print('  !set_code_channel #канал - установить канал для ввода кода (админ)')
    print('  !set_log_channel #канал - установить канал логов (админ)')
    print('  !add_email @пользователь email@example.com - добавить email (админ)')
    print('  !verify_status - проверить свой статус')
    print('\n' + '=' * 50)

@bot.event
async def on_command_error(ctx, error):
    """Обработка ошибок команд"""
    if isinstance(error, commands.MissingRole):
        embed = discord.Embed(
            title="❌ Нет прав",
            description=f"Для использования этой команды требуется роль `{config.ADMIN_ROLE}`",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title="❌ Не хватает аргументов",
            description=f"Правильное использование: `{ctx.prefix}{ctx.command.name} {ctx.command.signature}`",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
    else:
        print(f"Ошибка: {error}")
        embed = discord.Embed(
            title="❌ Ошибка",
            description=str(error),
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
      
async def load_extensions():
    try:
        await bot.load_extension('cogs.verification')
        print("✅ Модуль verification загружен")
    except Exception as e:
        print(f"❌ Ошибка загрузки модулей: {e}")
        raise

async def main():
    try:
        async with bot:
            await load_extensions()
            await bot.start(config.TOKEN)
    except discord.LoginFailure:
        print("\n❌ ОШИБКА АВТОРИЗАЦИИ!")
        print("Неверный токен бота. Проверьте config.py")
    except asyncio.CancelledError:
        print("\n👋 Бот остановлен")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
    finally:
        await bot.close()
        db.close()
        print("💾 База данных закрыта")

if __name__ == '__main__':
    print(f"""
    ╔════════════════════════════════════════╗
    ║     {config.BOT_NAME} v{config.BOT_VERSION}       ║
    ║     Система верификации по email       ║
    ╚════════════════════════════════════════╝
    """)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен")
    finally:
        print("💾 Завершение работы")
