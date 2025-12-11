import discord
import asyncio
import json
import logging
from TikTokLive import TikTokLiveClient
from discord.ext import tasks
import os
from dotenv import load_dotenv
from calendar_manager import CalendarManager
from calendar_renderer import CalendarRenderer
from datetime import datetime, timedelta

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load configuration
try:
    with open('config.json', 'r') as f:
        config = json.load(f)
except FileNotFoundError:
    logger.error("config.json not found. Please create it.")
    exit(1)

DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
CHANNEL_ID = config.get('channel_id')
TIKTOK_USERS = config.get('tiktok_users', [])
CHECK_INTERVAL = config.get('check_interval', 60)

if not DISCORD_TOKEN or not CHANNEL_ID:
    logger.error("Missing configuration values in config.json")
    exit(1)

# Initialize Discord Client
intents = discord.Intents.default()
client = discord.Client(intents=intents)
tree = discord.app_commands.CommandTree(client)

# State tracking to avoid duplicate notifications
# Dictionary to store the last known live status: {username: is_live (bool)}
live_status = {user: False for user in TIKTOK_USERS}

def save_config():
    """Saves the current configuration to config.json"""
    config['tiktok_users'] = TIKTOK_USERS
    try:
        with open('config.json', 'w') as f:
            json.dump(config, f, indent=4)
        logger.info("Configuration saved.")
    except Exception as e:
        logger.error(f"Failed to save configuration: {e}")

async def check_tiktok_live(username):
    """
    Checks if a TikTok user is live.
    Returns True if live, False otherwise.
    """
    try:
        # We create a new client for each check to avoid long-running connection issues or state persistence problems
        # for a simple check. However, TikTokLiveClient is designed to connect.
        # For just checking 'is_live', we can use the client context manager or just instantiate.
        # The library's is_live() method is an async method on the client.
        
        tt_client = TikTokLiveClient(unique_id=username)
        # is_live is an async method that fetches the room status
        is_live = await tt_client.is_live()
        return is_live
    except Exception as e:
        logger.error(f"Error checking status for {username}: {e}")
        return False



# Initialize Managers
calendar_manager = CalendarManager()
calendar_renderer = CalendarRenderer()

@tree.command(name="ajouter_utilisateur", description="Ajouter un utilisateur TikTok à surveiller")
async def add_user(interaction: discord.Interaction, username: str):
    if username in TIKTOK_USERS:
        await interaction.response.send_message(f"L'utilisateur **{username}** est déjà surveillé.", ephemeral=True)
        return
    
    TIKTOK_USERS.append(username)
    live_status[username] = False # Initialize status
    save_config()
    await interaction.response.send_message(f"**{username}** a été ajouté à la liste de surveillance.", ephemeral=True)
    logger.info(f"Added user: {username}")

@tree.command(name="supprimer_utilisateur", description="Retirer un utilisateur TikTok de la surveillance")
async def remove_user(interaction: discord.Interaction, username: str):
    if username not in TIKTOK_USERS:
        await interaction.response.send_message(f"L'utilisateur **{username}** n'est pas dans la liste de surveillance.", ephemeral=True)
        return
    
    TIKTOK_USERS.remove(username)
    if username in live_status:
        del live_status[username]
    save_config()
    await interaction.response.send_message(f"**{username}** a été retiré de la liste de surveillance.", ephemeral=True)
    logger.info(f"Removed user: {username}")

@tree.command(name="lister_utilisateurs", description="Lister tous les utilisateurs TikTok surveillés")
async def list_users(interaction: discord.Interaction):
    if not TIKTOK_USERS:
        await interaction.response.send_message("Aucun utilisateur n'est actuellement surveillé.", ephemeral=True)
        return
    
    user_list = "\n".join([f"- {user}" for user in TIKTOK_USERS])
    await interaction.response.send_message(f"**Utilisateurs surveillés :**\n{user_list}", ephemeral=True)

# Calendar Commands

@tree.command(name="ajouter_live", description="Ajouter un événement live planifié")
async def add_live(interaction: discord.Interaction, username: str, title: str, from_date: str, to_date: str):
    """
    Adds a live event.
    Format for dates: YYYY-MM-DD HH:MM
    """
    try:
        start_dt = datetime.strptime(from_date, "%Y-%m-%d %H:%M")
        end_dt = datetime.strptime(to_date, "%Y-%m-%d %H:%M")
    except ValueError:
        await interaction.response.send_message("Format de date invalide. Veuillez utiliser `YYYY-MM-DD HH:MM` (ex: 2023-10-27 14:00).", ephemeral=True)
        return

    if end_dt <= start_dt:
        await interaction.response.send_message("La date de fin doit être après la date de début.", ephemeral=True)
        return

    event_id = calendar_manager.add_event(username, title, start_dt, end_dt)
    await interaction.response.send_message(f"Événement ajouté ! ID : `{event_id}`\n**{title}** par {username}\nDe : {start_dt}\nÀ : {end_dt}", ephemeral=True)

