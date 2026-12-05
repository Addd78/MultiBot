import asyncio
import json
from datetime import datetime, timedelta

import discord
import pytz
import requests
from discord.ext import tasks

from core.bot import bot
from core.config import PALADIUM_API_KEY
from core.utils import get_emoji
from modules.stats import load_member_data, save_member_data


def load_bot_state(file):
    try:
        with open(file, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"last_event_message_id": None}

def save_bot_state(file, state):
    with open(file, "w") as f:
        json.dump(state, f, indent=4)

EVENT_CHANNEL_IDS = [
    1345072512219746395,
    1444805079428366527
]

SERVER_STATES = [
    "server_state_1.json",
    "server_state_2.json"
]

PARIS_TZ = pytz.timezone("Europe/Paris")
API_URL = "https://api.paladium.games/v1/paladium/faction/onyourmarks"
API_KEY = PALADIUM_API_KEY

event_schedule = {
    "monday": [{"name": "A VOS MARQUES", "time": "20:30", "end_time": "21:00"}],
    "tuesday": [{"name": "A VOS MARQUES", "time": "20:30", "end_time": "21:00"}],
    "wednesday": [{"name": "A VOS MARQUES", "time": "16:00", "end_time": "16:30"}],
    "thursday": [{"name": "A VOS MARQUES", "time": "20:30", "end_time": "21:00"}],
    "friday": [{"name": "A VOS MARQUES", "time": "21:00", "end_time": "21:30"}],
    "saturday": [{"name": "A VOS MARQUES", "time": "15:00", "end_time": "15:30"}],
    "sunday": [{"name": "A VOS MARQUES", "time": "15:00", "end_time": "15:30"}]
}

def time_to_datetime(time_str):
    now = datetime.now(PARIS_TZ)
    event_time = datetime.strptime(time_str, "%H:%M").replace(year=now.year, month=now.month, day=now.day)
    return PARIS_TZ.localize(event_time)

@tasks.loop(minutes=10)
async def event_notification():
    now = datetime.now(PARIS_TZ)
    day_name = now.strftime("%A").lower()
    for event in event_schedule[day_name]:
        start_time = time_to_datetime(event['time'])
        notification_time = start_time - timedelta(minutes=10)

        if notification_time <= now < notification_time + timedelta(minutes=6):
            for index, channel_id in enumerate(EVENT_CHANNEL_IDS):

                state_file = SERVER_STATES[index]
                state = load_bot_state(state_file)

                channel = bot.get_channel(channel_id)
                previous_message_id = state.get("last_event_message_id")

                if previous_message_id:
                    try:
                        previous_message = await channel.fetch_message(previous_message_id)
                        await previous_message.delete()
                    except discord.NotFound:
                        print(f"[WARN] L'ancien message n'existe plus dans {channel.name}")

                try:
                    msg = await channel.send(f"@here Un {event['name']} ne va pas tarder à arriver !")
                    state["last_event_message_id"] = msg.id
                    save_bot_state(state_file, state)
                    print(f"[SUCCESS] Message envoyé dans {channel.name} → ID: {msg.id}")
                except Exception as e:
                    print(f"[CRITICAL] Impossible d'envoyer le message dans {channel.name} → {e}")
                    return

                if "A VOS MARQUES" in event["name"].upper():
                    print("[DEBUG] Événement AVM détecté -> récupération API")

                    embed = await fetch_avm_embed()
                    if embed:
                        await msg.edit(embed=embed)
                        print("[SUCCESS] Embed AVM mis à jour sur le message")
                    else:
                        print("[WARN] API AVM renvoie rien → pas d'embed ajouté")

                    thread = await msg.create_thread(
                        name=f"{event['name']} Discussion",
                        auto_archive_duration=60
                    )
                    print(f"[SUCCESS] Thread créé -> {thread.name}")

                    bot.loop.create_task(monitor_thread(thread, 60))
                    print("[DEBUG] Task monitor_thread lancée")

        else:
            print("tjr r")


