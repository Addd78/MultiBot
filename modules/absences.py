import json
from datetime import datetime

import discord
from discord.ext import tasks

from core.bot import bot
from core.utils import create_small_embed, get_emoji


@bot.tree.command()
@discord.app_commands.checks.has_role(1345149416239271967)
async def absence(interaction: discord.Interaction, raison: str, date: str) -> None:
    """Absence : JJ/MM/AAAA"""
    if 1345344191370231809 in [x.id for x in interaction.user.roles]:
        await interaction.response.send_message('Tu es déjà absent(e) !')
        return
    try:
        if datetime.strptime(date, '%d/%m/%Y') < datetime.now():
            await interaction.response.send_message(
                create_small_embed(f"La date n'est pas valide, merci de recommencer avec une date valide {get_emoji('no_emoji')}"),
                ephemeral=True
            )
            return
    except:
        await interaction.response.send_message(
            create_small_embed(f"La date n'est pas valide, merci de recommencer avec une date valide {get_emoji('no_emoji')}"),
            ephemeral=True
        )
        return

    with open('absence.json', 'r') as f:
        ab = json.load(f)

    if date in ab.keys():
        ab[date][interaction.user.id] = raison
    else:
        ab[date] = {interaction.user.id: raison}

    with open('absence.json', 'w') as f:
        json.dump(ab, f, indent=6)

    chanel = bot.get_channel(1345344480949174302)
    embed = discord.Embed(
        title=None,
        description=f"{interaction.user.mention} est absent jusqu'au {date} pour {raison}",
        color=0x191b97
    )
    await chanel.send(embed=embed)

    role = interaction.guild.get_role(1345344191370231809)
    await interaction.user.add_roles(role)
    embed=create_small_embed(f"Votre absence a bien été prise en compte {get_emoji('yes_emoji')}")
    await interaction.response.send_message(
        embed=embed,
        ephemeral=True
    )

@tasks.loop(seconds = 360)
async def abs():
	with open('absence.json', 'r') as f:
		ab = json.load(f)
	a = []
	guild=bot.get_guild(790367917812088864)
	for date in ab.keys():
		if datetime.strptime(date,'%d/%m/%Y') < datetime.now():
			for personne in ab[date].keys():
				memb = guild.get_member(int(personne))
				role = guild.get_role(1345344191370231809)
				if memb != None:
					await memb.remove_roles(role)
				else:
					test = bot.get_channel(1345344480949174302)
					await test.send(f'Il y a eu un problème avec l\'absence de <@{personne}>')
		a.append(date)
	for date in a:
		ab.pop(date)
	with open('absence.json', 'w') as f:
		json.dump(ab, f, indent=6)
