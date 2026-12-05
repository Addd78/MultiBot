import json
import os
from datetime import datetime

import discord
import requests

from core.bot import bot
from core.config import PALADIUM_API_KEY
from core.utils import get_emoji


def read_boss_data(boss_name):
    file_path = "infos_boss.json"

    if not os.path.exists(file_path):
        return None, f"Le fichier {file_path} n'existe pas."

    with open(file_path, 'r') as file:
        try:
            boss_data = json.load(file)
        except json.JSONDecodeError:
            return None, "Le fichier JSON est corrompu ou mal formé."

    if boss_name in boss_data:
        return boss_data[boss_name], None
    else:
        return None, f"Le boss '{boss_name}' n'existe pas dans la base de données."

@bot.tree.command()
async def boss_info(interaction, boss_name: str):
    boss_data, error_message = read_boss_data(boss_name)

    if error_message:
        await interaction.response.send_message(error_message)
        return

    embed = discord.Embed(title=f"Informations sur {boss_name}", color=0xFFD700)

    embed.add_field(name="Multiplicateur de taille", value=boss_data["sizeMultiplier"], inline=True)
    embed.add_field(name="Vitesse de mouvement", value=boss_data["movementSpeed"], inline=True)
    embed.add_field(name="Dégâts de charge", value=boss_data.get("chargeDamages", "N/A"), inline=True)
    embed.add_field(name="Santé maximale", value=boss_data["maxHealth"], inline=True)
    embed.add_field(name="Résistance au recul", value=boss_data["knockbackResistance"], inline=True)
    embed.add_field(name="Dégâts d'attaque", value=boss_data["attackDamage"], inline=True)

    attacks = boss_data["attacks"]
    attack_info = ""
    for attack in attacks:
        attack_info += f"**{attack['attackName']}**: Dégâts {attack.get('attackDamage', 'N/A')}, Portée {attack['minRange']}-{attack['maxRange']}\n"

    embed.add_field(name="Attaques", value=attack_info, inline=False)

    loots = boss_data["loots"]
    loot_info = ""
    for loot in loots:
        loot_info += f"{loot['lootItemID']} x{loot['count']}\n"

    embed.add_field(name="Loots", value=loot_info, inline=False)

    await interaction.response.send_message(embed=embed)

@bot.tree.command()
async def player_profil(interaction: discord.Interaction, username: str):
    """Information d'un joueur paladium"""
    api_url_base = f"https://api.paladium.games/v1/paladium/player/profile/{username}"
    api_key_base = PALADIUM_API_KEY
    headers_base = {"Authorization": f"Bearer {api_key_base}"}
    response_base = requests.get(api_url_base, headers=headers_base)

    if response_base.status_code == 200:
        data = response_base.json()
        uuid = data.get("uuid")

        if not uuid:
            await interaction.response.send_message("Impossible de récupérer l'UUID du joueur.")
            return

        api_url_jobs = f"https://api.paladium.games/v1/paladium/player/profile/{uuid}/jobs"
        api_key_jobs = PALADIUM_API_KEY
        headers_jobs = {"Authorization": f"Bearer {api_key_jobs}"}
        response_jobs = requests.get(api_url_jobs, headers=headers_jobs)


        if response_jobs.status_code == 200:
            jobs_data = response_jobs.json()


            embed = discord.Embed(title=f"{get_emoji('pala_emoji')} Profil de {data['username']}", color=0xFFD700)
            embed.add_field(name=f"{get_emoji('faction_emoji')} Faction", value=data.get("faction", "Aucune"), inline=True)
            embed.add_field(name=f"{get_emoji('argent_emoji')} Argent", value=f"{data.get('money', 0):,} $", inline=True)
            embed.add_field(name=f"{get_emoji('heure_emoji')} Temps de jeu (en heures)", value=f"{data.get('timePlayed', 0) / 60:.2f} h", inline=True)

            alchemist_level = jobs_data.get('alchemist', {}).get('level', 'N/A')
            farmer_level = jobs_data.get('farmer', {}).get('level', 'N/A')
            hunter_level = jobs_data.get('hunter', {}).get('level', 'N/A')
            miner_level = jobs_data.get('miner', {}).get('level', 'N/A')

            embed.add_field(name=f"{get_emoji('alchi_emoji')} Alchimiste", value=str(alchemist_level), inline=True)
            embed.add_field(name=f"{get_emoji('farmer_emoji')} Fermier", value=str(farmer_level), inline=True)
            embed.add_field(name=f"{get_emoji('hunter_emoji')} Chasseur", value=str(hunter_level), inline=True)
            embed.add_field(name=f"{get_emoji('miner_emoji')} Mineur", value=str(miner_level), inline=True)

            embed.add_field(name=f"{get_emoji('star_emoji')} Rang", value=data.get("rank", "Aucun"), inline=True)
            embed.add_field(name="Description", value=data.get("description", "Aucune description disponible"), inline=False)
            embed.add_field(name="Tags", value=", ".join(data.get("tags", [])) or "Aucun", inline=False)

            current_banner = data.get("currentBanner", "Aucune")
            embed.add_field(name="Bannière actuelle", value=current_banner, inline=True)

            embed.set_footer(text=f"UUID: {uuid}")

            await interaction.response.send_message(embed=embed)
        else:
            embed = discord.Embed(title="Erreur", description="Impossible de récupérer les informations des métiers du joueur.", color=0xFF0000)
            await interaction.response.send_message(embed=embed)
    else:
        embed = discord.Embed(title="Erreur", description=f"Impossible de récupérer le profil du joueur. Vérifiez le pseudo ou réessayez plus tard. {get_emoji('moderator_emoji')}", color=0xFF0000)
        await interaction.response.send_message(embed=embed)
