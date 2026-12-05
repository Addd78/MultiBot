import json
import os

import discord

from core.bot import bot
from core.config import faction, perm, staff_role
from core.utils import create_small_embed, get_emoji


def load_coin_balances():
    try:
        with open("coin_balances.json", "r") as f:
            coin_balances = json.load(f)
        return coin_balances
    except FileNotFoundError:
        return None

if not os.path.isfile("coin_balances.json"):
    with open("coin_balances.json", "w") as f:
        json.dump({}, f)
try:
    with open("coin_balances.json", "r") as f:
        coin_balances = json.load(f)
except FileNotFoundError:
    coin_balances = {}

@bot.tree.command()
@discord.app_commands.checks.has_any_role(staff_role, perm)
async def g_coin(interaction: discord.Interaction, member: discord.Member, amount: int):
    """Attribuer des coins à un membre spécifié."""
    member_id_str = str(member.id)
    if member_id_str not in coin_balances:
        coin_balances[member_id_str] = 0
    old_balance = coin_balances.get(member_id_str, 0)
    coin_balances[member_id_str] += amount
    new_balance = coin_balances[member_id_str]
    embed=create_small_embed(f"{member.mention} a reçu```{amount}``` {get_emoji('coin_emoji')}.")
    await interaction.response.send_message(embed=embed, ephemeral=True)
    save_coin_balances()

@bot.tree.command()
@discord.app_commands.checks.has_any_role(staff_role, perm)
async def r_coin(interaction: discord.Interaction, member: discord.Member, amount: int):
    """Retirer des coins"""
    member_id_str = str(member.id)
    if member_id_str not in coin_balances:
        embed=create_small_embed(f"{member.mention} n'a pas de solde de coins existant.")
        await interaction.response.send_message(embed=embed, ephemeral=True)
    else:
        old_balance = coin_balances[member_id_str]
        coin_balances[member_id_str] = max(0, old_balance - amount)
        new_balance = coin_balances[member_id_str]
        embed=create_small_embed(f"{member.mention} a perdu ```{amount}``` {get_emoji('coin_emoji')}.")
        await interaction.response.send_message(embed=embed, ephemeral=True)
        save_coin_balances()

@bot.tree.command()
@discord.app_commands.checks.has_any_role(staff_role, perm)
async def user(interaction: discord.Interaction, member: discord.Member):
    """Obtenir le solde de coins d'un membre"""
    try:
        with open("coin_balances.json", "r") as f:
            coin_balances = json.load(f)
            member_id_str = str(member.id)
            if member_id_str in coin_balances:
                balance = coin_balances[member_id_str]
                embed=create_small_embed(f"Le solde de {member.mention} est de ```{balance}``` {get_emoji('coin_emoji')}")
                await interaction.response.send_message(embed=embed, ephemeral=True)
            else:
                embed=create_small_embed(f"L'utilisateur {member.mention} n'a pas de solde de coins existant.")
                await interaction.response.send_message(embed=embed, ephemeral=True)
    except FileNotFoundError:
        embed=create_small_embed(f"Le fichier 'coin_balances.json' n'existe pas ou est vide{get_emoji('red_emoji')}")
        await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command()
@discord.app_commands.checks.has_any_role(faction, perm)
async def coins(interaction):
    """Obtenir votre propre solde de coins"""
    user_id = interaction.user.id
    try:
        with open("coin_balances.json", "r") as f:
            coin_balances = json.load(f)
            if str(user_id) in coin_balances:
                balance = coin_balances[str(user_id)]
                embed = create_small_embed(f"Vous possédez : `{balance}` {get_emoji('coin_emoji')}.")
                message = await interaction.response.send_message(embed=embed, ephemeral=True)
            else:
                embed = create_small_embed(f"Vous n'avez pas de solde de coins existant.{get_emoji('no_emoji')}")
                await interaction.response.send_message(embed=embed, ephemeral=True)
    except FileNotFoundError:
        embed=create_small_embed(f"Le fichier de sauvegarde n'existe pas ou est vide. {get_emoji('no_emoji')} Contact Addd_78 d'urgence !_ {get_emoji('ailes_emoji')}")
        await interaction.response.send_message(embed=embed, ephemeral=True)
def save_coin_balances():
    with open("coin_balances.json", "w") as f:
        json.dump(coin_balances, f)

@bot.tree.command()
@discord.app_commands.checks.has_any_role(faction, perm)
async def baltop(interaction):
    """Obtenir le baltop des coins de la faction"""
    with open("coin_balances.json", "r") as file:
        coin_balances = json.load(file)
    sorted_users = sorted(coin_balances.items(), key=lambda x: x[1], reverse=True)

    embed = discord.Embed(title="Classement des utilisateurs par solde de coins", color=discord.Color.red())

    field_str = ""
    for index, (user_id, balance) in enumerate(sorted_users, start=1):
        user = interaction.guild.get_member(int(user_id))
        username = user.name if user else f"Utilisateur inconnu ({user_id})"
        field_name = f"{index}. {username}"
        field_value = f"{balance} {get_emoji('coin_emoji')}"
        if len(field_str) + len(field_name) + len(field_value) + 5 > 1024:
            break
        field_str += f"{field_name}: {field_value}\n"
    embed.description = field_str
    await interaction.response.send_message(embed=embed, ephemeral=True)