async def monitor_thread(thread, duration_minutes):
    await asyncio.sleep(duration_minutes * 60)

    async for message in thread.history(limit=None):
        if message.attachments:
            member_id = str(message.author.id)
            member_data = await load_member_data()

            if member_id not in member_data:
                member_data[member_id] = {
                    "boss_kills": 0,
                    "check_bc": 0,
                    "a_vos_marques": 0
                }

            member_data[member_id]["a_vos_marques"] += 1
            await save_member_data(member_data)

    await thread.edit(archived=True)

async def fetch_avm_embed():
    headers = {"Authorization": f"Bearer {API_KEY}"}
    response = requests.get(API_URL, headers=headers)

    if response.status_code == 200:
        data = response.json()

        start_time = datetime.fromtimestamp(data["start"], PARIS_TZ)
        end_time = datetime.fromtimestamp(data["end"], PARIS_TZ)

        goal_type = data['goalType']
        goal_type_french = goal_type_translations.get(goal_type, goal_type)

        server_type = data['serverType']
        server_type_french = server_type_translations.get(server_type, server_type)

        extra = data['extra']
        extra_french = extra_translations.get(extra, extra)

        amount = data["amount"]
        quest = f"{goal_type_french} {amount} {extra_french}"

        embed = discord.Embed(title=f"🏁 Événement A Vos Marques", color=0x2F2A9E)
        embed.add_field(name="🔖 Quête", value=str(quest), inline=True)
        embed.add_field(name="📅 Début", value=f"{start_time.strftime('%d/%m/%Y à %H:%M')}", inline=False)
        embed.add_field(name="🔚 Fin", value=f"{end_time.strftime('%d/%m/%Y à %H:%M')}", inline=False)

        return embed
    else:
        print(f"[ERREUR] Échec de l'appel API ({response.status_code})")
        return None

@tasks.loop(minutes=3)
async def paladium_quest_checker():
    paris_tz = pytz.timezone("Europe/Paris")
    now = datetime.now(paris_tz)

    if now.weekday() == 5 and now.hour == 19 and now.minute >= 0 and now.minute <= 3 :
        channel = bot.get_channel(1444808819971719289)
        if not channel:
            return

        api_url = "https://api.paladium.games/v1/paladium/faction/quest"
        api_key = PALADIUM_API_KEY
        headers = {"Authorization": f"Bearer {api_key}"}

        try:
            response = requests.get(api_url, headers=headers, timeout=50)

            if response.status_code == 200:
                data = response.json()

                embed = discord.Embed(
                    title="📜 Nouvelle Quête de Faction !",
                    color=0xFFD700,
                    timestamp=datetime.utcnow()
                )

                embed.add_field(
                    name=f"{get_emoji('objet_emoji')} Objet",
                    value=data["item"],
                    inline=True
                )
                embed.add_field(
                    name=f"{get_emoji('quantitee_emoji')} Quantité",
                    value=data["quantity"],
                    inline=True
                )
                embed.add_field(name="\u200B", value="\u200B", inline=True)

                embed.add_field(
                    name=f"{get_emoji('XP_emoji')} XP Gagnée",
                    value=data["earningXp"],
                    inline=True
                )
                embed.add_field(
                    name=f"{get_emoji('argent_emoji')} Argent Gagné",
                    value=data["earningMoney"],
                    inline=True
                )

                await channel.send(embed=embed)

            else:
                await channel.send(
                    f"⚠️ Impossible de récupérer la quête (code {response.status_code})"
                )

        except Exception as e:
            await channel.send(f"❌ Erreur lors de la requête API : `{e}`")


@bot.tree.command(name="start_notifications")
@discord.app_commands.checks.has_permissions(administrator=True)
async def start_notifications(interaction: discord.Interaction):
    if not event_notification.is_running():
        event_notification.start()
        await interaction.response.send_message("Notifications started.")
    else:
        await interaction.response.send_message("Notifications are already running.")

