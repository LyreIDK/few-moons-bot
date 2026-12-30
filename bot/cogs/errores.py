import logging
from discord.ext import commands
from ...bot.errores import Errores

log = logging.getLogger(__name__)

class ManejadorDeErrores(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()

    async def on_command_error(self, ctx: commands.Context, error: Exception):
        while hasattr(error, "original"):
            error = error.original

        if isinstance(error, Errores):
            clave = error.clave

        elif isinstance(error, commands.CommandNotFound):
            clave = "sin_sentido"

        elif isinstance(error, commands.NotOwner):
            clave = "sin_permiso"

        elif isinstance(error, commands.UserInputError):
            clave = "argumentos_invalidos"

        else:
            clave = "error_general"
            log.error("Error inesperado", exc_info = error)

        await ctx.send(self.bot.respuestas.obtener(
            clave, usuario = ctx.author.display_name
        ))

async def setup(bot: commands.Bot):
    await bot.add_cog(ManejadorDeErrores(bot))