@tree.command(name="lister_lives", description="Lister les lives. Optionnel : mois/année/utilisateur pour filtrer.")
async def list_lives(interaction: discord.Interaction, month: int = None, year: int = None, username: str = None):
    if month is None:
        # List all events
        events = calendar_manager.get_all_events()
        title = "Tous les événements planifiés"
    else:
        if year is None:
            year = datetime.now().year
        events = calendar_manager.get_events_by_month(year, month)
        title = f"Événements pour {month}/{year}"

    # Filter by username if provided
    if username:
        events = [e for e in events if e['username'].lower() == username.lower()]
        title += f" (Utilisateur : {username})"

    if not events:
        await interaction.response.send_message(f"Aucun événement trouvé.", ephemeral=True)
        return

    embed = discord.Embed(title=title, color=discord.Color.blue())
    
    for event in events:
        start_dt = datetime.fromisoformat(event['start'])
        end_dt = datetime.fromisoformat(event['end'])
        
        value = f"**Utilisateur :** {event['username']}\n" \
                f"**Début :** {start_dt.strftime('%Y-%m-%d %H:%M')}\n" \
                f"**Fin :** {end_dt.strftime('%Y-%m-%d %H:%M')}\n" \
                f"**ID :** `{event['id']}`"
        
        embed.add_field(name=event['title'], value=value, inline=False)
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

@tree.command(name="afficher_calendrier_lives", description="Afficher un calendrier visuel des événements")
async def show_lives_calendar(interaction: discord.Interaction, month: int, year: int = None):
    if year is None:
        year = datetime.now().year
        
    await interaction.response.defer() # Image generation might take a moment
    
    events = calendar_manager.get_events_by_month(year, month)
    image_buffer = calendar_renderer.generate_month_image(year, month, events)
    
    file = discord.File(fp=image_buffer, filename=f"calendrier_{year}_{month}.png")
    await interaction.followup.send(file=file)

@tree.command(name="afficher_calendrier_jour", description="Afficher un calendrier visuel pour un jour spécifique (0=Aujourd'hui, 1=Demain...)")
async def show_calendar_day(interaction: discord.Interaction, days: int = 0):
    await interaction.response.defer()
    
    target_date = datetime.now().date() + timedelta(days=days)
    events = calendar_manager.get_events_by_date(target_date)
    
    image_buffer = calendar_renderer.generate_day_image(target_date, events)
    
    file = discord.File(fp=image_buffer, filename=f"calendrier_jour_{target_date}.png")
    await interaction.followup.send(file=file)

@tree.command(name="supprimer_live", description="Supprimer un événement live planifié par son ID")
async def remove_live(interaction: discord.Interaction, event_id: str):
    success = calendar_manager.remove_event(event_id)
    if success:
        await interaction.response.send_message(f"Événement `{event_id}` supprimé.", ephemeral=True)
    else:
        await interaction.response.send_message(f"Événement avec l'ID `{event_id}` non trouvé.", ephemeral=True)

@tasks.loop(seconds=CHECK_INTERVAL)
async def monitor_tiktok_users():
    """
    Loop to check the status of TikTok users and send notifications.
    """
    logger.info("Checking TikTok users status...")
    channel = client.get_channel(CHANNEL_ID)
    if not channel:
        logger.error(f"Channel with ID {CHANNEL_ID} not found. Make sure the bot is in the server and has access.")
        return

    # Create a copy of the list to iterate over, in case it's modified during iteration
    current_users = list(TIKTOK_USERS)
    
    for username in current_users:
        is_live = await check_tiktok_live(username)
        
        # If user was not live and is now live -> Notify
        if is_live and not live_status.get(username, False):
            logger.info(f"{username} is LIVE! Sending notification.")
            try:
                await channel.send(f"🚨 **{username}** est en LIVE sur TikTok ! \nhttps://www.tiktok.com/@{username}/live")
            except Exception as e:
                logger.error(f"Failed to send message: {e}")
            
            live_status[username] = True
        
        # If user was live and is now offline -> Update status but don't notify (usually)
        elif not is_live and live_status.get(username, False):
            logger.info(f"{username} is now offline.")
            live_status[username] = False
        
        # Else: Status hasn't changed, do nothing.
        
        # Small delay between checks to be nice to APIs if we have many users
        await asyncio.sleep(1)

@monitor_tiktok_users.before_loop
async def before_monitor():
    await client.wait_until_ready()

@client.event
async def on_ready():
    await tree.sync()
    logger.info(f'Logged in as {client.user} (ID: {client.user.id})')
    logger.info(f'Monitoring users: {", ".join(TIKTOK_USERS)}')
    monitor_tiktok_users.start()

if __name__ == "__main__":
    try:
        client.run(DISCORD_TOKEN)
    except Exception as e:
        logger.error(f"Error running bot: {e}")
