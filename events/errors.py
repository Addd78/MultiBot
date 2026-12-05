import traceback
from datetime import datetime, timedelta

import discord
from discord.app_commands import AppCommandError

from core.bot import tree


@tree.error
async def on_app_command_error(interaction: discord.Interaction, error: AppCommandError):
	if isinstance(error, discord.app_commands.MissingPermissions):
		await interaction.response.send_message(f"Tu n'as pas la permission d'effectuer cette action !", ephemeral=True)
	elif isinstance(error, discord.app_commands.MissingAnyRole):
		await interaction.response.send_message(f"Tu n'as pas le rôle nécessaire pour effectuer cette action !", ephemeral=True)
	elif isinstance(error, discord.app_commands.BotMissingPermissions):
		await interaction.response.send_message(f"Le bot n'a pas la permission nécessaire pour effectuer cette action.", ephemeral=True)
	elif isinstance(error, discord.app_commands.CommandOnCooldown):
		await interaction.response.send_message(
			f"Tu as déjà fait cette commande récemment, réessaye {discord.utils.format_dt(datetime.now() + timedelta(seconds=round(error.retry_after)), style='R')}",
			ephemeral=True
		)
	else:
		traceback.print_exc()
