# views/link_views.py
from __future__ import annotations

import discord

from content import links as links_content
from utils.embeds import base_embed, ok, error

# Сколько пунктов помещается на одну страницу
PAGE_SIZE = 25


class LinkSelect(discord.ui.Select):
    def __init__(self, offset: int):
        # Берем сервера для текущей страницы
        page_servers = links_content.SERVERS[offset : offset + PAGE_SIZE]
        
        options = [
            discord.SelectOption(
                label=srv["label"][:100],  # Discord ограничивает длину label до 100
                description=srv.get("description", "")[:100],
                value=str(i + offset),     # сохраняем глобальный индекс сервера
            )
            for i, srv in enumerate(page_servers)
        ]

        super().__init__(
            placeholder="Выберите сервер...",
            min_values=1,
            max_values=1,
            options=options,
            custom_id=f"links:select:{offset}", # уникальный ID для страницы
        )

    async def callback(self, interaction: discord.Interaction):
        # Получаем индекс выбранного сервера
        index = int(self.values[0])
        server = links_content.SERVERS[index]

        # Отправляем эфемерное сообщение со ссылкой
        embed = ok(
            description=(
                f"Сервер: **{server['label']}**\n"
                f"Ссылка: {server['url']}"
            ),
            title="🔗 Ссылка на сервер"
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)


class LinkPaginatedView(discord.ui.View):
    def __init__(self, offset: int = 0):
        super().__init__(timeout=120)
        self.offset = offset

        # Добавляем выпадающий список
        self.add_item(LinkSelect(offset))

        total_pages = (len(links_content.SERVERS) - 1) // PAGE_SIZE + 1
        current_page = (offset // PAGE_SIZE) + 1

        # Кнопка Назад (активна, если не первая страница)
        btn_prev = discord.ui.Button(
            label="Назад",
            emoji="⬅️",
            style=discord.ButtonStyle.primary,
            disabled=(offset == 0),
        )
        btn_prev.callback = self.prev_callback
        self.add_item(btn_prev)

        # Кнопка Вперед (активна, если не последняя страница)
        btn_next = discord.ui.Button(
            label="Вперед",
            emoji="➡️",
            style=discord.ButtonStyle.primary,
            disabled=(offset + PAGE_SIZE >= len(links_content.SERVERS)),
        )
        btn_next.callback = self.next_callback
        self.add_item(btn_next)

    async def prev_callback(self, interaction: discord.Interaction):
        new_offset = max(0, self.offset - PAGE_SIZE)
        await self.update_view(interaction, new_offset)

    async def next_callback(self, interaction: discord.Interaction):
        new_offset = min(len(links_content.SERVERS) - 1, self.offset + PAGE_SIZE)
        await self.update_view(interaction, new_offset)

    async def update_view(self, interaction: discord.Interaction, new_offset: int):
        new_view = LinkPaginatedView(offset=new_offset)
        
        total_pages = (len(links_content.SERVERS) - 1) // PAGE_SIZE + 1
        current_page = (new_offset // PAGE_SIZE) + 1
        
        embed = base_embed(
            title="Выберите сервер, на который хотите получить ссылку",
            description=f"Используйте кнопки, чтобы переключаться между страницами.\nСтраница: **{current_page}/{total_pages}**",
            color=0x2B2D31 # Темный цвет как на скрине
        )
        
        await interaction.response.edit_message(embed=embed, view=new_view)


class LinkMainView(discord.ui.View):
    """Persistent-view для главного сообщения."""
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label=links_content.LINKS_BUTTON_TEXT,
        style=discord.ButtonStyle.success,
        custom_id="links:show_list",
    )
    async def show_list(self, interaction: discord.Interaction, button: discord.ui.Button):
        total_pages = (len(links_content.SERVERS) - 1) // PAGE_SIZE + 1
        
        embed = base_embed(
            title="Выберите сервер, на который хотите получить ссылку",
            description=f"Используйте кнопки, чтобы переключаться между страницами.\nСтраница: **1/{total_pages}**",
            color=0x2B2D31
        )
        
        await interaction.response.send_message(
            embed=embed,
            view=LinkPaginatedView(offset=0),
            ephemeral=True
        )