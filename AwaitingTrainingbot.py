import discord
from discord.ext import tasks, commands
import json
import asyncio
from datetime import datetime, timedelta

TOKEN = "MTQ2MDMzOTU2NjgwNzQ4MjQ1OQ.G33zb_.NSRlI8yGGYD-jwZ452tgKeVub7t_Lfd5HWB9wk"
GUILD_ID = 1460012975707521263  # Replace with your guild/server ID
ROLE_ID = 1460029360739455069  # Role to monitor
CHECK_INTERVAL = 60 * 60  # Check every hour (in seconds)
DATA_FILE = "role_tracking.json"

intents = discord.Intents.default()
intents.members = True  # Needed to fetch members

bot = commands.Bot(command_prefix="!", intents=intents)

# Load or initialize role tracking data
try:
    with open(DATA_FILE, "r") as f:
        role_data = json.load(f)
except FileNotFoundError:
    role_data = {}

# Helper function to save JSON
def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(role_data, f, indent=4)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}!")
    check_roles.start()

@tasks.loop(seconds=CHECK_INTERVAL)
async def check_roles():
    guild = bot.get_guild(GUILD_ID)
    if not guild:
        print("Guild not found!")
        return

    await guild.fetch_members().flatten()  # Make sure we have all members

    for member in guild.members:
        # Skip bots
        if member.bot:
            continue

        # Check if member has the role
        role = discord.utils.get(member.roles, id=ROLE_ID)
        if role:
            # If member not tracked yet, add timestamp
            if str(member.id) not in role_data:
                role_data[str(member.id)] = datetime.utcnow().isoformat()
                save_data()
            else:
                # Check if 3 weeks have passed
                assigned_at = datetime.fromisoformat(role_data[str(member.id)])
                if datetime.utcnow() - assigned_at >= timedelta(weeks=3):
                    try:
                        await member.remove_roles(role, reason="Role expired after 3 weeks")
                        print(f"Removed role from {member.name}")
                        role_data.pop(str(member.id))  # Remove from tracking
                        save_data()
                    except Exception as e:
                        print(f"Failed to remove role from {member.name}: {e}")
        else:
            # If they no longer have the role, remove tracking
            if str(member.id) in role_data:
                role_data.pop(str(member.id))
                save_data()

bot.run(TOKEN)
