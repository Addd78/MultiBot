from datetime import datetime

import discord

from core.bot import bot
from core.config import LOG_CHANNEL_ID


@bot.event
async def on_member_join(member):
    log_channel = bot.get_channel(LOG_CHANNEL_ID)
    server = bot.guilds[0]
    member_count = server.member_count

@bot.event
async def on_member_remove(member):
    log_channel = bot.get_channel(LOG_CHANNEL_ID)
    server = bot.guilds[0]
    member_count = server.member_count
    await bot.change_presence(status=discord.Status.dnd, activity=discord.Activity(type=discord.ActivityType.watching, name=f"{member_count} membres"))
    embed = discord.Embed(
        title=f'{member.name} a quitté le serveur.',
        color=discord.Color.red(),
        timestamp=datetime.now()
    )

    await log_channel.send(embed=embed)

@bot.event
async def on_message_delete(message):
    log_channel = bot.get_channel(LOG_CHANNEL_ID)

    if log_channel is not None:
        embed = discord.Embed(
            title=f'Message supprimé de {message.author.name} dans #{message.channel.name}',
            description=f'{message.content} envoyé dans #{message.channel.name}',
            color=0x478487,
            timestamp=datetime.now()
        )

        await log_channel.send(embed=embed)
    else:
        print(f"Erreur : Le salon de logs avec l'ID {LOG_CHANNEL_ID} n'a pas été trouvé.")

@bot.event
async def on_app_command(interaction):
    log_channel = bot.get_channel(LOG_CHANNEL_ID)
    embed = discord.Embed(
        title=f'Commande exécutée par {interaction.author.name}',
        description=interaction.message.content,
        color=discord.Color.blue(),
        timestamp=datetime.now()
    )
    await log_channel.send(embed=embed)

@bot.listen("log_system")
async def log_system(message):
    if message.author.bot:
        return
    log_channel = bot.get_channel(LOG_CHANNEL_ID)
    if log_channel is not None:
        embed = discord.Embed(
            title=f'Message de {message.author.name} dans #{message.channel.name}',
            description=f'{message.content} dans #{message.channel.name}',
            color=discord.Color.teal(),
            timestamp=datetime.now()
        )

        await log_channel.send(embed=embed)
    else:
        print(f"Erreur : Le salon de logs avec l'ID {LOG_CHANNEL_ID} n'a pas été trouvé.")

@bot.event
async def on_voice_state_update(member, before, after):
    log_channel = bot.get_channel(LOG_CHANNEL_ID)
    if log_channel is not None:
        if before.channel is None and after.channel is not None:
            embed = discord.Embed(
                title=f'{member.name} a rejoint le salon vocal {after.channel.name}',
                color=discord.Color.green(),
                timestamp=datetime.now()
            )
            await log_channel.send(embed=embed)
        elif before.channel is not None and after.channel is None:
            embed = discord.Embed(
                title=f'{member.name} a quitté le salon vocal {before.channel.name}',
                color=discord.Color.red(),
                timestamp=datetime.now()
            )
            await log_channel.send(embed=embed)
    else:
        print(f"Erreur : Le salon de logs avec l'ID {LOG_CHANNEL_ID} n'a pas été trouvé.")

@bot.event
async def on_guild_role_update(before, after):
    log_channel = bot.get_channel(LOG_CHANNEL_ID)
    await log_channel.send(f'Changement de rôle sur le serveur: {before.name} a été mis à jour en {after.name} à {datetime.now()}')
