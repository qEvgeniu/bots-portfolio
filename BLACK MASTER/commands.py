import asyncio
import discord
from discord.ext import commands
from discord import app_commands
import logging
from database import Database
from config import EMBEDS, SERVER_TYPES

logger = logging.getLogger(__name__)

class BotCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = Database()

    async def check_permissions(self, interaction: discord.Interaction) -> bool:
        """Проверка прав пользователя на использование команд"""
        if interaction.user.guild_permissions.administrator:
            return True
        
        allowed_roles = await self.db.get_allowed_roles(str(interaction.guild.id))
        if not allowed_roles:
            return False
        
        user_roles = [str(role.id) for role in interaction.user.roles]
        return any(role_id in user_roles for role_id in allowed_roles)

    server_group = app_commands.Group(name="server", description="Команды управления серверами")

    @server_group.command(name="add", description="Привязывает сервер к базе данных")
    @app_commands.describe(
        server_number="Номер сервера",
        discord_id="Discord ID сервера"
    )
    async def add_server(self, interaction: discord.Interaction, server_number: int, discord_id: str):
        """Привязывает сервер к базе данных"""
        await interaction.response.defer(ephemeral=True)
        
        if not await self.check_permissions(interaction):
            embed = discord.Embed(
                title="❌ Ошибка",
                description="У вас недостаточно прав для использования этой команды!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        try:
            if not discord_id.isdigit():
                embed = discord.Embed(
                    title="❌ Ошибка",
                    description="Неверный формат Discord ID!",
                    color=0xe74c3c
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            success = await self.db.add_server(server_number, discord_id)
            if success:
                embed = discord.Embed(
                    title="✅ Успех",
                    description=f"Сервер #{server_number} успешно привязан к Discord ID: {discord_id}",
                    color=0x2ecc71
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                embed = discord.Embed(
                    title="❌ Ошибка",
                    description="Сервер с таким номером или Discord ID уже существует!",
                    color=0xe74c3c
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Error in add_server: {e}")
            embed = discord.Embed(
                title="❌ Ошибка",
                description="Произошла ошибка при выполнении команды!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    @server_group.command(name="set_channel", description="Установить канал для отправки сообщений")
    @app_commands.describe(
        server_number="Номер сервера",
        channel_type="Тип канала",
        channel_id="ID канала Discord"
    )
    @app_commands.choices(channel_type=[
        app_commands.Choice(name="Правила (rules)", value="rules"),
        app_commands.Choice(name="Модерация (moderation)", value="moderation")
    ])
    async def set_channel(self, interaction: discord.Interaction, server_number: int, channel_type: app_commands.Choice[str], channel_id: str):
        """Устанавливает канал для отправки сообщений"""
        await interaction.response.defer(ephemeral=True)
        
        if not await self.check_permissions(interaction):
            embed = discord.Embed(
                title="❌ Ошибка",
                description="У вас недостаточно прав для использования этой команды!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        try:
            channel_type_value = channel_type.value
            
            if not channel_id.isdigit():
                embed = discord.Embed(
                    title="❌ Ошибка",
                    description="Неверный формат Channel ID! Должен содержать только цифры.",
                    color=0xe74c3c
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            server_info = await self.db.get_server_by_number(server_number)
            if not server_info:
                embed = discord.Embed(
                    title="❌ Ошибка",
                    description=f"Сервер с номером #{server_number} не найден!",
                    color=0xe74c3c
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            discord_id = server_info[1]
            guild = self.bot.get_guild(int(discord_id))
            if not guild:
                embed = discord.Embed(
                    title="❌ Ошибка",
                    description="Не удалось найти сервер в кэше бота!",
                    color=0xe74c3c
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            channel = guild.get_channel(int(channel_id))
            if not channel:
                embed = discord.Embed(
                    title="❌ Ошибка",
                    description=f"Канал с ID {channel_id} не найден на сервере {guild.name}!",
                    color=0xe74c3c
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            if not channel.permissions_for(guild.me).send_messages:
                embed = discord.Embed(
                    title="❌ Ошибка",
                    description=f"У бота нет прав на отправку сообщений в канал {channel.mention}!",
                    color=0xe74c3c
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            success = await self.db.add_channel(server_number, channel_type_value, channel_id)
            if success:
                embed = discord.Embed(
                    title="✅ Успех",
                    description=f"Канал {channel.mention} установлен для сервера #{server_number} (тип: {channel_type_value})",
                    color=0x2ecc71
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                embed = discord.Embed(
                    title="❌ Ошибка",
                    description="Произошла ошибка при сохранении в базу данных!",
                    color=0xe74c3c
                )
                await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            logger.error(f"Error in set_channel: {e}")
            embed = discord.Embed(
                title="❌ Ошибка",
                description=f"Произошла ошибка при выполнении команды: {str(e)}",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    @app_commands.command(name="resend_messages", description="Отправить сообщения на сервера по типам")
    async def resend_messages(self, interaction: discord.Interaction):
        """Отправляет сообщения на сервера в соответствующие каналы"""
        await interaction.response.defer(ephemeral=True)
        
        if not await self.check_permissions(interaction):
            embed = discord.Embed(
                title="❌ Ошибка",
                description="У вас недостаточно прав для использования этой команды!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        try:
            total_sent = 0
            total_failed = 0

            servers = await self.db.get_all_servers()
            
            for server in servers:
                server_number, discord_id, server_type, _ = server
                
                try:
                    guild = self.bot.get_guild(int(discord_id))
                    if not guild:
                        logger.warning(f"Server {discord_id} not found")
                        total_failed += 1
                        continue

                    if server_type in ['GAMES', 'ODS']:
                        rules_channel = await self.db.get_server_channel_by_type(server_number, 'rules')
                        if rules_channel:
                            success = await self._send_rules_to_channel(guild, rules_channel[3])
                            if success:
                                logger.info(f"Sent rules to server #{server_number}")
                                total_sent += 1
                            else:
                                total_failed += 1
                        else:
                            logger.warning(f"No rules channel set for server #{server_number}")
                            total_failed += 1

                    if server_type == 'ODS':
                        moderation_channel = await self.db.get_server_channel_by_type(server_number, 'moderation')
                        if moderation_channel:
                            success = await self._send_moderation_to_channel(guild, moderation_channel[3])
                            if success:
                                logger.info(f"Sent moderation rules to server #{server_number}")
                                total_sent += 1
                            else:
                                total_failed += 1
                        else:
                            logger.warning(f"No moderation channel set for server #{server_number}")
                            total_failed += 1

                except Exception as e:
                    logger.error(f"Error sending messages to server #{server_number}: {e}")
                    total_failed += 1

            embed = discord.Embed(
                title="✅ Рассылка завершена",
                description=f"• Успешно: {total_sent} сообщений\n• Ошибки: {total_failed} сообщений",
                color=0x2ecc71
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            logger.error(f"Error in resend_messages: {e}")
            embed = discord.Embed(
                title="❌ Ошибка",
                description="Произошла ошибка при выполнении команды!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    async def _send_rules_to_channel(self, guild: discord.Guild, channel_id: str):
        """Отправляет правила в указанный канал"""
        try:
            channel = guild.get_channel(int(channel_id))
            if not channel:
                logger.error(f"Channel {channel_id} not found in guild {guild.name}")
                return False

            await self._clear_channel(channel)

            await channel.send(embed=EMBEDS['GAMES_ODS_COMMON'])
            await channel.send(embed=EMBEDS['GAMES_ODS_COMMON_PART1'])
            await channel.send(embed=EMBEDS['GAMES_ODS_COMMON_PART2'])
            await channel.send(embed=EMBEDS['GAMES_ODS_COMMON_PART3'])
            await channel.send(embed=EMBEDS['GAMES_ODS_COMMON_PART4'])
            await channel.send(embed=EMBEDS['GAMES_ODS_COMMON_PART5'])
        
            return True
        
        except Exception as e:
            logger.error(f"Error sending rules to channel {channel_id}: {e}")
            return False

    async def _send_moderation_to_channel(self, guild: discord.Guild, channel_id: str):
        """Отправляет правила модерации в указанный канал"""
        try:
            channel = guild.get_channel(int(channel_id))
            if not channel:
                logger.error(f"Channel {channel_id} not found in guild {guild.name}")
                return False

            await self._clear_channel(channel)

            await channel.send(embed=EMBEDS['ODS_ONLY_PART1'])
            await channel.send(embed=EMBEDS['ODS_ONLY_PART2'])
            
            return True
            
        except Exception as e:
            logger.error(f"Error sending moderation rules to channel {channel_id}: {e}")
            return False

    async def _clear_channel(self, channel: discord.TextChannel):
        """Очищает канал от предыдущих сообщений бота"""
        try:
            async for message in channel.history(limit=100):
                if message.author == self.bot.user:
                    await message.delete()
                    await asyncio.sleep(0.5)
        except Exception as e:
            logger.warning(f"Could not clear channel {channel.name}: {e}")

    @server_group.command(name="set_type", description="Установить тип для сервера")
    @app_commands.describe(
        discord_id="Discord ID сервера",
        server_type="Тип сервера"
    )
    @app_commands.choices(server_type=[
        app_commands.Choice(name="ODS", value="ODS"),
        app_commands.Choice(name="GAMES", value="GAMES")
    ])
    async def set_type(self, interaction: discord.Interaction, discord_id: str, server_type: app_commands.Choice[str]):
        """Устанавливает тип для сервера"""
        await interaction.response.defer(ephemeral=True)
        
        if not await self.check_permissions(interaction):
            embed = discord.Embed(
                title="❌ Ошибка",
                description="У вас недостаточно прав для использования этой команды!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        try:
            server_type_value = server_type.value
            
            server_info = await self.db.get_server_by_discord_id(discord_id)
            if not server_info:
                embed = discord.Embed(
                    title="❌ Ошибка",
                    description="Сервер с указанным Discord ID не найден!",
                    color=0xe74c3c
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            await self.db.set_server_type(discord_id, server_type_value)
            embed = discord.Embed(
                title="✅ Успех",
                description=f"Тип сервера {discord_id} установлен на: {server_type_value}",
                color=0x2ecc71
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            logger.error(f"Error in set_type: {e}")
            embed = discord.Embed(
                title="❌ Ошибка",
                description="Произошла ошибка при выполнении команды!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    @server_group.command(name="set_main", description="Установить главный сервер для логов")
    @app_commands.describe(
        discord_id="Discord ID сервера",
        permission_group_id="ID группы разрешений"
    )
    async def set_permission_group_id(self, interaction: discord.Interaction, discord_id: str, permission_group_id: str):
        """Устанавливает главный сервер для логов"""
        await interaction.response.defer(ephemeral=True)
        
        if not await self.check_permissions(interaction):
            embed = discord.Embed(
                title="❌ Ошибка",
                description="У вас недостаточно прав для использования этой команды!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        try:
            server_info = await self.db.get_server_by_discord_id(discord_id)
            if not server_info:
                embed = discord.Embed(
                    title="❌ Ошибка",
                    description="Сервер с указанным Discord ID не найден!",
                    color=0xe74c3c
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            await self.db.set_permission_group_id(discord_id, permission_group_id)
            embed = discord.Embed(
                title="✅ Успех",
                description=f"Главный сервер установлен: {discord_id}",
                color=0x2ecc71
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            logger.error(f"Error in set_permission_group_id: {e}")
            embed = discord.Embed(
                title="❌ Ошибка",
                description="Произошла ошибка при выполнении команды!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    @server_group.command(name="list", description="Показать список всех серверов")
    async def list_servers(self, interaction: discord.Interaction):
        """Показывает список всех серверов в базе данных"""
        await interaction.response.defer(ephemeral=True)
        
        if not await self.check_permissions(interaction):
            embed = discord.Embed(
                title="❌ Ошибка",
                description="У вас недостаточно прав для использования этой команды!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        try:
            servers = await self.db.get_all_servers()
            if not servers:
                embed = discord.Embed(
                    title="❌ Ошибка",
                    description="В базе данных нет серверов!",
                    color=0xe74c3c
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            server_list = []
            for server in servers:
                server_number, discord_id, server_type, permission_group_id = server
                status = "✅" if self.bot.get_guild(int(discord_id)) else "❌"
                
                channels = await self.db.get_server_channels(server_number)
                channel_info = []
                for channel in channels:
                    channel_info.append(f"{channel[2]}:{channel[3]}")
                
                channels_str = ", ".join(channel_info) if channel_info else "нет каналов"
                
                server_list.append(
                    f"**#{server_number}** - `{discord_id}` - {server_type} - {status}\n   Каналы: {channels_str}"
                )

            embed = discord.Embed(
                title="📋 Список серверов",
                description="\n".join(server_list),
                color=0x3498db
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            logger.error(f"Error in list_servers: {e}")
            embed = discord.Embed(
                title="❌ Ошибка",
                description="Произошла ошибка при получении списка серверов!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    @server_group.command(name="add_role", description="Добавить роль для управления ботом")
    @app_commands.describe(role="Роль для добавления")
    async def add_role(self, interaction: discord.Interaction, role: discord.Role):
        """Добавляет роль для управления ботом"""
        await interaction.response.defer(ephemeral=True)
        
        if not interaction.user.guild_permissions.administrator:
            embed = discord.Embed(
                title="❌ Ошибка",
                description="Только администраторы могут управлять ролями!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        try:
            success = await self.db.add_allowed_role(str(interaction.guild.id), str(role.id))
            if success:
                embed = discord.Embed(
                    title="✅ Успех",
                    description=f"Роль {role.mention} добавлена для управления ботом",
                    color=0x2ecc71
                )
            else:
                embed = discord.Embed(
                    title="ℹ️ Информация",
                    description=f"Роль {role.mention} уже была добавлена ранее",
                    color=0xf39c12
                )
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in add_role: {e}")
            embed = discord.Embed(
                title="❌ Ошибка",
                description="Произошла ошибка при добавлении роли!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    @server_group.command(name="remove_role", description="Удалить роль из управления ботом")
    @app_commands.describe(role="Роль для удаления")
    async def remove_role(self, interaction: discord.Interaction, role: discord.Role):
        """Удаляет роль из управления ботом"""
        await interaction.response.defer(ephemeral=True)
        
        if not interaction.user.guild_permissions.administrator:
            embed = discord.Embed(
                title="❌ Ошибка",
                description="Только администраторы могут управлять ролями!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        try:
            await self.db.remove_allowed_role(str(interaction.guild.id), str(role.id))
            embed = discord.Embed(
                title="✅ Успех",
                description=f"Роль {role.mention} удалена из управления ботом",
                color=0x2ecc71
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in remove_role: {e}")
            embed = discord.Embed(
                title="❌ Ошибка",
                description="Произошла ошибка при удалении роли!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    @server_group.command(name="list_roles", description="Показать список разрешенных ролей")
    async def list_roles(self, interaction: discord.Interaction):
        """Показывает список разрешенных ролей"""
        await interaction.response.defer(ephemeral=True)
        
        try:
            allowed_roles = await self.db.get_allowed_roles(str(interaction.guild.id))
            if not allowed_roles:
                embed = discord.Embed(
                    title="📋 Разрешенные роли",
                    description="Нет разрешенных ролей. Только администраторы могут использовать команды.",
                    color=0x3498db
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            roles_list = []
            for role_id in allowed_roles:
                role = interaction.guild.get_role(int(role_id))
                if role:
                    roles_list.append(f"{role.mention} (`{role.id}`)")
                else:
                    roles_list.append(f"❌ Роль не найдена (`{role_id}`)")

            embed = discord.Embed(
                title="📋 Разрешенные роли",
                description="\n".join(roles_list),
                color=0x3498db
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            logger.error(f"Error in list_roles: {e}")
            embed = discord.Embed(
                title="❌ Ошибка",
                description="Произошла ошибка при получении списка ролей!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    @app_commands.command(name="sync", description="Синхронизировать команды бота")
    async def sync_commands(self, interaction: discord.Interaction):
        """Синхронизирует команды бота"""
        await interaction.response.defer(ephemeral=True)
        
        if not interaction.user.guild_permissions.administrator:
            embed = discord.Embed(
                title="❌ Ошибка",
                description="Только администраторы могут синхронизировать команды!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        try:
            synced = await self.bot.tree.sync()
            embed = discord.Embed(
                title="✅ Синхронизация завершена",
                description=f"Успешно синхронизировано {len(synced)} команд",
                color=0x2ecc71
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Error syncing commands: {e}")
            embed = discord.Embed(
                title="❌ Ошибка синхронизации",
                description=f"Произошла ошибка: {str(e)}",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    @app_commands.command(name="allsync", description="Глобальная синхронизация базы данных с ботами")
    async def all_sync(self, interaction: discord.Interaction):
        """Глобальная синхронизация базы данных с ботами"""
        await interaction.response.defer(ephemeral=True)
        
        if not interaction.user.guild_permissions.administrator:
            embed = discord.Embed(
                title="❌ Ошибка",
                description="Только администраторы могут выполнять глобальную синхронизацию!",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        try:
            synced = await self.bot.tree.sync()
            servers = await self.db.get_all_servers()
            online_servers = 0
            for server in servers:
                discord_id = server[1]
                if self.bot.get_guild(int(discord_id)):
                    online_servers += 1
            
            embed = discord.Embed(
                title="✅ Глобальная синхронизация завершена",
                description=(
                    f"• Синхронизировано команд: {len(synced)}\n"
                    f"• Серверов в базе: {len(servers)}\n"
                    f"• Онлайн серверов: {online_servers}"
                ),
                color=0x2ecc71
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in all_sync: {e}")
            embed = discord.Embed(
                title="❌ Ошибка синхронизации",
                description=f"Произошла ошибка: {str(e)}",
                color=0xe74c3c
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(BotCommands(bot))
