from core.bot import SERVER, TOTO, bot, run_bot

import events.errors
import events.logs
import events.messages
import modules.absences
import modules.avosmarques
import modules.check_bc
import modules.coins
import modules.moderation
import modules.paladium
import modules.recrutement
import modules.shop
import modules.stats

if SERVER:
    run_bot()
else:
    bot.run(TOTO)
