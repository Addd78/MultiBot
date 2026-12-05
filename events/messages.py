from datetime import datetime

import discord

from core.bot import bot
from core.utils import create_small_embed
from modules.recrutement import QUESTIONS_LIST, REVIEW_CHANNEL_ID, RecruitmentDecisionView, load_response_data, save_response_data


RESTRICTED_CHANNEL_ID = 1567989811309060257
KICK_LOG_CHANNEL_ID = 1540113342247735396

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if message.channel.id == RESTRICTED_CHANNEL_ID:
        member = message.author
        message_content = message.content[:1000] or "Aucun contenu textuel"
        kick_success = False
        kick_error = None

        try:
            await message.delete()
        except discord.NotFound:
            pass
        except discord.Forbidden:
            print("[ERREUR] Impossible de supprimer le message.")
        except discord.HTTPException as e:
            print(f"[ERREUR] Suppression du message impossible : {e}")

        if isinstance(member, discord.Member):
            try:
                await member.kick(reason="Message envoyé dans un salon interdit.")
                kick_success = True
            except discord.Forbidden:
                kick_error = "Permissions insuffisantes ou rôle du bot trop bas."
                print(f"[ERREUR] Impossible d'expulser {member}.")
            except discord.HTTPException as e:
                kick_error = str(e)
                print(f"[ERREUR] Expulsion impossible : {e}")

        log_channel = bot.get_channel(KICK_LOG_CHANNEL_ID)

        if log_channel:
            embed = discord.Embed(
                title="🚫 Expulsion automatique",
                description=(
                    f"**Membre :** {member.mention}\n"
                    f"**Pseudo :** {member}\n"
                    f"**ID :** `{member.id}`\n"
                    f"**Salon :** {message.channel.mention}\n"
                    f"**Message :** {message_content}\n\n"
                    f"**Raison :** Message envoyé dans un salon interdit.\n"
                    f"**Expulsion :** {'Réussie' if kick_success else 'Échouée'}"
                    + (f"\n**Erreur :** {kick_error}" if kick_error else "")
                ),
                color=discord.Color.red(),
                timestamp=datetime.now(datetime.timezone.utc)
            )

            try:
                await log_channel.send(embed=embed)
            except discord.Forbidden:
                print("[ERREUR] Impossible d'envoyer le log.")
            except discord.HTTPException as e:
                print(f"[ERREUR] Envoi du log impossible : {e}")

        return

    data = load_response_data()
    channel_id_str = str(message.channel.id)

    if channel_id_str in data and data[channel_id_str]["status"] == "interview":
        ticket_info = data[channel_id_str]

        if message.author.id != ticket_info["user_id"]:
            return

        current_step = ticket_info["step"]
        ticket_info["answers"].append(message.content)

        next_step = current_step + 1

        if next_step < len(QUESTIONS_LIST):
            ticket_info["step"] = next_step
            save_response_data(data)
            await message.channel.send(
                f"**Question {next_step + 1}/{len(QUESTIONS_LIST)}** : {QUESTIONS_LIST[next_step]}"
            )
        else:
            ticket_info["status"] = "waiting_review"
            save_response_data(data)

            await message.channel.send(
                embed=create_small_embed(
                    "Merci ! Vos réponses ont été transmises au staff. ✅"
                )
            )

            staff_channel = bot.get_channel(REVIEW_CHANNEL_ID)

            if staff_channel:
                embed_review = discord.Embed(
                    title=f"Candidature de {message.author.name}",
                    description=(
                        f"Utilisateur : {message.author.mention} (`{message.author.id}`)\n"
                        f"Ticket : {message.channel.mention}"
                    ),
                    color=0xF1C40F
                )

                for i, question in enumerate(QUESTIONS_LIST):
                    answer = ticket_info["answers"][i]
                    if len(answer) > 1000:
                        answer = answer[:1000] + "..."
                    embed_review.add_field(
                        name=f"Q{i+1}: {question}",
                        value=answer,
                        inline=False
                    )

                view = RecruitmentDecisionView(
                    ticket_channel_id=message.channel.id,
                    user_id=message.author.id
                )

                sent_msg = await staff_channel.send(embed=embed_review, view=view)

                ticket_info["review_message_id"] = sent_msg.id
                save_response_data(data)

    await bot.process_commands(message)
