import discord
from discord.ext import commands
from discord import app_commands
import requests
import asyncio
from config import BOT_TOKEN, CHANNEL_ID, DEFAULT_DOMAIN_URL, DEFAULT_CHECK_INTERVAL, TIMEOUT, MINIMUM_CHECK_INTERVAL

DOMAIN_URL = DEFAULT_DOMAIN_URL
CHECK_INTERVAL = DEFAULT_CHECK_INTERVAL
MONITOR_ENABLED = True
intents = discord.Intents.default()
bot = commands.Bot(command_prefix='!', intents=intents)


def check_domain_alive(url):
    try:
        r = requests.get(
            url,
            timeout=TIMEOUT,
            allow_redirects=False,
            headers={"User-Agent": "DomainWatchBot/1.0"}
        )

        # Any response = OK
        return True

    except (
        requests.exceptions.ConnectionError,
        requests.exceptions.Timeout,
        requests.exceptions.SSLError
    ):
        return False


def load_status():
    try:
        with open("status.txt", "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        return "alive"


def save_status(status):
    with open("status.txt", "w") as f:
        f.write(status)


async def domain_monitor():
    await bot.wait_until_ready()

    while not bot.is_closed():
        if not MONITOR_ENABLED:
            await asyncio.sleep(1)
            continue

        channel = bot.get_channel(CHANNEL_ID)
        if channel is None:
            print("❌ Channel not found use ``/set_channel`` in the desired channel to set it.")
            await asyncio.sleep(CHECK_INTERVAL)
            continue

        alive = await asyncio.to_thread(check_domain_alive, DOMAIN_URL)
        last_status = load_status()

        # ALIVE -> DEAD : send alert
        if not alive and last_status == "alive":
            await channel.send(
                f"🚨 **@here UNREACHABLE SERVICE**\n"
                f"The currently monitored domain is unreachable.\n"
                f"➡️ Please find the new active domain and use `/set_url` to update it.\n\n"
                f"{DOMAIN_URL}"
            )
            save_status("dead")

        # DEAD -> ALIVE : silent reset
        elif alive and last_status == "dead":
            save_status("alive")

        # Split sleep → dynamic interval
        for _ in range(CHECK_INTERVAL):
            if not MONITOR_ENABLED or bot.is_closed():
                break
            await asyncio.sleep(1)



@bot.tree.command(name="ping", description="Bot health check")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("🏓 Pong!")


@bot.tree.command(name="tutorial", description="Setup tutorial for the bot")
async def tutorial(interaction: discord.Interaction):
    await interaction.response.send_message(
        "This bot monitors a domain URL and sends alerts when it becomes unreachable.\n"
        "Here is a simple step by step setup guide:\n"
        "1. Use `/set_channel` in the desired channel to **define where alerts are sent.**\n"
        "2. Use `/set_url` to **define the domain** to monitor.\n"
        "3. Use `/monitor_status` to check the current **monitoring infos** (request interval, URL...).\n"
        "4. Use `/start` and `/stop` to **control monitoring.**\n"
        "For more options, type `/list_commands` to see **all available commands**."
    )

@bot.tree.command(name="url_test", description="Test if the URL is reachable")
async def url_test(interaction: discord.Interaction):
    alive = await asyncio.to_thread(check_domain_alive, DOMAIN_URL)
    if alive:
        await interaction.response.send_message(f"✅ The URL is reachable: {DOMAIN_URL}")
    else:
        await interaction.response.send_message(f"❌ The URL is not reachable: {DOMAIN_URL}")


@bot.tree.command(
    name="monitor_status",
    description="Check interval, monitored URL and notification channel."
)
async def monitor_status(interaction: discord.Interaction):
    await interaction.response.send_message(
        f"⏱️ Interval: {CHECK_INTERVAL} seconds\n"
        f"🌐 URL: {DOMAIN_URL}\n"
        f"📢 Channel: <#{CHANNEL_ID}>"
    )


@bot.tree.command(name="set_url", description="Set the domain URL to monitor")
@app_commands.describe(url="Domain URL to monitor")
async def set_url(interaction: discord.Interaction, url: str):
    global DOMAIN_URL
    DOMAIN_URL = url
    await interaction.response.send_message(f"✅ URL set to: {DOMAIN_URL}.")


@bot.tree.command(name="set_interval", description="Set the monitoring interval")
async def set_interval(interaction: discord.Interaction, interval: int):
    global CHECK_INTERVAL

    if interval < MINIMUM_CHECK_INTERVAL:
        await interaction.response.send_message(
            f"❌ Interval too low (minimum is {MINIMUM_CHECK_INTERVAL} seconds).",
            ephemeral=True
        )
        return

    CHECK_INTERVAL = interval
    await interaction.response.send_message(
        f"⏱️ Monitoring interval set to {CHECK_INTERVAL}s."
    )


@bot.tree.command(name="set_channel", description="Set the notification channel")
async def set_channel(interaction: discord.Interaction):
    global CHANNEL_ID
    CHANNEL_ID = interaction.channel_id
    await interaction.response.send_message(
        f"📢 Notification channel set to this channel: {interaction.channel.mention}"
    )



@bot.tree.command(name="start", description="Start monitoring")
async def start(interaction: discord.Interaction):
    global MONITOR_ENABLED
    MONITOR_ENABLED = True
    await interaction.response.send_message("▶️ Monitoring started")


@bot.tree.command(name="stop", description="Stop monitoring")
async def stop(interaction: discord.Interaction):
    global MONITOR_ENABLED
    MONITOR_ENABLED = False
    await interaction.response.send_message("🛑 Monitoring stopped")

@bot.tree.command(
    name="list_commands",
    description="List all available commands"
)
async def list_commands(interaction: discord.Interaction):
    commands_list = [
        "``/ping`` - Bot health check",
        "``/monitor_status`` - Show interval, URL and channel",
        "``/set_url`` - Set the monitored URL",
        "``/set_interval`` - Set the check interval (min 200s)",
        "``/set_channel`` - Set the notification channel by using this command in the desired channel",
        "``/start`` - Start monitoring",
        "``/stop`` - Stop monitoring"
    ]
    await interaction.response.send_message(
        "📜 Available commands:\n" + "\n".join(commands_list)
    )



@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"🟢 Bot connected as: {bot.user}")
    bot.loop.create_task(domain_monitor())



bot.run(BOT_TOKEN)
