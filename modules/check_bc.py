import asyncio
import json
import os
import time

import discord
from discord.ui import View

from core.bot import bot
from core.utils import get_emoji, load_data
from modules.avosmarques import event_notification, paladium_quest_checker
from modules.recrutement import RecruitmentDecisionView, load_response_data
from modules.shop import BuyConfirmView, StaffConfirmView
from modules.stats import load_member_data, save_member_data


last_interaction_time = time.time()
alert_task = None

message_store_path = 'messages.json'

alert_settings_file = "alert_settings.json"

def load_alert_settings():
    if os.path.exists(alert_settings_file):
        try:
            with open(alert_settings_file, "r") as f:
                return json.load(f)
        except json.JSONDecodeError:
            pass
    return {"alert_delay": 2700}

def save_alert_settings(settings):
    with open(alert_settings_file, "w") as f:
        json.dump(settings, f, indent=4)

async def load_alert_state():
    try:
        with open('alert_state.json', 'r') as f:
            state = json.load(f)
            return state
    except (FileNotFoundError, json.JSONDecodeError):
        return {
            'last_interaction_time': time.time(),
            'reminder_message_ids': []
        }

async def save_alert_state(state):
    with open('alert_state.json', 'w') as f:
        json.dump(state, f, indent=4)

async def load_message_data():
    try:
        with open(message_store_path, 'r') as f:
            data = json.load(f)
            if 'embed_messages' not in data:
                data['embed_messages'] = []
            return data
    except (FileNotFoundError, json.JSONDecodeError):
        return {'embed_messages': []}

async def save_message_data(data):
    with open(message_store_path, 'w') as f:
        json.dump(data, f, indent=4)

class PanelCheckBC(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label='✅RAS', style=discord.ButtonStyle.green, custom_id='button_ras')
    async def button_ras(self, interaction: discord.Interaction, button: discord.ui.Button):
        await handle_button_click(interaction, "RAS")

    @discord.ui.button(label='🔴Alerte 1', style=discord.ButtonStyle.red, custom_id='button_alert1')
    async def button_alert1(self, interaction: discord.Interaction, button: discord.ui.Button):
        await handle_button_click(interaction, "Alerte 1")

    @discord.ui.button(label='🔴Alerte 2', style=discord.ButtonStyle.red, custom_id='button_alert2')
    async def button_alert2(self, interaction: discord.Interaction, button: discord.ui.Button):
        await handle_button_click(interaction, "Alerte 2")

    @discord.ui.button(label='🔴Alerte 3', style=discord.ButtonStyle.red, custom_id='button_alert3')
    async def button_alert3(self, interaction: discord.Interaction, button: discord.ui.Button):
        await handle_button_click(interaction, "Alerte 3")
    @discord.ui.button(label='🔴Alerte 4', style=discord.ButtonStyle.red, custom_id='button_alert4')
    async def button_alert4(self, interaction: discord.Interaction, button: discord.ui.Button):
        await handle_button_click(interaction, "Alerte 4")


async def handle_button_click(interaction, alert_type):
    global last_interaction_time, alert_task

    await interaction.response.defer()

    if alert_type == "Alerte 1":
        embed = discord.Embed(title=f"{get_emoji('alarme_emoji')} Alerte {get_emoji('alarme_emoji')}", description='Assaut en cours (Wither)')
    elif alert_type == "Alerte 2":
        embed = discord.Embed(title=f"{get_emoji('alarme_emoji')} Alerte {get_emoji('alarme_emoji')}", description='Sable cassé sauf obsidienne')
    elif alert_type == "Alerte 3":
        embed = discord.Embed(title=f"{get_emoji('alarme_emoji')} Alerte {get_emoji('alarme_emoji')}", description='Tunnel mais rien de cassé')
    elif alert_type == "RAS":
        embed = discord.Embed(title=f"{get_emoji('yes_emoji')} RAS", description='Rien à signaler')
    elif alert_type == "Alerte 4":
        embed = discord.Embed(title=f"{get_emoji('alarme_emoji')} Alerte {get_emoji('alarme_emoji')}", description='Ennemis aus alentours')

    else:
        await interaction.followup.send("Error BC_PANEL / handle_button_click", ephemeral=True)
        return

    embed.set_footer(text=f'Vérifié par {interaction.user.display_name}')
    message = await interaction.followup.send(embed=embed)

    message_data = await load_message_data()
    message_data['embed_messages'].append(message.id)

    state = await load_alert_state()
    for msg_id in state.get('reminder_message_ids', []):
        try:
            reminder_message = await interaction.channel.fetch_message(msg_id)
            await reminder_message.delete()
        except discord.NotFound:
            pass
    state['reminder_message_ids'] = []

    if alert_type != "RAS":
        await asyncio.sleep(0.5)
        reminder_message = await interaction.channel.send(content="@everyone")
        state['reminder_message_ids'].append(reminder_message.id)

    await save_alert_state(state)

    if len(message_data['embed_messages']) > 2:
        old_message_id = message_data['embed_messages'].pop(0)
        try:
            old_message = await interaction.channel.fetch_message(old_message_id)
            await old_message.delete()
        except discord.NotFound:
            pass

    await save_message_data(message_data)

    last_interaction_time = time.time()

    member_id = str(interaction.user.id)
    member_data = await load_member_data()

    if member_id not in member_data:
        member_data[member_id] = {"boss_kills": 0, "check_bc": 0, "a_vos_marques": 0}

    member_data[member_id]["check_bc"] += 1

    await save_member_data(member_data)

    if alert_task is not None and not alert_task.done():
        alert_task.cancel()
    alert_task = bot.loop.create_task(send_alert_if_needed(interaction.channel))


