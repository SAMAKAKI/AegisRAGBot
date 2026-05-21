import discord
from config import ALBION_GOLD


class QuizView(discord.ui.View):
    def __init__(self, correct_letter: str, rationale: str):
        super().__init__(timeout=30.0)
        self.correct_letter = correct_letter.upper().strip()
        self.rationale = rationale
        self.answered_users = set()

    async def handle_answer(self, interaction: discord.Interaction, button_letter: str):
        if interaction.user.id in self.answered_users:
            await interaction.response.send_message(
                "❌ You have already answered this quiz!", ephemeral=True
            )
            return

        self.answered_users.add(interaction.user.id)

        if button_letter == self.correct_letter:
            success_embed = discord.Embed(
                title="🎉 Correct!",
                color=ALBION_GOLD,
                description=f"**{interaction.user.mention}**, that's the correct answer!",
            )
            success_embed.add_field(
                name="💡 Rationale:", value=f"*{self.rationale}*", inline=False
            )

            await interaction.response.send_message(
                embed=success_embed, ephemeral=False
            )
            self.stop_all_buttons()
            await interaction.message.edit(view=self)
            self.stop()
        else:
            await interaction.response.send_message(
                f"❌ Incorrect {interaction.user.mention}! Try thinking about it again in the next question.",
                ephemeral=True,
            )

    def stop_all_buttons(self):
        for child in self.children:
            if isinstance(child, discord.ui.Button):
                child.disabled = True

    @discord.ui.button(label="A", style=discord.ButtonStyle.primary)
    async def button_a(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await self.handle_answer(interaction, "A")

    @discord.ui.button(label="B", style=discord.ButtonStyle.primary)
    async def button_b(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await self.handle_answer(interaction, "B")

    @discord.ui.button(label="C", style=discord.ButtonStyle.primary)
    async def button_c(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await self.handle_answer(interaction, "C")

    @discord.ui.button(label="D", style=discord.ButtonStyle.primary)
    async def button_d(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await self.handle_answer(interaction, "D")
