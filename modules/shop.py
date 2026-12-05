import discord

from core.bot import bot
from core.config import LOG_CHANNEL_ID
from core.utils import create_embed, create_small_embed, load_data, save_data


SHOP_CHANNEL_ID = 1350534122107568241
BUY_CATEGORY_ID = 1345155050510483607
CONFIRM_CHANNEL_ID = 1457847349379600677

COIN_FILE = "coin_balances.json"
BUY_FILE = "buy_tickets.json"
CONFIRM_FILE = "confirm_buy.json"

SHOP_ROLES = [
    {"name": "Brise", "price": 1000, "role_id": 1345150238041575445},
    {"name": "Notus", "price": 2000, "role_id": 1345150378265546886},
    {"name": "Meltem", "price": 3000, "role_id": 1345150234820345936},
    {"name": "Velora", "price": 4500, "role_id": 1348399619503292496},
    {"name": "Zéphyr", "price": 6500, "role_id": 1457809878671429834},
]

class LotSelector(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.select(
        placeholder="Choisissez un grade à acheter",
        options=[
            discord.SelectOption(label="Brise", description="1 000 coins"),
            discord.SelectOption(label="Notus", description="2 000 coins"),
            discord.SelectOption(label="Meltem", description="3 000 coins"),
            discord.SelectOption(label="Velora", description="4 500 coins"),
            discord.SelectOption(label="Zéphyr", description="6 500 coins"),
        ],
        custom_id="shop_selector"
    )
    async def select_callback(self, interaction, select):
        choice = select.values[0]
        user = interaction.user
        guild = interaction.guild

        index = next(i for i, r in enumerate(SHOP_ROLES) if r["name"] == choice)
        role_data = SHOP_ROLES[index]

        if index > 0:
            prev_role = guild.get_role(SHOP_ROLES[index - 1]["role_id"])
            if prev_role not in user.roles:
                await interaction.response.send_message(
                    embed=create_small_embed("Vous ne respectez pas la hiérarchie des grades."),
                    ephemeral=True
                )
                return

        coins = load_data(COIN_FILE)
        balance = coins.get(str(user.id), 0)

        if balance < role_data["price"]:
            await interaction.response.send_message(
                embed=create_small_embed("Solde insuffisant."),
                ephemeral=True
            )
            return

        category = guild.get_channel(BUY_CATEGORY_ID)
        channel = await category.create_text_channel(f"achat-{user.name}")

        embed = create_embed(
            title="Facture d'achat",
            description=f"Grade : **{role_data['name']}**\nPrix : **{role_data['price']} coins**"
        )

        view = BuyConfirmView(channel.id, user.id, role_data["name"], role_data["price"])
        msg = await channel.send(embed=embed, view=view)

        data = load_data(BUY_FILE)
        data[str(channel.id)] = {
            "user_id": user.id,
            "role": role_data["name"],
            "price": role_data["price"],
            "message_id": msg.id
        }
        save_data(BUY_FILE, data)

        await interaction.response.send_message(
            embed=create_small_embed(f"Ticket créé : {channel.mention}"),
            ephemeral=True
        )

class BuyConfirmView(discord.ui.View):
    def __init__(self, channel_id, user_id, role, price):
        super().__init__(timeout=None)
        self.channel_id = channel_id
        self.user_id = user_id
        self.role = role
        self.price = price

    @discord.ui.button(label="Confirmer", style=discord.ButtonStyle.success, custom_id="buy_confirm")
    async def confirm(self, interaction, _):
        if interaction.user.id != self.user_id:
            return

        coins = load_data(COIN_FILE)
        balance = coins.get(str(self.user_id), 0)

        embed = create_embed(
            title="Demande d'achat",
            description=(
                f"Utilisateur : {interaction.user.mention}\n"
                f"Grade : **{self.role}**\n"
                f"Solde avant : **{balance}**\n"
                f"Solde après : **{balance - self.price}**"
            )
        )

        view = StaffConfirmView(self.channel_id, self.user_id, self.role, self.price)
        msg = await bot.get_channel(CONFIRM_CHANNEL_ID).send(embed=embed, view=view)

        data = load_data(CONFIRM_FILE)
        data[str(msg.id)] = {
            "ticket_channel": self.channel_id,
            "user_id": self.user_id,
            "role": self.role,
            "price": self.price
        }
        save_data(CONFIRM_FILE, data)

        await interaction.response.send_message(embed=create_small_embed("Demande envoyée."), ephemeral=True)

    @discord.ui.button(label="Annuler", style=discord.ButtonStyle.danger, custom_id="buy_cancel")
    async def cancel(self, interaction, _):
        if interaction.user.id == self.user_id:
            await interaction.channel.delete()

class StaffConfirmView(discord.ui.View):
    def __init__(self, ticket_channel, user_id, role_name, price):
        super().__init__(timeout=None)
        self.ticket_channel = ticket_channel
        self.user_id = user_id
        self.role_name = role_name
        self.price = price

    @discord.ui.button(label="Accepter", style=discord.ButtonStyle.success, emoji="✅", custom_id="staff_accept")
    async def accept(self, interaction, _):
        guild = interaction.guild
        user = guild.get_member(self.user_id)
        role = guild.get_role(next(r["role_id"] for r in SHOP_ROLES if r["name"] == self.role_name))

        coins = load_data(COIN_FILE)
        coins[str(user.id)] -= self.price
        save_data(COIN_FILE, coins)

        await user.add_roles(role)
        await guild.get_channel(self.ticket_channel).delete()

        await user.send(embed=create_small_embed("Votre achat a été validé."))

        log = create_embed(
            title="Achat validé",
            description=f"{user.mention} → {role.name}\nValidé par {interaction.user.mention}"
        )
        await bot.get_channel(LOG_CHANNEL_ID).send(embed=log)
        await interaction.message.delete()

    @discord.ui.button(label="Refuser", style=discord.ButtonStyle.danger, emoji="❌", custom_id="staff_refuse")
    async def refuse(self, interaction, _):
        guild = interaction.guild
        user = guild.get_member(self.user_id)

        await guild.get_channel(self.ticket_channel).delete()
        await user.send(embed=create_small_embed("Votre achat a été refusé."))

        log = create_embed(
            title="Achat refusé",
            description=f"{user.mention}\nRefusé par {interaction.user.mention}"
        )
        await bot.get_channel(LOG_CHANNEL_ID).send(embed=log)
        await interaction.message.delete()

@bot.tree.command(name="send_shop")
@discord.app_commands.checks.has_permissions(administrator=True)
async def send_shop(interaction):
    embed = create_embed(
        title="Boutique des Grades",
        description="Achetez votre grade avec vos coins"
    )
    await bot.get_channel(SHOP_CHANNEL_ID).send(embed=embed, view=LotSelector())
    await interaction.response.send_message("Shop envoyé.", ephemeral=True)
