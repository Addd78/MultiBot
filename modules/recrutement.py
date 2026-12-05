import json
import os

import discord
from discord.utils import get

from core.bot import bot
from core.utils import create_embed, create_small_embed, get_emoji


CATEGORY_ID = 1345155050510483607
STAFF_ROLE_ID = 1349840772224127080
TICKET_LOG_CHANNEL_ID = 1355827008092766310
REMOTE_CHANNEL_ID = 1345063254635974827

REVIEW_CHANNEL_ID = 1443667319166341180
RESPONSE_FILE = "response_rc.json"
QUESTIONS_LIST = [
    "Quel est votre pseudo en jeu (IG) ?",
    "Pouvez-vous vous présenter brièvement (IRL) ?",
    "Comment et depuis quand connaissez-vous Paladium ?",
    "Quels sont vos domaines de prédilection sur Paladium ?",
    "Avez-vous déjà été sanctionné sur Paladium ? Si oui, pour quelle raison ?",
    "Pourquoi souhaitez-vous rejoindre une faction ?",
    "Êtes-vous prêt à vous investir dans la faction ?",
    "Quelles ont été vos anciennes factions ?",
    "Quels sont vos objectifs sur Paladium ?",
    "Quelles sont vos disponibilités ?"
]
def load_response_data():
    if not os.path.exists(RESPONSE_FILE):
        return {}
    try:
        with open(RESPONSE_FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return {}

def save_response_data(data):
    with open(RESPONSE_FILE, "w") as f:
        json.dump(data, f, indent=4)

def load_ticket_data_rc(file):
    try:
        with open(file, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_ticket_data_rc(file, data):
    with open(file, "w") as f:
        json.dump(data, f, indent=4)

@bot.tree.command(name="send_remote_button")
@discord.app_commands.checks.has_permissions(administrator=True)
async def send_remote_button_rc(interaction: discord.Interaction):
    """Envoyer l'embed des ticket + Bouton"""
    embed = discord.Embed(
        title=f"{get_emoji('crown_emoji')} Recrutement Mistral !",
        description="Pour candidater afin d'intégrer la Mistral, veuiillez interagir avec le bouton ci-dessous"
        )

    view = RemoteButtonView()
    remote_channel_rc = interaction.guild.get_channel(REMOTE_CHANNEL_ID)
    if remote_channel_rc:
        await remote_channel_rc.send(embed=embed, view=view)
        embed = create_small_embed(f"Panel envoyé avec succès {get_emoji('yes_emoji')}")
        await interaction.response.send_message(embed=embed, ephemeral=True)
    else:
        embed = create_small_embed(f"Le salon de télécommande spécifié n'a pas été trouvé {get_emoji('no_emoji')}")
        await interaction.response.send_message(embed=embed, ephemeral=True)

class RemoteButtonView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="📨 Ouvrir un Ticket", style=discord.ButtonStyle.primary, custom_id="open_ticket_rc")
    async def open_ticket_rc(self, interaction: discord.Interaction, button: discord.ui.Button):
        if CATEGORY_ID is None:
            await interaction.response.send_message("Erreur config catégorie.", ephemeral=True)
            return

        category_rc = interaction.guild.get_channel(CATEGORY_ID)
        if not category_rc or not isinstance(category_rc, discord.CategoryChannel):
            await interaction.response.send_message("Catégorie invalide.", ephemeral=True)
            return

        overwrites_rc = {
            interaction.guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True, read_message_history=True),
            get(interaction.guild.roles, id=STAFF_ROLE_ID): discord.PermissionOverwrite(read_messages=True, send_messages=True, read_message_history=True)
        }

        ticket_channel_rc = await category_rc.create_text_channel(f"recrut-{interaction.user.name}", overwrites=overwrites_rc)

        embed_conf = create_small_embed(f"Ticket créé : {ticket_channel_rc.mention} 🎫")
        await interaction.response.send_message(embed=embed_conf, ephemeral=True)

        log_channel_rc = interaction.guild.get_channel(TICKET_LOG_CHANNEL_ID)
        if log_channel_rc:
            embed_log = create_embed(title='Ouvert', description=f"{ticket_channel_rc.mention} créé par {interaction.user.mention}.", color=0xDFC57B)
            await log_channel_rc.send(embed=embed_log)

        embed_welcome = discord.Embed(
            title="Entretien de Recrutement",
            description=f"Bonjour {interaction.user.mention} !\nJe vais vous poser **{len(QUESTIONS_LIST)} questions**. Répondez simplement dans ce salon.\n\nCommençons !",
            color=0x3498db
        )
        await ticket_channel_rc.send(embed=embed_welcome)
        await ticket_channel_rc.send(f"**Question 1/{len(QUESTIONS_LIST)}** : {QUESTIONS_LIST[0]}")

        data = load_response_data()
        data[str(ticket_channel_rc.id)] = {
            "user_id": interaction.user.id,
            "channel_id": ticket_channel_rc.id,
            "step": 0,
            "answers": [],
            "status": "interview"
        }
        save_response_data(data)

