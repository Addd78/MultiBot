import discord
from discord.ext import commands

from core.bot import bot
from core.config import LOG_CHANNEL_ID
from core.utils import create_small_embed, get_emoji


@bot.tree.command(name='delete_all_channels')
@commands.has_permissions(manage_channels=True)
async def delete_all_channels(interaction: discord.Interaction):
    category = interaction.channel.category

    if category is None:
        await interaction.response.send_message("Ce salon n'appartient à aucune catégorie.")
        return

    for channel in category.channels:
        await channel.delete()

@bot.tree.command()
@discord.app_commands.checks.has_permissions(administrator=True)
async def ban(interaction: discord.Interaction, member: discord.Member, *, raison: str):
    '''Ban'''
    guild = interaction.guild
    embed_ = discord.Embed(
        title=f"{get_emoji('ban_emoji')} Ban {get_emoji('ban_emoji')}",
        description=f"Vous avez été banni du serveur Elysiium Faction pour la raison suivante : **{raison}**",
        color=discord.Color.red()
    )
    try:
        await member.send(embed=embed_)
        message = f"{member} à été banni {get_emoji('ban_emoji')}"
    except:
        message = f"Le message n'a pas pu être envoyé à {member} mais il a bien été banni"

    await guild.ban(member, reason=raison)

    log_channel = bot.get_channel(LOG_CHANNEL_ID)
    await log_channel.send(embed=create_small_embed(f'{member.mention} a été ban par {interaction.user.mention} pour {raison}'))

    await interaction.response.send_message(f"{get_emoji('yes_emoji')}", ephemeral=True)
