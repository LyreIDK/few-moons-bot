import logging

import discord
from discord.ext import commands, tasks

from bot.cargador import Respuestas
from bot.config import BASE
from bot.interfaz.ruleta import CLAVES, PanelRuleta, VistaSala
from bot.ruleta.controlador import GestorPartidas

log = logging.getLogger(__name__)


class Ruleta(commands.Cog):
    def __init__(self, bot: commands.Bot, frases: Respuestas):
        self.bot = bot
        self.frases = frases
        self.gestor = GestorPartidas()
        self.paneles: dict[int, PanelRuleta] = {}

    async def cog_load(self):
        self.revisar_inactivas.start()

    async def cog_unload(self):
        self.revisar_inactivas.cancel()
        for panel in list(self.paneles.values()):
            panel.cerrar()

    @commands.hybrid_command(name="ruleta", description="Abre una partida de ruleta (2 a 4)")
    async def ruleta(self, ctx: commands.Context):
        sesion = self.gestor.crear(ctx.author.id, ctx.author.display_name)
        panel = PanelRuleta(self.gestor, sesion, self.frases,
                            al_cerrar=lambda i: self.paneles.pop(i, None))

        async with sesion.lock:
            vista = panel.vista = VistaSala(panel, self.bot.user)
            try:
                mensaje = await ctx.send(embed=panel.embed_sala(), view=vista)
            except discord.HTTPException:
                panel.cerrar()
                raise
            # Se edita a través del canal: la respuesta de un comando / caduca a los 15 min.
            panel.mensaje = ctx.channel.get_partial_message(mensaje.id)
            self.paneles[sesion.id] = panel

    @tasks.loop(seconds=15)
    async def revisar_inactivas(self):
        for sesion in self.gestor.expiradas():
            panel = self.paneles.get(sesion.id)
            if panel is None:
                continue
            try:
                await panel.expirar()
            except Exception:
                # Un fallo en un panel no debe detener la revisión.
                log.warning("No se pudo cerrar la partida %s", sesion.id, exc_info=True)


async def setup(bot: commands.Bot):
    frases = Respuestas(BASE / "responses" / "ruleta.json", claves=CLAVES)
    bot.respuestas_ruleta = frases  # para que !recargar también las actualice
    await bot.add_cog(Ruleta(bot, frases))