@bot.tree.command()
async def faction_profil(interaction: discord.Interaction, name: str):
    """Profil d'une faction paladium"""
    api_url = f"https://api.paladium.games/v1/paladium/faction/profile/{name}"
    api_key = PALADIUM_API_KEY
    headers = {"Authorization": f"Bearer {api_key}"}
    response = requests.get(api_url, headers=headers)

    if response.status_code == 200:
        data = response.json()

        emblem = data["emblem"]
        emblem_url = f"https://picture.paladium.games/emblem/{emblem['backgroundId']}/{emblem['foregroundColor']}/{emblem['iconId']}.png"

        embed = discord.Embed(
            title=f"{get_emoji('sword_emoji')} Profil de la Faction {data['name']}",
            color=0xFFD700
        )

        embed.add_field(
            name=f"{get_emoji('niveau_emoji')} Niveau de la Faction",
            value=data["level"]["level"],
            inline=True
        )
        embed.add_field(
            name=f"{get_emoji('XP_emoji')} XP de la Faction",
            value=data["level"]["xp"],
            inline=True
        )

        created_at = datetime.fromtimestamp(data["createdAt"] / 1000)
        embed.add_field(
            name="Date de création",
            value=created_at.strftime("%d / %m / %Y"),
            inline=True
        )

        embed.set_footer(text=f"UUID de la Faction: `{data['uuid']}`")

        players_info = "\n".join([f"{player['group']} - {player['username']}" for player in data["players"]])
        embed.add_field(
            name="Joueurs",
            value=players_info,
            inline=False
        )

        embed.set_image(url=emblem_url)

        await interaction.response.send_message(embed=embed)
    else:
        embed = discord.Embed(
            title="Erreur",
            description="Impossible de récupérer les détails du profil de la faction.",
            color=0xFF0000
        )
        await interaction.response.send_message(embed=embed)


@bot.tree.command()
async def qdf(interaction):
    """Qdf en cours"""
    api_url = "https://api.paladium.games/v1/paladium/faction/quest"
    api_key = PALADIUM_API_KEY
    headers = {"Authorization": f"Bearer {api_key}"}
    response = requests.get(api_url, headers=headers)

    if response.status_code == 200:
        data = response.json()

        embed = discord.Embed(title="Quête de Faction", color=0xFFD700)

        embed.add_field(name=f"{get_emoji('objet_emoji')} Objet", value=data["item"], inline=True)
        embed.add_field(name=f"{get_emoji('quantitee_emoji')} Quantité", value=data["quantity"], inline=True)
        embed.add_field(name="", value="", inline=True)
        embed.add_field(name=f"{get_emoji('XP_emoji')} XP Gagnée", value=data["earningXp"], inline=True)
        embed.add_field(name=f"{get_emoji('argent_emoji')} Argent Gagné", value=data["earningMoney"], inline=True)

        await interaction.response.send_message(embed=embed)
    else:
        embed = discord.Embed(title="Erreur", description="Impossible de récupérer les détails de la quête de faction.", color=0xFF0000)
        await interaction.response.send_message(embed=embed)
