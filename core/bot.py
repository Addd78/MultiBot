import discord
from discord.ext import commands

from core.config import TOTO


debug = True
SERVER = True
intents = discord.Intents().all()

class PersistentViewBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix=commands.when_mentioned_or('!'), help_command=None, case_insensitive=True, intents=intents)

    async def setup_hook(self) -> None:
        from modules.avosmarques import AvoMarquesButtonView
        from modules.check_bc import PanelCheckBC
        from modules.recrutement import RemoteButtonView
        from modules.shop import LotSelector

        views = [RemoteButtonView(), AvoMarquesButtonView(), PanelCheckBC(), LotSelector()]
        for element in views:
            self.add_view(element)

bot = PersistentViewBot()

@bot.command()
async def sync(ctx):
    synced = await ctx.bot.tree.sync()
    server = bot.guilds[0]
    member_count = server.member_count
    await bot.change_presence(status=discord.Status.dnd, activity=discord.Activity(type=discord.ActivityType.watching, name=f"{member_count} membres"))
    await ctx.send(f"Synced {len(synced)} commands")

tree = bot.tree

def run_bot(token=TOTO, debug=False):
    if debug: print(bot._connection.loop)
    bot.run(token)
    if debug: print(bot._connection.loop)
    return bot._connection.loop.is_closed()
