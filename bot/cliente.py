import logging
import pkgutil
import discord

from discord.ext import commands
from bot import cogs
from .config import Config
from .cargador import Respuestas

log = logging.getLogger(__name__)

class ñuisiBot(commands.Bot):
    def __init__(self, config: Config):
        intents = discord.Intents.default()
        intents.message_content = True

        super().__init__(

            command_prefix = commands.when_mentioned_or("!", "."),
            intents = intents,
            allowed_mentions = discord.AllowedMentions.none(),
            help_command = None,
            strip_after_prefix = True
        )
        self.respuestas = Respuestas(config.ruta_respuesta)

    async def setup_hook(self):

        for modulo in pkgutil.iter_modules(cogs.__path__):
            nombre = f"{cogs.__name__}.{modulo.name}"

            await self.load_extension(nombre)
            log.info("Modulo cargado: %s", nombre)

    async def on_ready(self):
        log.info("Conectado como %s (id %s)", self.user, self.user.id)

