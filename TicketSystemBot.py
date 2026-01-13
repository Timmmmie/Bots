import discord
from discord.ext import commands
import io
import asyncio

# ------------------------------
# CONFIG
# ------------------------------
TOKEN = "MTQ1OTk3OTI1NDM1NDgwNDgwOA.GnNP8D.ioH79wv5V7ywfq83VpUpC8ujQPOxS0sb1b-N5E"
ALLOWED_ROLE_ID = 1459982620124254391
TRANSCRIPT_CHANNEL_ID = 1459973485488246866
MAX_TICKETS_PER_USER = 2

AUTO_CLOSE_SECONDS = 86400  # ⏱️ 24 HOURS

# ------------------------------
# INTENTS
# ------------------------------
intents = discord.Intents.default()
intents.guilds = True
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ------------------------------
# HELPER: COUNT USER TICKETS
# ------------------------------
def count_user_tickets(guild: discord.Guild, user: discord.Member) -> int:
    count = 0
    for channel in guild.text_channels:
        if channel.topic == f"ticket-owner:{user.id}":
            count += 1
    return count

# ------------------------------
# CLOSE TICKET FUNCTION
# ------------------------------
async def close_ticket(channel: discord.TextChannel, reason="Closed"):
    guild = channel.guild
    log_channel = guild.get_channel(TRANSCRIPT_CHANNEL_ID)

    owner_id = None
    if channel.topic and channel.topic.startswith("ticket-owner:"):
        owner_id = int(channel.topic.split(":")[1])

    ticket_owner = guild.get_member(owner_id) if owner_id else None

    transcript_lines = []
    async for message in channel.history(limit=None, oldest_first=True):
        timestamp = message.created_at.strftime("%Y-%m-%d %H:%M:%S")
        author = f"{message.author} ({message.author.id})"
        content = message.content or ""

        if message.attachments:
            for a in message.attachments:
                content += f"\n[Attachment] {a.url}"

        transcript_lines.append(f"[{timestamp}] {author}: {content}")

    transcript_text = "\n".join(transcript_lines) or "No messages."

    file = discord.File(
        io.BytesIO(transcript_text.encode()),
        filename=f"{channel.name}-transcript.txt"
    )

    if log_channel:
        await log_channel.send(
            content=f"📁 **Transcript for `{channel.name}`** ({reason})",
            file=file
        )

    if ticket_owner:
        try:
            dm_file = discord.File(
                io.BytesIO(transcript_text.encode()),
                filename=f"{channel.name}-transcript.txt"
            )
            await ticket_owner.send(
                content=f"📁 **Your ticket transcript** ({reason})",
                file=dm_file
            )
        except discord.Forbidden:
            pass

    await channel.delete()

# ------------------------------
# CLOSE BUTTON
# ------------------------------
class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.danger, emoji="❌")
    async def close(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        await close_ticket(interaction.channel, reason="Manually closed")

# ------------------------------
# AUTO CLOSE TASK
# ------------------------------
async def auto_close_if_no_response(channel: discord.TextChannel, user_id: int):
    await asyncio.sleep(AUTO_CLOSE_SECONDS)

    async for message in channel.history(limit=100):
        if message.author.id == user_id:
            return  # User responded → keep ticket open

    await close_ticket(channel, reason="No response within 24 hours")

# ------------------------------
# TICKET TYPE VIEW
# ------------------------------
class TicketTypeView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    async def create_ticket(self, interaction, title, message):
        guild = interaction.guild
        member = interaction.user

        if count_user_tickets(guild, member) >= MAX_TICKETS_PER_USER:
            await interaction.response.send_message(
                f"❌ You already have **{MAX_TICKETS_PER_USER} open tickets**.",
                ephemeral=True
            )
            return

        channel_name = f"{title}-{member.name}".lower().replace(" ", "-")

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            member: discord.PermissionOverwrite(view_channel=True, send_messages=True)
        }

        channel = await guild.create_text_channel(
            channel_name,
            overwrites=overwrites,
            topic=f"ticket-owner:{member.id}"
        )

        embed = discord.Embed(
            title=f"🎫 {title}",
            description=message,
            color=0x00BFFF
        )
        embed.set_footer(
            text="If you do not respond within 24 hours, the ticket is automatically closed."
        )

        await channel.send(member.mention, embed=embed, view=CloseTicketView())
        await interaction.response.send_message(
            f"✅ Ticket created: {channel.mention}",
            ephemeral=True
        )

        bot.loop.create_task(auto_close_if_no_response(channel, member.id))

    # ---------------- BUTTONS ----------------

    @discord.ui.button(label="General Support", style=discord.ButtonStyle.primary, emoji="💬")
    async def general(self, interaction, button):
        await self.create_ticket(
            interaction,
            "General Support",
            "**Please fill this out, if not, ticket is instantly closed:**\n\n"
            "• Steam link\n"
            "• Reason for opening ticket"
        )

    @discord.ui.button(label="Player Refund", style=discord.ButtonStyle.green, emoji="💰")
    async def refund(self, interaction, button):
        await self.create_ticket(
            interaction,
            "Player Refund",
            "**Please fill this out, if not, ticket is instantly closed:**\n\n"
            "• Steam link\n"
            "• Reason for refund\n"
            "• Proof"
        )

    @discord.ui.button(label="Player Report", style=discord.ButtonStyle.secondary, emoji="📝")
    async def player_report(self, interaction, button):
        await self.create_ticket(
            interaction,
            "Player Report",
            "**Please fill this out, if not, ticket is instantly closed:**\n\n"
            "• Steam link\n"
            "• Player name\n"
            "• Reason for report\n"
            "• Proof"
        )

    @discord.ui.button(label="Staff Report", style=discord.ButtonStyle.danger, emoji="👮")
    async def staff_report(self, interaction, button):
        await self.create_ticket(
            interaction,
            "Staff Report",
            "**Please fill this out, if not, ticket is instantly closed:**\n\n"
            "• Steam link\n"
            "• Staff name (Full name!)\n"
            "• Reason for report\n"
            "• Proof"
        )

    @discord.ui.button(label="Bug Report", style=discord.ButtonStyle.blurple, emoji="🐛")
    async def bug_report(self, interaction, button):
        await self.create_ticket(
            interaction,
            "Bug Report",
            "**Please fill this out, if not, ticket is instantly closed:**\n\n"
            "• Steam link\n"
            "• Explain what the bug is"
        )

# ------------------------------
# SLASH COMMAND
# ------------------------------
@bot.event
async def on_ready():
    print(f"{bot.user} is online!")
    await bot.tree.sync()
    print("Slash commands synced.")

@bot.tree.command(name="ticket", description="Open a ticket")
async def ticket(interaction: discord.Interaction):
    role = interaction.guild.get_role(ALLOWED_ROLE_ID)

    if role not in interaction.user.roles:
        await interaction.response.send_message(
            "❌ You do not have permission to open tickets.",
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title="🎫 Ticket System",
        description="Select the type of ticket you want to open:",
        color=0xFF69B4
    )

    await interaction.response.send_message(embed=embed, view=TicketTypeView())

# ------------------------------
# RUN BOT
# ------------------------------
bot.run(TOKEN)
