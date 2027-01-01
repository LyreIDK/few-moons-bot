import asyncio
import logging
from collections.abc import Callable

import discord
from discord.utils import escape_markdown

from bot.cargador import Respuestas
from bot.ruleta.controlador import GestorPartidas, Sesion
from bot.ruleta.errores import ErrorRuleta, NoEsTuTurno, NoParticipa
from bot.ruleta.jugador import VIDAS_INICIALES
from bot.ruleta.partida import (MAX_JUGADORES, Disparo, Eliminacion, RondaIniciada, Suceso,
                                Victoria)

log = logging.getLogger(__name__)

CLAVES = (
    "reglas", "reglas_bot", "ronda", "ronda_bot", "turno", "jugador_normal_propio",
    "jugador_normal_ajeno", "jugador_penalizado_propio", "jugador_penalizado_ajeno",
    "bot_normal", "bot_penalizado", "bot_decide_propio", "bot_decide_ajeno", "eliminado",
    "abandono", "bot_pierde", "bot_gana", "victoria", "cancelada", "expirada",
    "partida_inexistente", "partida_en_curso", "partida_llena", "ya_participa", "no_participa",
    "solo_creador", "faltan_jugadores", "no_es_tu_turno", "objetivo_invalido",
    "accion_caducada", "error_general",
)

REGLAS = (
    "• Al empezar cada ronda se anuncian **una sola vez** las balas CARGADAS y de "
    "FOGUEO. Nada queda a la vista: memorízalo.\n"
    "• En tu turno dispárate o apunta a otro. Una bala cargada quita una vida.\n"
    "• Si te disparas y sale de fogueo, repites. Si apuntas a otro, le pasa el turno.\n"
    "• Gana el último que aún mantenga la cabeza en su lugar."
)


