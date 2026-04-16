import discord
from discord.ext import commands
import chat_exporter
import io

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

TOKEN = "MTQ5NDA1Nzg3NDY4MTM2ODYyNg.Gyi0Vy.eogHX2As4K6OqGDtGpQwFsdqqceYYVN9Gdr-h8"
LOG_CHANNEL_ID = 1485609411794702428
STAFF_ROLE_ID = 1494152996131573892
CATEGORY_NAME = "Supporto"


@bot.event
async def on_ready():
    print(f"Online come {bot.user}")


# ===== MODALE CHIUSURA =====
class CloseModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Chiudi Ticket")

        self.motivo = discord.ui.InputText(label="Motivo", required=True)
        self.add_item(self.motivo)

    async def callback(self, interaction: discord.Interaction):
        channel = interaction.channel

        transcript = await chat_exporter.export(channel, limit=None, bot=bot)

        file = discord.File(
            io.BytesIO(transcript.encode()),
            filename=f"{channel.name}.html"
        )

        log_channel = await bot.fetch_channel(LOG_CHANNEL_ID)

        await log_channel.send(
            f"Ticket chiuso da {interaction.user.mention}\nMotivo: {self.motivo.value}",
            file=file
        )

        await interaction.response.send_message("Ticket chiuso!", ephemeral=True)
        await channel.delete()


# ===== BOTTONI =====
class TicketButtons(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Claim", style=discord.ButtonStyle.secondary)
    async def claim(self, button, interaction: discord.Interaction):
        role = interaction.guild.get_role(STAFF_ROLE_ID)

        if role not in interaction.user.roles:
            await interaction.response.send_message("Non sei staff", ephemeral=True)
            return

        await interaction.channel.send(f"{interaction.user.mention} ha preso il ticket")
        await interaction.response.send_message("Claim fatto", ephemeral=True)

    @discord.ui.button(label="Chiudi", style=discord.ButtonStyle.danger)
    async def close(self, button, interaction: discord.Interaction):
        role = interaction.guild.get_role(STAFF_ROLE_ID)

        if role not in interaction.user.roles:
            await interaction.response.send_message("Non sei staff", ephemeral=True)
            return

        await interaction.response.send_modal(CloseModal())


# ===== SELECT MENU =====
class TicketSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Supporto"),
            discord.SelectOption(label="Acquisti"),
            discord.SelectOption(label="Altro"),
        ]
        super().__init__(placeholder="Scegli il ticket", options=options)

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild

        category = discord.utils.get(guild.categories, name=CATEGORY_NAME)
        if not category:
            category = await guild.create_category(CATEGORY_NAME)

        channel = await guild.create_text_channel(
            name=f"ticket-{interaction.user.name}",
            category=category
        )

        await channel.set_permissions(interaction.user, read_messages=True, send_messages=True)

        await channel.send(
            f"{interaction.user.mention} Ticket aperto ({self.values[0]})",
            view=TicketButtons()
        )

        await interaction.response.send_message("Ticket creato!", ephemeral=True)


class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketSelect())


# ===== SETUP =====
@bot.slash_command(name="setup")
async def setup(
    ctx,
    canale: discord.TextChannel,
    categoria: discord.CategoryChannel,
    log: discord.TextChannel,
    scelte: str
):
    global CATEGORY_NAME, LOG_CHANNEL_ID

    CATEGORY_NAME = categoria.name
    LOG_CHANNEL_ID = log.id

    lista_scelte = [s.strip() for s in scelte.split(",")]

    class DynamicSelect(discord.ui.Select):
        def __init__(self):
            options = [discord.SelectOption(label=s) for s in lista_scelte]
            super().__init__(placeholder="Scegli ticket", options=options)

        async def callback(self, interaction: discord.Interaction):
            guild = interaction.guild

            category = discord.utils.get(guild.categories, name=CATEGORY_NAME)

            channel = await guild.create_text_channel(
                name=f"{self.values[0]}-{interaction.user.name}",
                category=category
            )

            await channel.set_permissions(interaction.user, read_messages=True, send_messages=True)

            await channel.send(
                f"{interaction.user.mention} Ticket aperto ({self.values[0]})",
                view=TicketButtons()
            )

            await interaction.response.send_message("Ticket creato!", ephemeral=True)

    class DynamicView(discord.ui.View):
        def __init__(self):
            super().__init__(timeout=None)
            self.add_item(DynamicSelect())

    embed = discord.Embed(
        title="Supporto",
        description="Seleziona il tipo di ticket"
    )

    await canale.send(embed=embed, view=DynamicView())
    await ctx.respond("Setup completato", ephemeral=True)


# ===== RENAME =====
@bot.slash_command(name="r")
async def rename(ctx, nome: str):
    await ctx.channel.edit(name=nome)
    await ctx.respond("Rinominato", ephemeral=True)


# ===== ADD =====
@bot.slash_command(name="add")
async def add(ctx, user: discord.Member):
    await ctx.channel.set_permissions(user, read_messages=True, send_messages=True)
    await ctx.respond("Utente aggiunto", ephemeral=True)


bot.run(TOKEN)