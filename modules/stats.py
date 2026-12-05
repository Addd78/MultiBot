import asyncio
import json

import discord

from core.bot import bot


@bot.tree.command(name="boss_winner", description="Augmente le nombre de boss tués pour un membre")
@discord.app_commands.checks.has_permissions(administrator=True)
async def boss_winner(interaction: discord.Interaction, member: discord.Member):
    member_id = str(member.id)
    member_data = await load_member_data()

    if member_id not in member_data:
        member_data[member_id] = {"boss_kills": 0, "check_bc": 0, "a_vos_marques": 0}

    member_data[member_id]["boss_kills"] += 1
    await save_member_data(member_data)

    await interaction.response.send_message(f"Le nombre de boss tués pour {member.display_name} est maintenant {member_data[member_id]['boss_kills']} !")

info_member_path = 'infos_membres.json'

@bot.tree.command(name="member", description="Affiche les informations d'un membre")
@discord.app_commands.checks.has_permissions(administrator=True)
async def member(interaction: discord.Interaction, member: discord.Member, reset: str = "non"):
    member_id = str(member.id)
    infos_membres = await load_member_data()

    if member_id in infos_membres:
        member_info = infos_membres[member_id]
        embed = discord.Embed(
            title=f"Informations pour {member.display_name}",
            color=discord.Color.blue()
        )
        embed.add_field(name="Nombre de Boss tués", value=member_info.get("boss_kills", "N/A"), inline=False)
        embed.add_field(name="Nombre de check BC fait", value=member_info.get("check_bc", "N/A"), inline=False)
        embed.add_field(name="Nombre de A vos marques faits", value=member_info.get("a_vos_marques", "N/A"), inline=False)

        await interaction.response.send_message(embed=embed)

        if reset.lower() == "oui":
            await asyncio.sleep(2)
            del infos_membres[member_id]
            await save_member_data(infos_membres)
            await interaction.channel.send(f"Les statistiques pour {member.display_name} ont été réinitialisées.")
    else:
        await interaction.response.send_message(f"Membre {member.display_name} non trouvé.", ephemeral=True)

async def load_member_data():
    try:
        with open(info_member_path, 'r') as f:
            data = json.load(f)
            return data
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

async def save_member_data(data):
    with open(info_member_path, 'w') as f:
        json.dump(data, f, indent=4)

@bot.tree.command()
@discord.app_commands.checks.has_permissions(administrator=True)
async def reset(interaction: discord.Interaction, member: str):
    member_data = await load_member_data()
    if member in member_data:
        del member_data[member]
        await save_member_data(member_data)
        await interaction.response.send_message(f"Les statistiques de {member} ont été réinitialisées.", ephemeral=True)
    else:
        await interaction.response.send_message(f"Membre {member} non trouvé.", ephemeral=True)
