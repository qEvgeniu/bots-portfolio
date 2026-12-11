import discord
from discord.ext import commands
import config
from database import Database
from embeds import Embeds
import asyncio
from datetime import datetime

print("🚀 Запуск бота верификации...")

try:
    db = Database()
    print("База данных инициализирована")
except Exception as e:
    print(f"Ошибка инициализации базы данных: {e}")
    exit()

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

BOT_OWNER_ID = 1022144737303609507

class VerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="Получить доступ", style=discord.ButtonStyle.success, custom_id="verify_btn")
    async def verify_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await handle_verification(interaction)

async def send_log(guild, user, action, details=None, error=None):
    """Отправка лога в канал логирования"""
    try:
        settings = db.get_verification_settings(guild.id)
        if not settings or not settings['log_channel_id']:
            return
        
        log_channel = guild.get_channel(settings['log_channel_id'])
        if not log_channel:
            return
        
        if error:
            embed = Embeds.get_error_log_embed(user, action, error)
        else:
            embed = Embeds.get_log_embed(user, action, details)
        
        await log_channel.send(embed=embed)
    except Exception as e:
        print(f"Ошибка отправки лога: {e}")

async def handle_verification(interaction):
    """Обработка нажатия кнопки верификации"""
    guild = interaction.guild
    user = interaction.user
    
    settings = db.get_verification_settings(guild.id)
    
    if not settings:
        error_msg = "Система верификации не настроена. Используйте команду `!setup`"
        await interaction.response.send_message(
            embed=Embeds.get_error_embed(error_msg), 
            ephemeral=True
        )
        await send_log(guild, user, "Попытка верификации", error=error_msg)
        return
    
    role = guild.get_role(settings['role_id'])
    if not role:
        error_msg = "Роль верификации не найдена на сервере"
        await interaction.response.send_message(
            embed=Embeds.get_error_embed(error_msg), 
            ephemeral=True
        )
        await send_log(guild, user, "Попытка верификации", error=error_msg)
        return
    
    try:
        if role in user.roles:
            await interaction.response.send_message(
                embed=Embeds.get_already_verified_embed(), 
                ephemeral=True
            )
            db.add_verification_log(guild.id, user.id, str(user), "already_verified", "Уже имел роль")
            await send_log(guild, user, "Повторная верификация", "Пользователь уже имел роль")
        else:
            await user.add_roles(role)
            embed = discord.Embed(
                title="Верификация пройдена!",
                description=f"Вам выдана роль {role.mention}\n\nТеперь вам доступны все каналы сервера.",
                color=discord.Color.green()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
            db.add_verification_log(guild.id, user.id, str(user), "verified", f"Роль: {role.name}")
            await send_log(guild, user, "Успешная верификация", f"Выдана роль: {role.name}")
            
    except discord.Forbidden as e:
        error_msg = "Недостаточно прав для выдачи роли"
        await interaction.response.send_message(
            embed=Embeds.get_error_embed(error_msg), 
            ephemeral=True
        )
        db.add_verification_log(guild.id, user.id, str(user), "error", f"Ошибка прав: {str(e)}")
        await send_log(guild, user, "Ошибка верификации", error=error_msg)
    except Exception as e:
        error_msg = f"Произошла ошибка: {str(e)}"
        await interaction.response.send_message(
            embed=Embeds.get_error_embed(error_msg), 
            ephemeral=True
        )
        db.add_verification_log(guild.id, user.id, str(user), "error", f"Исключение: {str(e)}")
        await send_log(guild, user, "Ошибка верификации", error=error_msg)

@bot.event
async def on_ready():
    """Событие при запуске бота"""
    print(f' Бот {bot.user} успешно запущен!')
    print(f' Подключен к {len(bot.guilds)} серверам:')
    
    for guild in bot.guilds:
        settings = db.get_verification_settings(guild.id)
        if settings:
            role = guild.get_role(settings['role_id'])
            channel = guild.get_channel(settings['channel_id'])
            log_channel = guild.get_channel(settings['log_channel_id'])
            
            status = " Настроен" if role and channel else " Неполные настройки"
            log_status = "" if log_channel else ""
            
            print(f'   - {guild.name} (ID: {guild.id}) - {status} | Логи: {log_status}')
        else:
            print(f'   - {guild.name} (ID: {guild.id}) -  Не настроен')
    
    bot.add_view(VerificationView())
    
    activity = discord.Activity(type=discord.ActivityType.watching, name="верификацию")
    await bot.change_presence(activity=activity)

@bot.event
async def on_guild_join(guild):
    """Событие при добавлении бота на сервер"""
    print(f'Бот добавлен на сервер: {guild.name} (ID: {guild.id})')
    
    settings = db.get_verification_settings(guild.id)
    if settings:
        print(f'   - Настройки найдены в БД')
        
        role = guild.get_role(settings['role_id'])
        channel = guild.get_channel(settings['channel_id'])
        
        if role and channel:
            try:
                view = VerificationView()
                embed = Embeds.get_verification_embed()
                await channel.send(embed=embed, view=view)
                print(f'   - Сообщение верификации отправлено автоматически')
            except Exception as e:
                print(f'   - Ошибка отправки сообщения: {e}')
    else:
        print(f'   - Настроек в БД нет')
    
    for channel in guild.text_channels:
        if channel.permissions_for(guild.me).send_messages:
            embed = Embeds.get_welcome_embed(guild)
            await channel.send(embed=embed)
            break

@bot.command()
@commands.has_permissions(administrator=True)
async def setup(ctx, role: discord.Role, channel: discord.TextChannel, log_channel: discord.TextChannel = None):
    """Добавить сервер в базу данных и настроить верификацию"""
    try:
        success = db.set_verification_settings(
            ctx.guild.id, 
            role.id, 
            channel.id, 
            log_channel.id if log_channel else 0
        )
        
        if success:
            view = VerificationView()
            embed = Embeds.get_verification_embed()
            await channel.send(embed=embed, view=view)
            
            embed = discord.Embed(
                title="Сервер настроен!",
                description=f"**Роль:** {role.mention}\n**Канал верификации:** {channel.mention}\n**Канал логов:** {log_channel.mention if log_channel else 'Не указан'}",
                color=discord.Color.green()
            )
            await ctx.send(embed=embed)
            
            db.add_verification_log(ctx.guild.id, ctx.author.id, str(ctx.author), "setup", f"Роль: {role.name}, Канал: {channel.name}")
            if log_channel:
                await send_log(ctx.guild, ctx.author, "Настройка системы", f"Роль: {role.name}, Канал: {channel.name}")
                
        else:
            await ctx.send("Ошибка сохранения в базу данных")
            
    except Exception as e:
        await ctx.send(f"Ошибка: {str(e)}")

@bot.command()
@commands.has_permissions(administrator=True)
async def sync(ctx):
    """Обновление сообщения верификации"""
    settings = db.get_verification_settings(ctx.guild.id)
    
    if not settings:
        embed = Embeds.get_error_embed(
            "Сервер не настроен.\n\n"
            "Используйте команду:\n"
            "`!setup @роль #канал-верификации #канал-логов`"
        )
        await ctx.send(embed=embed)
        return
    
    role = ctx.guild.get_role(settings['role_id'])
    channel = ctx.guild.get_channel(settings['channel_id'])
    
    if not role:
        embed = Embeds.get_error_embed("Роль верификации не найдена на сервере")
        await ctx.send(embed=embed)
        return
    
    if not channel:
        embed = Embeds.get_error_embed("Канал верификации не найден на сервере")
        await ctx.send(embed=embed)
        return
    
    try:
        deleted_count = 0
        async for message in channel.history(limit=20):
            if message.author == bot.user:
                try:
                    await message.delete()
                    deleted_count += 1
                    await asyncio.sleep(0.5)
                except:
                    pass
        
        view = VerificationView()
        embed = Embeds.get_verification_embed()
        await channel.send(embed=embed, view=view)
        
        embed = discord.Embed(
            title="Сообщение верификации обновлено!",
            description=f"**Канал:** {channel.mention}\n**Роль:** {role.mention}\n**Удалено сообщений:** {deleted_count}",
            color=discord.Color.green()
        )
        await ctx.send(embed=embed)
        
        db.add_verification_log(ctx.guild.id, ctx.author.id, str(ctx.author), "sync", f"Канал: {channel.name}, Удалено: {deleted_count}")
        await send_log(ctx.guild, ctx.author, "Синхронизация верификации", f"Канал: {channel.name}, Удалено сообщений: {deleted_count}")
        
    except Exception as e:
        embed = Embeds.get_error_embed(f"Ошибка: {str(e)}")
        await ctx.send(embed=embed)

@bot.command()
@commands.has_permissions(administrator=True)
async def logs(ctx, limit: int = 10):
    """Просмотр логов верификации"""
    if limit > 20:
        limit = 20
    
    logs_data = db.get_server_logs(ctx.guild.id, limit)
    
    if not logs_data:
        embed = Embeds.get_error_embed("Логи верификации не найдены")
        await ctx.send(embed=embed)
        return
    
    embed = Embeds.get_logs_embed(logs_data, ctx.guild.name)
    await ctx.send(embed=embed)

@bot.command()
@commands.has_permissions(administrator=True)
async def serverinfo(ctx):
    """Информация о настройках сервера"""
    server_info = db.get_server_info(ctx.guild.id)
    
    if not server_info:
        embed = Embeds.get_error_embed("Сервер не настроен в базе данных")
        await ctx.send(embed=embed)
        return
    
    embed = Embeds.get_server_info_embed(server_info, ctx.guild)
    await ctx.send(embed=embed)

@bot.command()
async def gsync(ctx):
    """Глобальная синхронизация (только для владельца бота)"""
    if ctx.author.id != BOT_OWNER_ID:
        embed = Embeds.get_error_embed("Эта команда доступна только владельцу бота")
        await ctx.send(embed=embed)
        return
    
    all_servers = db.get_all_servers()
    
    if not all_servers:
        embed = Embeds.get_error_embed("В базе данных нет настроенных серверов")
        await ctx.send(embed=embed)
        return
    
    progress_embed = discord.Embed(
        title="Запущена глобальная синхронизация",
        description=f"Обработка {len(all_servers)} серверов...",
        color=discord.Color.blue()
    )
    progress_message = await ctx.send(embed=progress_embed)
    
    success_count = 0
    error_count = 0
    results = []
    
    for i, server in enumerate(all_servers, 1):
        guild = bot.get_guild(server['guild_id'])
        if not guild:
            results.append(f"Сервер {server['guild_id']} не найден")
            error_count += 1
            continue
        
        role = guild.get_role(server['role_id'])
        channel = guild.get_channel(server['channel_id'])
        
        if not role or not channel:
            results.append(f"{guild.name}: роль или канал не найдены")
            error_count += 1
            continue
        
        try:
            deleted_count = 0
            async for message in channel.history(limit=10):
                if message.author == bot.user:
                    try:
                        await message.delete()
                        deleted_count += 1
                    except:
                        pass
            
            view = VerificationView()
            embed = Embeds.get_verification_embed()
            await channel.send(embed=embed, view=view)
            
            results.append(f"{guild.name}: успешно (удалено: {deleted_count})")
            success_count += 1
            
        except Exception as e:
            results.append(f"{guild.name}: {str(e)}")
            error_count += 1
        
        if i % 3 == 0:
            progress_embed.description = f"Обработано: {i}/{len(all_servers)}\nУспешно: {success_count} | Ошибок: {error_count}"
            await progress_message.edit(embed=progress_embed)
    
    result_embed = discord.Embed(
        title="Результаты глобальной синхронизации",
        color=discord.Color.green() if error_count == 0 else discord.Color.orange()
    )
    result_embed.add_field(
        name="Статистика",
        value=f"**Всего серверов:** {len(all_servers)}\n**Успешно:** {success_count}\n**Ошибок:** {error_count}",
        inline=False
    )
    
    if results:
        result_text = "\n".join(results[:5])
        if len(results) > 5:
            result_text += f"\n... и еще {len(results) - 5} серверов"
        result_embed.add_field(name="Результаты", value=f"```{result_text}```", inline=False)
    
    await progress_message.edit(embed=result_embed)

@bot.event
async def on_command_error(ctx, error):
    """Обработка ошибок команд"""
    if isinstance(error, commands.MissingPermissions):
        embed = Embeds.get_error_embed("У вас недостаточно прав для использования этой команды.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = Embeds.get_error_embed("Недостаточно аргументов. Использование: `!setup @роль #канал-верификации #канал-логов`")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.BadArgument):
        embed = Embeds.get_error_embed("Неверные аргументы. Убедитесь что вы упомянули роль и канал правильно.")
        await ctx.send(embed=embed)
    else:
        print(f"Необработанная ошибка: {error}")

if __name__ == "__main__":
    if not config.Config.BOT_TOKEN or config.Config.BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("Токен бота не найден!")
        print("Создайте файл .env и укажите BOT_TOKEN=your_token")
        exit()
    
    print("Запуск бота...")
    try:
        bot.run(config.Config.BOT_TOKEN)
    except Exception as e:
        print(f"Ошибка запуска бота: {e}")
