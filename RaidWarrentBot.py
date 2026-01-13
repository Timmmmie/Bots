import discord
from discord import app_commands
from discord.ext import commands

TOKEN = "MTQ2MDMwNDI4MzcwOTk5NzE1Nw.GoYBBU.eQvHaA2BKJ3VVT7jfwYQIJftNrKLZrONiVO888"

ALLOWED_ROLE_IDS = {
    1460179748385722521,
    1460184370601267211,
    1460028992479563899
}

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# In-memory storage
property_warrants = []

# ---------- ROLE CHECK ----------
def has_allowed_role(interaction: discord.Interaction) -> bool:
    return any(role.id in ALLOWED_ROLE_IDS for role in interaction.user.roles)

# ---------- SLASH COMMANDS ----------
@bot.tree.command(
    name="addpropertywarrant",
    description="Add a property warrant"
)
@app_commands.describe(
    description="Property description",
    location="Property location",
    reason="Reason for the warrant",
    proof="Proof / evidence"
)
async def add_property_warrant(
    interaction: discord.Interaction,
    description: str,
    location: str,
    reason: str,
    proof: str
):
    if not has_allowed_role(interaction):
        await interaction.response.send_message(
            "❌ You do not have permission to use this command.",
            ephemeral=True
        )
        return

    for p in property_warrants:
        if (
            p["description"].lower() == description.lower()
            and p["location"].lower() == location.lower()
        ):
            await interaction.response.send_message(
                "⚠️ This property already has an active warrant.",
                ephemeral=True
            )
            return

    property_warrants.append({
        "description": description,
        "location": location,
        "reason": reason,
        "proof": proof
    })

    embed = discord.Embed(
        title="✅ Property Warrant Added",
        color=0x2ECC71
    )
    embed.add_field(name="🧾 Description", value=description, inline=False)
    embed.add_field(name="📍 Location", value=location, inline=False)
    embed.add_field(name="📝 Reason", value=reason, inline=False)
    embed.add_field(name="📸 Proof", value=proof, inline=False)

    await interaction.response.send_message(embed=embed)

@bot.tree.command(
    name="removepropertywarrant",
    description="Remove a property warrant"
)
@app_commands.describe(
    description="Property description",
    location="Property location"
)
async def remove_property_warrant(
    interaction: discord.Interaction,
    description: str,
    location: str
):
    if not has_allowed_role(interaction):
        await interaction.response.send_message(
            "❌ You do not have permission to use this command.",
            ephemeral=True
        )
        return

    for p in property_warrants:
        if (
            p["description"].lower() == description.lower()
            and p["location"].lower() == location.lower()
        ):
            property_warrants.remove(p)

            embed = discord.Embed(
                title="🗑️ Property Warrant Removed",
                color=0xE74C3C
            )
            embed.add_field(name="🧾 Description", value=description, inline=False)
            embed.add_field(name="📍 Location", value=location, inline=False)

            await interaction.response.send_message(embed=embed)
            return

    await interaction.response.send_message(
        "❌ No matching property warrant found.",
        ephemeral=True
    )

# ---------- RAID PANEL WITH BUTTON SUPPORT ----------
class RaidPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # Persistent view

    # Button to view active property warrants (ephemeral, only for the user)
    @discord.ui.button(label="View Property Warrants", style=discord.ButtonStyle.primary)
    async def view_warrants(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not has_allowed_role(interaction):
            await interaction.response.send_message(
                "❌ You do not have permission to view the raid panel.",
                ephemeral=True
            )
            return

        if not property_warrants:
            text = "No active property warrants."
        else:
            text = "\n\n".join(
                f"🧾 **{p['description']}**\n"
                f"📍 `{p['location']}`\n"
                f"📝 *{p['reason']}*\n"
                f"📸 **Proof:** {p['proof']}"
                for p in property_warrants
            )

        embed = discord.Embed(
            title="🏴 Active Property Warrants",
            description=text,
            color=0x5A2470
        )

        # Ephemeral: only visible to the user who clicked
        await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(
    name="raidpanel",
    description="View active property warrants"
)
async def raidpanel(interaction: discord.Interaction):
    if not has_allowed_role(interaction):
        await interaction.response.send_message(
            "❌ You do not have permission to use this command.",
            ephemeral=True
        )
        return

    view = RaidPanelView()
    embed = discord.Embed(
        title="🏴 Raid Panel",
        description=(
            "To create new raid warrants, please go to the channel <#1460173186057375980>.\n\n"
            "Click the button below to view all active property warrants (only visible to you)."
        ),
        color=0x5A2470
    )

    await interaction.response.send_message(embed=embed, view=view)



# ---------- READY ----------
@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"✅ Logged in as {bot.user}")

bot.run(TOKEN)