class PanelRuleta:
    

    pausa_resultado = 5.0
    pausa_ronda = 8.0
    pausa_bot = 3.0

    def __init__(self, gestor: GestorPartidas, sesion: Sesion, frases: Respuestas,
                 al_cerrar: Callable[[int], None]):
        self.gestor = gestor
        self.sesion = sesion
        self.frases = frases
        self.al_cerrar = al_cerrar
        self.mensaje: discord.PartialMessage | None = None
        self.vista: discord.ui.View | None = None

    

    def nombre(self, jugador_id: int) -> str:
        jugador = next(j for j in self.sesion.jugadores if j.id == jugador_id)
        return escape_markdown(jugador.nombre)

    def frase(self, clave: str, **valores: object) -> str:
        return self.frases.obtener(clave, **valores)

    async def editar(self, embed: discord.Embed, vista: discord.ui.View | None) -> None:
        if self.vista is not None and self.vista is not vista:
            self.vista.stop()
        self.vista = vista
        try:
            await self.mensaje.edit(embed=embed, view=vista)
        except discord.HTTPException:
            
            log.warning("No se pudo editar la partida %s", self.sesion.id, exc_info=True)
            self.cerrar()
            raise

    def cerrar(self) -> None:
        if self.vista is not None:
            self.vista.stop()
        self.gestor.cerrar(self.sesion.id)
        self.al_cerrar(self.sesion.id)

    async def avisar(self, interaccion: discord.Interaction, error: ErrorRuleta) -> None:
        texto = self.frase(error.clave)
        if interaccion.response.is_done():
            await interaccion.followup.send(texto, ephemeral=True)
        else:
            await interaccion.response.send_message(texto, ephemeral=True)

    

    def embed_sala(self) -> discord.Embed:
        anfitrion = self.frase("reglas_bot" if self.sesion.tiene_bot else "reglas")
        embed = discord.Embed(title="Ruleta Rusa · Sala de espera",
                              description=f"{anfitrion}\n\n{REGLAS}",
                              color=discord.Color.blurple())
        lineas = [("👑 " if j.id == self.sesion.creador_id else "• ") + self.nombre(j.id)
                  for j in self.sesion.jugadores]
        embed.add_field(name=f"Participantes ({len(lineas)}/{MAX_JUGADORES})",
                        value="\n".join(lineas))
        embed.set_footer(text=f"Partida #{self.sesion.id}")
        return embed

    def embed_juego(self, texto: str, ronda: int | None = None) -> discord.Embed:
        partida = self.sesion.partida
        embed = discord.Embed(title=f"Ruleta Rusa · Ronda {ronda or partida.ronda}",
                              description=texto, color=discord.Color.dark_red())
        lineas = []
        for jugador in partida.jugadores:
            if not jugador.activo:
                lineas.append(f"💀 ~~{self.nombre(jugador.id)}~~")
                continue
            vidas = "❤️" * jugador.vidas + "🖤" * (VIDAS_INICIALES - jugador.vidas)
            marca = "▶️" if jugador is partida.actual else "▫️"
            lineas.append(f"{marca} {self.nombre(jugador.id)}  {vidas}")
        embed.add_field(name="Participantes", value="\n".join(lineas))
        embed.set_footer(text=f"Partida #{self.sesion.id}")
        return embed

    def texto_resultado(self, sucesos: list[Suceso]) -> str:
        lineas = []
        jugadores = {j.id: j for j in self.sesion.jugadores}
        for suceso in sucesos:
            if isinstance(suceso, Disparo):
                tirador, objetivo = self.nombre(suceso.tirador_id), self.nombre(suceso.objetivo_id)
                evento = "penalizado" if suceso.penalizacion else "normal"
                if jugadores[suceso.objetivo_id].es_bot:
                    clave = f"bot_{evento}"
                else:
                    trato = "propio" if suceso.tirador_id == suceso.objetivo_id else "ajeno"
                    clave = f"jugador_{evento}_{trato}"
                icono = "💥 **BUMMM**" if suceso.penalizacion else "💨 **CLICK**"
                lineas.append(f"**{tirador}** → **{objetivo}**: {icono}")
                lineas.append(self.frase(clave, usuario=tirador, objetivo=objetivo))
            elif isinstance(suceso, Eliminacion):
                jugador = jugadores[suceso.jugador_id]
                clave = ("abandono" if suceso.abandono
                         else "bot_pierde" if jugador.es_bot else "eliminado")
                lineas.append(self.frase(clave, usuario=self.nombre(jugador.id)))
        return "\n".join(lineas)

    def texto_ronda(self, suceso: RondaIniciada) -> str:
        frase = self.frase("ronda_bot" if self.sesion.tiene_bot else "ronda")
        return (f"{frase}\n\n💨 Fogueo: **{suceso.normales}**\n"
                f"💥 Cargadas: **{suceso.penalizaciones}**")


    async def resolver(self, sucesos: list[Suceso]) -> None:
        
        while True:
            await self._anunciar(sucesos)
            partida = self.sesion.partida

            if partida.terminada:
                await self._finalizar()
                return
            if not partida.actual.es_bot:
                break

            objetivo_id = self.gestor.decidir_bot(self.sesion.id)
            clave = "bot_decide_propio" if objetivo_id == partida.actual.id else "bot_decide_ajeno"
            await self.editar(
                self.embed_juego(self.frase(clave, objetivo=self.nombre(objetivo_id))),
                VistaJuego(self, habilitada=False))
            await asyncio.sleep(self.pausa_bot)
            sucesos = self.gestor.disparar(
                self.sesion.id, partida.actual.id, objetivo_id, partida.version)

        turno = self.frase("turno", usuario=self.nombre(partida.actual.id))
        await self.editar(self.embed_juego(turno), VistaJuego(self, habilitada=True))

    async def _anunciar(self, sucesos: list[Suceso]) -> None:
        ronda = next((s for s in sucesos if isinstance(s, RondaIniciada)), None)
        texto = self.texto_resultado(sucesos)
        if texto:
            
            numero = ronda.numero - 1 if ronda else None
            await self.editar(self.embed_juego(texto, numero), VistaJuego(self, habilitada=False))
            await asyncio.sleep(self.pausa_resultado)
        if ronda:
            await self.editar(self.embed_juego(self.texto_ronda(ronda)),
                              VistaJuego(self, habilitada=False))
            await asyncio.sleep(self.pausa_ronda)

    async def _finalizar(self) -> None:
        ganador = self.sesion.partida.ganador
        texto = (self.frase("bot_gana") if ganador.es_bot
                 else self.frase("victoria", usuario=self.nombre(ganador.id)))
        embed = self.embed_juego(f"🏆 **{self.nombre(ganador.id)}**\n{texto}")
        try:
            await self.editar(embed, None)
        finally:
            self.cerrar()

    async def expirar(self) -> None:
        embed = discord.Embed(title="Ruleta Rusa", description=self.frase("expirada"),
                              color=discord.Color.dark_grey())
        try:
            await self.editar(embed, None)
        finally:
            self.cerrar()


class VistaRuleta(discord.ui.View):

    def __init__(self, panel: PanelRuleta):
        super().__init__(timeout=None)
        self.panel = panel

    def boton(self, texto: str, callback, estilo=discord.ButtonStyle.secondary,
              fila: int = 0, activo: bool = True) -> None:
        boton = discord.ui.Button(label=texto[:80], style=estilo, row=fila, disabled=not activo)
        boton.callback = callback
        self.add_item(boton)

    async def on_error(self, interaccion: discord.Interaction, error: Exception, item) -> None:
        if not isinstance(error, ErrorRuleta):
            log.error("Error en la ruleta", exc_info=error)
            error = ErrorRuleta()
        await self.panel.avisar(interaccion, error)