@bot.tree.command(name="stop_notifications")
@discord.app_commands.checks.has_permissions(administrator=True)
async def stop_notifications(interaction):
    event_notification.stop()
    await interaction.response.send_message("La vérification des événements est arrêtée.")

@bot.tree.command(name="test_notification")
@discord.app_commands.checks.has_permissions(administrator=True)
async def test_notification(interaction):
    await event_notification()

@bot.tree.command(name="send_avosmarques")
@discord.app_commands.checks.has_permissions(administrator=True)
async def send_avosmarques(interaction: discord.Interaction):
    """Prochain A Vos Marques"""
    embed = discord.Embed(title=f"{get_emoji('ailes_emoji')}   Événement A Vos Marques", description=f"{get_emoji('fleche_rose_emoji')} Cliquez sur le bouton ci-dessous pour voir les détails du prochain A Vos Marques", color=0x2F2A9E)
    view = AvoMarquesButtonView()
    await interaction.response.send_message(embed=embed, view=view)

goal_type_translations = {
    "BREAK_BLOCKS": f"{get_emoji('pioche_emoji')}Casser des blocs :",
    "MOB_KILL": f"{get_emoji('mobkill_emoji')}Tuer des mob : ",
    "FISHING": f"Pêcher ",
    "WALK": "Marcher",
    "ITEM_CRAFT": "Fabriquer",
    "ITEM_SMELT": "Fondre/Cuire",
    "ITEM_CRAFT_PALAMACHINE": "Fabriquer avec la Palamachine",
    "ITEM_ENCHANT": "Enchanter",
    "GRINDER_CRAFT": "Fabriquer avec un broyeur",
    "GRINDER_SMELT": "Fondre avec un broyeur",
    "USE_ITEM": "Utiliser"
}

server_type_translations = {
    "MINAGE": f"{get_emoji('pioche_emoji')}Minage",
    "FARMLAND": f"{get_emoji('fleche_emoji')}Farmland"
}

extra_translations = {
    "palamod:item.amethyst.leggings/0": "legging en améthyste",
    "horse": "chevaux",
    "secretroomsmod:CamoflaugePaste/0" : "camouflage paste",
    "palamod:item.paladium.apple/0": "Paladium Apple",
    "palamod:tile.log.ostrya/0": "buches d'ostrya",
    "palamod:item.titane.boots/0" : "bottes en titane",
    "minecraft:stone_slab/6": "dalles en cobblestone ou briques",
    "minecraft:cooked_porkchop/0": "viande de porc",
    "palamod:item.speedstick/0": "stick de vitesse",
    "palamod:gold_tank/0": "tanks en or",
    "minecraft:log/0": "buches",
    "palamod:item.stickofgod/0": "stick of god",
    "palamod:item.paladium.leggings/0":"jambières en paladium",
    "minecraft:apple/0": "pommes",
    "palamod:item.ring.small/0": "Small Ring",
    "palamod:chisel/0": "chisel",
    "minecraft:iron_ingot/0": f"Minerais de fer {get_emoji('iron_emoji')}",
    "sheep": f"moutons {get_emoji('mouton_emoji')}",
    "pig": f"cochons {get_emoji('cochon_emoji')}",
    "": f"poissons {get_emoji('poisson_emoji')}",
    "cow": f"vache {get_emoji('vache_emoji')}",
    "minecraft:stone/0": "blocs de pierre",
    "minecraft:grass/0": "blocs d'herbe",
    "minecraft:sand/0" : "blocs de sable",
    "palamod:tile.amethyst.ore/0" : "minerais d'améthyste",
    "palamod:item.amethyst.sword/0" : "épées en amethyst",
    "minecraft:dye/0": "colorant",
    "minecraft:coal/1": "charbon",
    "palamod:item.potion_launcher/0": " fois le potion launcher",
    "minecraft:furnace/0": "fours",
    "palamod:item.titane.pickaxe/0":'pioche en titane',
    "minecraft:cooked_beef/0": f"steak de boeuf {get_emoji('vache_emoji')}",
    "minecraft:log/1": "bûches",
    "palamod:item.amethyst.helmet/0": "Casques en Amethyste",
    "minecraft:flask/0": "Flask",
    "minecraft:enchanting_table/0": "Table d'enchant",
    "minecraft:ender_pearl/0": "Ender pearls",
    "minecraft:leaves/0": "feuillages",
    "minecraft:cooked_fished/0": "poissons"
}