async def send_alert_if_needed(channel):
    global last_interaction_time, alert_task, alert_enabled, alert_delay
    state = await load_alert_state()
    last_interaction_time = state['last_interaction_time']

    while True:
        await asyncio.sleep(alert_delay)
        if not alert_enabled:
            continue

        if time.time() - last_interaction_time >= alert_delay:
            reminder_message = await channel.send(content="@here Un check BC est nécessaire !")
            state['reminder_message_ids'].append(reminder_message.id)
            await save_alert_state(state)
            last_interaction_time = time.time()


@bot.tree.command(name="send_bc_panel")
@discord.app_commands.checks.has_permissions(administrator=True)
async def send_bc_panel(interaction: discord.Interaction):
    global alert_task, last_interaction_time
    embed = discord.Embed(title="Check Panel", description="")
    embed.add_field(name="✅ RAS - Rien à signaler.", value="", inline=False)
    embed.add_field(name="🔴 Alerte 1 - Assaut en cours (Wither)", value="", inline=False)
    embed.add_field(name="🔴 Alerte 2 - Sable cassé sauf obsidienne", value="", inline=False)
    embed.add_field(name="🔴 Alerte 3 - Tunnel mais rien de cassé", value="", inline=False)
    embed.add_field(name="🔴 Alerte 4 - Ennemis aux alentours", value="", inline=False)
    embed.set_footer(text="Un message s'affichera dans le channel ci-dessous lorsque vous aurez sélectionné l'un des boutons.")
    view = PanelCheckBC()
    await interaction.response.send_message(embed=embed, view=view)

    if alert_task is None or alert_task.done():
        last_interaction_time = time.time()
        state = {
            'last_interaction_time': last_interaction_time,
            'reminder_message_ids': []
        }
        await save_alert_state(state)
        alert_task = bot.loop.create_task(send_alert_if_needed(interaction.channel))

alert_enabled = True

@bot.tree.command(name="stop_alerte")
@discord.app_commands.checks.has_permissions(administrator=True)
async def stop_alerte(interaction: discord.Interaction):
    """Stoppe les notifications de check BC."""
    global alert_enabled
    alert_enabled = False
    await interaction.response.send_message("Les alertes BC ont été désactivées.", ephemeral=True)

@bot.tree.command(name="resume_alerte")
@discord.app_commands.checks.has_permissions(administrator=True)
async def resume_alerte(interaction: discord.Interaction):
    """Relance les notifications de check BC."""
    global alert_enabled
    alert_enabled = True
    await interaction.response.send_message("Les alertes BC ont été réactivées.", ephemeral=True)


@bot.tree.command(name="set_time_alert")
@discord.app_commands.checks.has_permissions(administrator=True)
async def set_time_alert(interaction: discord.Interaction, minutes: int):
    """Modifie le délai entre les notifications d'alerte."""
    if minutes < 1:
        await interaction.response.send_message("Le délai doit être d'au moins 1 minute.", ephemeral=True)
        return

    global alert_delay
    alert_delay = minutes * 60

    settings = load_alert_settings()
    settings["alert_delay"] = alert_delay
    save_alert_settings(settings)

    await interaction.response.send_message(
        f"Le délai entre les notifications d'alerte a été mis à jour à {minutes} minutes.",
        ephemeral=True
    )

@bot.event
async def on_ready():
    global alert_task, last_interaction_time, alert_delay

    print(f'Connecté en tant que {bot.user}!')

    settings = load_alert_settings()
    alert_delay = settings.get("alert_delay", 2700)

    if bot.guilds:
        server = bot.guilds[0]
        member_count = server.member_count
        await bot.change_presence(
            status=discord.Status.dnd,
            activity=discord.Activity(type=discord.ActivityType.watching, name=f"{member_count} membres")
        )

    state = await load_alert_state()
    last_interaction_time = state.get('last_interaction_time', time.time())

    if alert_task is None or alert_task.done():
        channel_id = 1310697811297173575
        channel = bot.get_channel(channel_id)
        if channel:
            alert_task = bot.loop.create_task(send_alert_if_needed(channel))
    all_tickets = load_data("tickets.json")
    for ticket_data in all_tickets.values():
        user_id = ticket_data["user_id"]
        refund_amount = ticket_data["refund_amount"]
        item = ticket_data["item"]
        channel_id = ticket_data["channel_id"]
        staff_role_id = 1031253367311310969
        channel = bot.get_channel(channel_id)
        if channel:
            view = TicketBuyActionsView(user_id, refund_amount, item, staff_role_id)
    data = load_response_data()
    count = 0
    for channel_id, info in data.items():
        if info.get("status") == "waiting_review":
            view = RecruitmentDecisionView(
                ticket_channel_id=int(channel_id),
                user_id=info["user_id"]
            )
            bot.add_view(view)
            count += 1
    print(f"{count} tickets en attente de validation restaurés.")
    print("Bot prêt et les alertes ont été initialisées.")
    if not event_notification.is_running():
        event_notification.start()
    if not paladium_quest_checker.is_running():
        paladium_quest_checker.start()
    bot.add_view(BuyConfirmView(0, 0, "", 0))
    bot.add_view(StaffConfirmView(0, 0, "", 0))