class VistaSala(VistaRuleta):
    def __init__(self, panel: PanelRuleta, bot_usuario: discord.abc.User):
        super().__init__(panel)
        self.bot_usuario = bot_usuario
        sesion = panel.sesion

        lleno = len(sesion.jugadores) >= MAX_JUGADORES
        self.boton("Unirse", self.unirse, discord.ButtonStyle.primary, activo=not lleno)
        self.boton("Salir", self.salir)
        self.boton("Añadir bot", self.agregar_bot, activo=not (lleno or sesion.tiene_bot))
        self.boton("Empezar", self.empezar, discord.ButtonStyle.success,
                   activo=len(sesion.jugadores) >= 2)

        otros = [j for j in sesion.jugadores if j.id != sesion.creador_id]
        if otros:
            self.selector = discord.ui.Select(
                placeholder="Quitar participante (solo el creador)", row=1,
                options=[discord.SelectOption(label=j.nombre[:100], value=str(j.id))
                         for j in otros])
            self.selector.callback = self.expulsar
            self.add_item(self.selector)

    async def _cambiar(self, interaccion: discord.Interaction, accion: Callable[[], object]):
        await interaccion.response.defer()
        async with self.panel.sesion.lock:
            accion()
            await self.panel.editar(self.panel.embed_sala(),
                                    VistaSala(self.panel, self.bot_usuario))

    async def unirse(self, interaccion: discord.Interaction):
        usuario = interaccion.user
        await self._cambiar(interaccion, lambda: self.panel.gestor.unir(
            self.panel.sesion.id, usuario.id, usuario.display_name))

    async def agregar_bot(self, interaccion: discord.Interaction):
        await self._cambiar(interaccion, lambda: self.panel.gestor.agregar_bot(
            self.panel.sesion.id, interaccion.user.id,
            self.bot_usuario.id, self.bot_usuario.display_name))

    async def expulsar(self, interaccion: discord.Interaction):
        elegido = int(self.selector.values[0])
        await self._cambiar(interaccion, lambda: self.panel.gestor.expulsar(
            self.panel.sesion.id, interaccion.user.id, elegido))

    async def salir(self, interaccion: discord.Interaction):
        await interaccion.response.defer()
        panel = self.panel
        async with panel.sesion.lock:
            if not panel.gestor.salir(panel.sesion.id, interaccion.user.id):
                await panel.editar(panel.embed_sala(), VistaSala(panel, self.bot_usuario))
                return
            embed = discord.Embed(title="Ruleta Rusa", description=panel.frase("cancelada"))
            try:
                await panel.editar(embed, None)
            finally:
                panel.cerrar()

    async def empezar(self, interaccion: discord.Interaction):
        await interaccion.response.defer()
        async with self.panel.sesion.lock:
            sucesos = self.panel.gestor.iniciar(self.panel.sesion.id, interaccion.user.id)
            await self.panel.resolver(sucesos)


class VistaJuego(VistaRuleta):
    def __init__(self, panel: PanelRuleta, habilitada: bool):
        super().__init__(panel)
        partida = panel.sesion.partida
        self.version = partida.version
        actual = partida.actual

        self.boton("Dispararme", self._disparo(None), discord.ButtonStyle.primary,
                   activo=habilitada)
        for rival in partida.activos:
            if rival is not actual:
                self.boton(f"🎯 {rival.nombre}", self._disparo(rival.id),
                           discord.ButtonStyle.danger, activo=habilitada)
        self.boton("Abandonar", self.abandonar, fila=1)

    async def interaction_check(self, interaccion: discord.Interaction) -> bool:
        partida = self.panel.sesion.partida
        if any(j.id == interaccion.user.id and not j.es_bot for j in partida.activos):
            return True
        await self.panel.avisar(interaccion, NoParticipa())
        return False

    def _disparo(self, objetivo_id: int | None):
        async def callback(interaccion: discord.Interaction):
            panel, sesion = self.panel, self.panel.sesion
            usuario = interaccion.user.id
            if usuario != sesion.partida.actual.id:
                raise NoEsTuTurno
            if sesion.lock.locked():
                await interaccion.response.defer()  
                return
            async with sesion.lock:
                sucesos = panel.gestor.disparar(
                    sesion.id, usuario, usuario if objetivo_id is None else objetivo_id,
                    self.version)
                await interaccion.response.defer()
                await panel.resolver(sucesos)
        return callback

    async def abandonar(self, interaccion: discord.Interaction):
        await interaccion.response.defer()
        
        async with self.panel.sesion.lock:
            sucesos = self.panel.gestor.abandonar(self.panel.sesion.id, interaccion.user.id)
            await self.panel.resolver(sucesos)