class RecruitmentDecisionView(discord.ui.View):
    def __init__(self, ticket_channel_id, user_id):
        super().__init__(timeout=None)
        self.ticket_channel_id = ticket_channel_id
        self.user_id = user_id

    @discord.ui.button(label="Accepter", style=discord.ButtonStyle.success, emoji="✅", custom_id="accept_candid")
    async def accept_button(self, interaction: discord.Interaction, button: discord.ui.Button):

        try:
            await interaction.message.delete()
        except:
            pass

        ticket_channel = interaction.guild.get_channel(self.ticket_channel_id)
        candidate_member = interaction.guild.get_member(self.user_id)

        if ticket_channel:
            embed_accept = discord.Embed(
                title="Candidature Acceptée ! 🎉",
                description=f"Félicitations {candidate_member.mention if candidate_member else ''}, votre candidature a été validée !\nUn membre du staff va bientôt prendre le relais.",
                color=0x2ECC71
            )
            await ticket_channel.send(embed=embed_accept)

            if candidate_member:
                await ticket_channel.edit(name=f"✅-accepté-{candidate_member.name}")

        self.clean_data()
        await interaction.response.send_message(f"Candidature acceptée par {interaction.user.mention}.", ephemeral=True)

    @discord.ui.button(label="Refuser", style=discord.ButtonStyle.danger, emoji="❌", custom_id="reject_candid")
    async def reject_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.message.delete()
        except:
            pass

        ticket_channel = interaction.guild.get_channel(self.ticket_channel_id)
        candidate_member = interaction.guild.get_member(self.user_id)

        if candidate_member:
            try:
                embed_mp = discord.Embed(
                    title="Recrutement Mistral",
                    description="Nous sommes au regret de vous annoncer que votre candidature n'a pas été retenue.\nBonne continuation.",
                    color=0xE74C3C
                )
                await candidate_member.send(embed=embed_mp)
            except:
                pass

        if ticket_channel:
            await ticket_channel.delete()

            log_channel = interaction.guild.get_channel(TICKET_LOG_CHANNEL_ID)
            if log_channel:
                 await log_channel.send(embed=create_embed("Fermeture", f"Ticket refusé et fermé par {interaction.user.mention}", 0xE74C3C))

        self.clean_data()
        await interaction.response.send_message(f"Candidature refusée par {interaction.user.mention}.", ephemeral=True)

    def clean_data(self):
        data = load_response_data()
        if str(self.ticket_channel_id) in data:
            del data[str(self.ticket_channel_id)]
            save_response_data(data)

class TicketActionView(discord.ui.View):
    def __init__(self, ticket_channel_id_rc, user_id_rc):
        super().__init__(timeout=None)
        self.ticket_channel_id_rc = ticket_channel_id_rc
        self.user_id_rc = user_id_rc

    @discord.ui.button(label="Fermer le Ticket", style=discord.ButtonStyle.danger, custom_id="close_ticket")
    async def close_ticket_rc(self, interaction: discord.Interaction, button: discord.ui.Button):
        role_rc = get(interaction.guild.roles, id=STAFF_ROLE_ID)
        if role_rc not in interaction.user.roles:
            small_embed = create_small_embed(f"Vous n'avez pas les permissions pour fermer ce ticket, veuillez annuler votre demande {get_emoji('no_emoji')}")
            await interaction.response.send_message(embed=small_embed, ephemeral=True)
            return

        log_channel_rc = interaction.guild.get_channel(1121377434160345118)
        ticket_channel_rc = interaction.guild.get_channel(self.ticket_channel_id_rc)
        if ticket_channel_rc:
            embed_log_rc = create_embed(title="Fermeture", description=f"{ticket_channel_rc.name} fermé par {interaction.user.mention}.", color=0xDFC57B)
            await log_channel_rc.send(embed=embed_log_rc)
            await ticket_channel_rc.delete()
            user_rc = interaction.user
            embed_mp_rc = create_small_embed(f"Ticket fermé avec succès.{get_emoji('yes_emoji')}")
            await user_rc.send(embed=embed_mp_rc)

            all_tickets_rc = load_ticket_data_rc("ticket_recrutement.json")
            if str(self.user_id_rc) in all_tickets_rc:
                del all_tickets_rc[str(self.user_id_rc)]
                save_ticket_data_rc("ticket_recrutement.json", all_tickets_rc)

    @discord.ui.button(label="Annuler la Demande", style=discord.ButtonStyle.secondary, custom_id="cancel_ticket")
    async def cancel_ticket_rc(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id_rc:
            embed_stop_rc = create_small_embed(f"Seul l'utilisateur ayant ouvert le ticket peut annuler la demande {get_emoji('no_emoji')}")
            await interaction.response.send_message(embed=embed_stop_rc, ephemeral=True)
            return

        ticket_channel_rc = interaction.guild.get_channel(self.ticket_channel_id_rc)
        if ticket_channel_rc:
            await ticket_channel_rc.delete()
            log_channel_rc = interaction.guild.get_channel(TICKET_LOG_CHANNEL_ID)
            if log_channel_rc:
                embed_log2_rc = create_embed(title="Annulation de Ticket", description=f"Ticket {ticket_channel_rc.name} annulé par {interaction.user.mention}.", color=0xDFC57B)
                user_rc = interaction.user
                await user_rc.send(embed=embed_log2_rc)
                await log_channel_rc.send(embed=embed_log2_rc)

            all_tickets_rc = load_ticket_data_rc("ticket_recrutement.json")
            if str(self.user_id_rc) in all_tickets_rc:
                del all_tickets_rc[str(self.user_id_rc)]
                save_ticket_data_rc("ticket_recrutement.json", all_tickets_rc)
