import discord
from discord.ext import commands
from discord.ui import Button, View, Modal, TextInput
import random
import string
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from database import db
from config import VERIFICATION_ROLE, ADMIN_ROLE, EMAIL_ADDRESS, EMAIL_PASSWORD, SMTP_SERVER, SMTP_PORT, BOT_NAME

class CodeModal(Modal):
    def __init__(self, user_id, expected_code, code_channel, code_message):
        super().__init__(title="Введите код")
        self.user_id = user_id
        self.expected_code = expected_code
        self.code_channel = code_channel
        self.code_message = code_message
        
        self.code_input = TextInput(
            label="🔢 6-значный код из письма",
            placeholder="123456",
            required=True,
            max_length=6,
            min_length=6
        )
        self.add_item(self.code_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        if self.code_input.value == self.expected_code:
            role = discord.utils.get(interaction.guild.roles, name=VERIFICATION_ROLE)
            if not role:
                role = await interaction.guild.create_role(name=VERIFICATION_ROLE, color=discord.Color.green())
            await interaction.user.add_roles(role)
            
            email = db.get_user_email(self.user_id)
            db.verify_user(self.user_id, email)
            db.delete_temp_code(self.user_id)
            
            try:
                await self.code_message.delete()
            except:
                pass
            
            await interaction.response.send_message(f"✅ Верификация успешна! Добро пожаловать на сервер!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Неверный код. Попробуйте ещё раз.", ephemeral=True)

class CodeView(View):
    def __init__(self, user_id, code, code_channel, code_message):
        super().__init__(timeout=600)
        self.user_id = user_id
        self.code = code
        self.code_channel = code_channel
        self.code_message = code_message
    
    @discord.ui.button(label="🔢 Ввести код", style=discord.ButtonStyle.primary, emoji="✏️")
    async def enter_code(self, interaction: discord.Interaction, button: Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Это не ваша верификация", ephemeral=True)
            return
        
        temp = db.get_temp_code(self.user_id)
        if not temp:
            await interaction.response.send_message("❌ Срок действия кода истёк. Начните заново.", ephemeral=True)
            try:
                await self.code_message.delete()
            except:
                pass
            return
        
        await interaction.response.send_modal(CodeModal(self.user_id, self.code, self.code_channel, self.code_message))
    
    @discord.ui.button(label="❌ Отмена", style=discord.ButtonStyle.red, emoji="❌")
    async def cancel(self, interaction: discord.Interaction, button: Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Это не ваша верификация", ephemeral=True)
            return
        
        db.delete_temp_code(self.user_id)
        try:
            await self.code_message.delete()
        except:
            pass
        await interaction.response.send_message("❌ Верификация отменена", ephemeral=True)

class VerifyView(View):
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="📧 Начать верификацию", style=discord.ButtonStyle.green, emoji="📧")
    async def start_verify(self, interaction: discord.Interaction, button: Button):
        if db.is_verified(interaction.user.id):
            await interaction.response.send_message("✅ Вы уже верифицированы!", ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        
        email = db.get_user_email(interaction.user.id)
        
        if not email:
            embed = discord.Embed(
                title="❌ Доступ запрещён",
                description=f"**{interaction.user.display_name}**, ваш email не найден в базе данных.\n\n"
                           f"⚠️ Вы будете кикнуты с сервера.\n\n"
                           f"Для доступа на сервер ваш email должен быть заранее добавлен администратором.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            
            try:
                await interaction.user.kick(reason=f"Email не найден в базе данных")
                
                log_channel_id = db.get_config('log_channel_id')
                if log_channel_id:
                    log_channel = interaction.client.get_channel(int(log_channel_id))
                    if log_channel:
                        log_embed = discord.Embed(
                            title="🔨 Пользователь кикнут",
                            description=f"**Пользователь:** {interaction.user.mention}\n"
                                       f"**ID:** {interaction.user.id}\n"
                                       f"**Причина:** Email не найден в базе данных",
                            color=discord.Color.red()
                        )
                        await log_channel.send(embed=log_embed)
            except discord.Forbidden:
                await interaction.followup.send("⚠️ У бота нет прав на кик пользователя!", ephemeral=True)
            except Exception as e:
                print(f"Ошибка при кике: {e}")
            return
        
        code_channel_id = db.get_config('code_channel_id')
        if not code_channel_id:
            await interaction.followup.send("❌ Канал для ввода кода не настроен. Обратитесь к администратору.", ephemeral=True)
            return
        
        code_channel = interaction.client.get_channel(int(code_channel_id))
        if not code_channel:
            await interaction.followup.send("❌ Канал для ввода кода не найден.", ephemeral=True)
            return
        
        code = ''.join(random.choices(string.digits, k=6))
        
        try:
            msg = MIMEMultipart()
            msg['From'] = EMAIL_ADDRESS
            msg['To'] = email
            msg['Subject'] = f"{BOT_NAME} - Код верификации"
            msg.attach(MIMEText(f"Ваш код верификации: {code}\n\nКод действителен 10 минут.\n\nНажмите кнопку 'Ввести код' в канале для ввода кода.", 'plain', 'utf-8'))
            
            if SMTP_PORT == 465:
                server = smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT)
            else:
                server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
                server.starttls()
            
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.send_message(msg)
            server.quit()
            print(f"✅ Email отправлен на {email}")
            
            db.save_temp_code(interaction.user.id, email, code, 0)
            
            embed = discord.Embed(
                title=f"🔐 Верификация для {interaction.user.display_name}",
                description=f"**{interaction.user.mention}**, код отправлен на **{email}**\n\n"
                           f"✉️ Проверьте почту (папку Спам)\n"
                           f"⏰ Код действителен 10 минут\n\n"
                           f"**Нажмите кнопку ниже, чтобы ввести код**",
                color=discord.Color.blue()
            )
            embed.set_footer(text=f"{BOT_NAME} • Никому не сообщайте код")
            
            code_message = await code_channel.send(embed=embed)
            
            with db.cursor() as cursor:
                cursor.execute('UPDATE temp_codes SET code_message_id = ? WHERE user_id = ?', (code_message.id, interaction.user.id))
            
            view = CodeView(interaction.user.id, code, code_channel, code_message)
            await code_message.edit(view=view)
            
            log_channel_id = db.get_config('log_channel_id')
            if log_channel_id:
                log_channel = interaction.client.get_channel(int(log_channel_id))
                if log_channel:
                    log_embed = discord.Embed(
                        title="📧 Код отправлен",
                        description=f"**Пользователь:** {interaction.user.mention}\n"
                                   f"**Email:** {email}\n"
                                   f"**Код:** {code}",
                        color=discord.Color.blue()
                    )
                    await log_channel.send(embed=log_embed)
            
            await interaction.followup.send(
                f"✅ Код отправлен на **{email}**\n"
                f"Перейдите в канал {code_channel.mention} для ввода кода",
                ephemeral=True
            )
            
        except Exception as e:
            print(f"❌ Ошибка отправки email: {e}")
            await interaction.followup.send("❌ Ошибка отправки кода на почту. Попробуйте позже.", ephemeral=True)

class VerificationCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @commands.command(name='verify_panel')
    @commands.has_role(ADMIN_ROLE)
    async def verify_panel(self, ctx):
        """Создать панель верификации"""
        embed = discord.Embed(
            title=f"🔐 {BOT_NAME} - Верификация",
            description="**Нажмите кнопку ниже, чтобы начать верификацию**\n\n"
                       "1️⃣ Нажмите **Начать верификацию**\n"
                       "2️⃣ Бот отправит код на ваш email\n"
                       "3️⃣ Перейдите в канал для ввода кода\n"
                       "4️⃣ Введите полученный код\n\n"
                       f"✅ После верификации вы получите роль **{VERIFICATION_ROLE}**\n\n"
                       "⚠️ **Важно:**\n"
                       "• Код действителен 10 минут\n"
                       "• Проверьте папку Спам",
            color=discord.Color.blue()
        )
        
        view = VerifyView()
        
        verify_channel_id = db.get_config('verify_channel_id')
        if verify_channel_id:
            channel = self.bot.get_channel(int(verify_channel_id))
            if channel:
                await channel.send(embed=embed, view=view)
                await ctx.send(f"✅ Панель создана в {channel.mention}")
                return
        
        await ctx.send(embed=embed, view=view)
        await ctx.send("⚠️ Канал верификации не установлен. Используйте `!set_verify_channel #канал`")
    
    @commands.command(name='set_verify_channel')
    @commands.has_role(ADMIN_ROLE)
    async def set_verify_channel(self, ctx, channel: discord.TextChannel):
        """Установить канал для верификации"""
        db.set_config('verify_channel_id', str(channel.id))
        await ctx.send(f"✅ Канал верификации установлен: {channel.mention}")
    
    @commands.command(name='set_code_channel')
    @commands.has_role(ADMIN_ROLE)
    async def set_code_channel(self, ctx, channel: discord.TextChannel):
        """Установить канал для ввода кода"""
        db.set_config('code_channel_id', str(channel.id))
        await ctx.send(f"✅ Канал для ввода кода установлен: {channel.mention}")
        
        test_embed = discord.Embed(
            title="📌 Канал для ввода кода",
            description="Сюда будут приходить коды верификации",
            color=discord.Color.green()
        )
        await channel.send(embed=test_embed)
    
    @commands.command(name='set_log_channel')
    @commands.has_role(ADMIN_ROLE)
    async def set_log_channel(self, ctx, channel: discord.TextChannel):
        """Установить канал для логов"""
        db.set_config('log_channel_id', str(channel.id))
        await ctx.send(f"✅ Канал логов установлен: {channel.mention}")
        
        test_embed = discord.Embed(
            title="📋 Канал логов",
            description="Сюда будут приходить уведомления о действиях бота",
            color=discord.Color.blue()
        )
        await channel.send(embed=test_embed)
    
    @commands.command(name='add_email')
    @commands.has_role(ADMIN_ROLE)
    async def add_email(self, ctx, user: discord.Member, email: str):
        """Добавить email для пользователя"""
        email = email.lower().strip()
        
        if '@' not in email or '.' not in email:
            await ctx.send("❌ Неверный формат email")
            return
        
        if db.email_exists(email):
            existing_user = db.get_user_by_email(email)
            if existing_user:
                await ctx.send(f"❌ Email **{email}** уже привязан к другому пользователю.")
                return
        
        with db.cursor() as cursor:
            cursor.execute('''
                INSERT OR REPLACE INTO users (user_id, email, is_verified) 
                VALUES (?, ?, 0)
            ''', (user.id, email))
        
        log_channel_id = db.get_config('log_channel_id')
        if log_channel_id:
            log_channel = self.bot.get_channel(int(log_channel_id))
            if log_channel:
                log_embed = discord.Embed(
                    title="✅ Email добавлен",
                    description=f"**Пользователь:** {user.mention}\n"
                               f"**Email:** {email}\n"
                               f"**Добавил:** {ctx.author.mention}",
                    color=discord.Color.green()
                )
                await log_channel.send(embed=log_embed)
        
        await ctx.send(f"✅ Email **{email}** добавлен для {user.mention}")
    
    @commands.command(name='remove_email')
    @commands.has_role(ADMIN_ROLE)
    async def remove_email(self, ctx, user: discord.Member):
        """Удалить email пользователя"""
        email = db.get_user_email(user.id)
        if not email:
            await ctx.send(f"❌ У пользователя {user.mention} нет email в базе.")
            return
        
        db.reset_verification(user.id)
        
        role = discord.utils.get(ctx.guild.roles, name=VERIFICATION_ROLE)
        if role and role in user.roles:
            await user.remove_roles(role)
        
        log_channel_id = db.get_config('log_channel_id')
        if log_channel_id:
            log_channel = self.bot.get_channel(int(log_channel_id))
            if log_channel:
                log_embed = discord.Embed(
                    title="🗑️ Email удалён",
                    description=f"**Пользователь:** {user.mention}\n"
                               f"**Email:** {email}\n"
                               f"**Удалил:** {ctx.author.mention}",
                    color=discord.Color.orange()
                )
                await log_channel.send(embed=log_embed)
        
        await ctx.send(f"✅ Email **{email}** удалён для {user.mention}")
    
    @commands.command(name='list_emails')
    @commands.has_role(ADMIN_ROLE)
    async def list_emails(self, ctx):
        """Показать список всех email"""
        with db.cursor() as cursor:
            cursor.execute('SELECT user_id, email, is_verified FROM users ORDER BY user_id')
            users = cursor.fetchall()
        
        if not users:
            await ctx.send("📧 База данных пуста.")
            return
        
        embed = discord.Embed(title="📧 Список email", color=discord.Color.blue())
        
        verified_count = 0
        for user_id, email, is_verified in users:
            status = "✅ Верифицирован" if is_verified else "⏳ Ожидает"
            if is_verified:
                verified_count += 1
            user = ctx.guild.get_member(user_id)
            username = user.display_name if user else f"ID: {user_id}"
            embed.add_field(
                name=f"{username}",
                value=f"📧 {email}\n📊 {status}",
                inline=False
            )
        
        embed.set_footer(text=f"Всего: {len(users)} | Верифицировано: {verified_count}")
        await ctx.send(embed=embed)
    
    @commands.command(name='verify_status')
    async def verify_status(self, ctx):
        """Проверить статус верификации"""
        if db.is_verified(ctx.author.id):
            email = db.get_user_email(ctx.author.id)
            await ctx.send(f"✅ Вы верифицированы!\n📧 Email: **{email}**")
        else:
            email = db.get_user_email(ctx.author.id)
            if email:
                await ctx.send(f"❌ Вы не верифицированы.\n📧 Ваш email: **{email}**\nНажмите кнопку в канале верификации.")
            else:
                await ctx.send("❌ Вы не верифицированы. Ваш email не найден в базе данных. Обратитесь к администратору.")
    
    @commands.command(name='show_config')
    @commands.has_role(ADMIN_ROLE)
    async def show_config(self, ctx):
        """Показать текущую конфигурацию"""
        verify = db.get_config('verify_channel_id')
        code = db.get_config('code_channel_id')
        log = db.get_config('log_channel_id')
        
        embed = discord.Embed(title="📋 Конфигурация бота", color=discord.Color.blue())
        embed.add_field(name="Канал верификации", value=f"<#{verify}>" if verify else "❌ Не установлен", inline=False)
        embed.add_field(name="Канал ввода кода", value=f"<#{code}>" if code else "❌ Не установлен", inline=False)
        embed.add_field(name="Канал логов", value=f"<#{log}>" if log else "❌ Не установлен", inline=False)
        
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(VerificationCog(bot))