class AvoMarquesButtonView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="📨 Voir A Vos Marques", style=discord.ButtonStyle.primary, custom_id="avosmarquesprivate")
    async def see_avosmarques(self, interaction: discord.Interaction, button: discord.ui.Button):
        api_url = "https://api.paladium.games/v1/paladium/faction/onyourmarks"
        api_key = PALADIUM_API_KEY
        headers = {"Authorization": f"Bearer {api_key}"}
        response = requests.get(api_url, headers=headers)

        if response.status_code == 200:
            data = response.json()

            start_time = datetime.fromtimestamp(data["start"])
            end_time = datetime.fromtimestamp(data["end"])

            goal_type = data['goalType']
            goal_type_french = goal_type_translations.get(goal_type, goal_type)

            server_type = data['serverType']
            server_type_french = server_type_translations.get(server_type, server_type)

            extra = data['extra']
            extra_french = extra_translations.get(extra, extra)

            amount = data["amount"]

            quest = f"{goal_type_french} {amount} {extra_french}"

            embed = discord.Embed(title=f"{get_emoji('ailes_emoji')} Événement A Vos Marques", color=0x2F2A9E)
            embed.add_field(name=f"{get_emoji('quete_emoji')} Quête", value=str(quest), inline=True)
            embed.add_field(name="", value="", inline=True)
            embed.add_field(name=f"{get_emoji('serveur_emoji')} Serveur", value=server_type_french, inline=True)
            embed.add_field(name="", value="", inline=True)
            embed.add_field(name="", value=f"{get_emoji('debut_emoji')} **Début**: `{start_time.strftime('%d / %m / %Y à %H h %M')}`", inline=False)

            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            embed = discord.Embed(title="Erreur", description="Impossible de récupérer les détails de l'événement 'À Vos Marques'.", color=0xFF0000)
            await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command()
async def avosmarques(interaction):
    """Prochain A vos marques"""
    api_url = "https://api.paladium.games/v1/paladium/faction/onyourmarks"
    api_key = PALADIUM_API_KEY
    headers = {"Authorization": f"Bearer {api_key}"}
    response = requests.get(api_url, headers=headers)

    if response.status_code == 200:
        data = response.json()

        start_time = datetime.fromtimestamp(data["start"])
        end_time = datetime.fromtimestamp(data["end"])

        goal_type = data['goalType']
        goal_type_french = goal_type_translations.get(goal_type, goal_type)

        server_type = data['serverType']
        server_type_french = server_type_translations.get(server_type, server_type)

        extra = data['extra']
        extra_french = extra_translations.get(extra, extra)

        amount = data["amount"]

        quest = f"{goal_type_french} {amount} {extra_french}"

        embed = discord.Embed(title=f"{get_emoji('ailes_emoji')} Événement A Vos Marques", color=0x2F2A9E)

        embed.add_field(name=f"{get_emoji('quete_emoji')} Quête", value=str(quest), inline=True)
        embed.add_field(name="", value="", inline=True)
        embed.add_field(name=f"{get_emoji('serveur_emoji')} Serveur", value=server_type_french, inline=True)
        embed.add_field(name="", value="", inline=True)
        embed.add_field(name="", value=f"{get_emoji('debut_emoji')} **Début**: `{start_time.strftime('%d / %m / %Y à %H h %M')}`", inline=False)

        await interaction.response.send_message(embed=embed)
    else:
        embed = discord.Embed(title="Erreur", description="Impossible de récupérer les détails de l'événement 'À Vos Marques'.", color=0xFF0000)
        await interaction.response.send_message(embed=embed, ephemeral=True)
