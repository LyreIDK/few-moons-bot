import asyncio
import itertools
import time
from collections.abc import Callable

from .azar import Recamara
from .errores import (AccionCaducada, FaltanJugadores, NoParticipa, ObjetivoInvalido,
                      PartidaEnCurso, PartidaInexistente, PartidaLlena, SoloCreador, YaParticipa)
from .estrategia import MemoriaBot, elegir_objetivo
from .jugador import Jugador
from .partida import MAX_JUGADORES, MIN_JUGADORES, Partida, Suceso

INACTIVIDAD = 10 * 60  


class Sesion:
    

    def __init__(self, id: int, creador: Jugador, ahora: float):
        self.id = id
        self.creador_id = creador.id
        self.jugadores = [creador]
        self.partida: Partida | None = None
        self.memoria = MemoriaBot()
        self.lock = asyncio.Lock()
        self.ultima_actividad = ahora

    def participa(self, jugador_id: int) -> bool:
        return any(j.id == jugador_id for j in self.jugadores)

    @property
    def tiene_bot(self) -> bool:
        return any(j.es_bot for j in self.jugadores)


class GestorPartidas:
    def __init__(self, reloj: Callable[[], float] = time.monotonic,
                 crear_recamara: Callable[[], Recamara] = Recamara):
        self._reloj = reloj
        self._crear_recamara = crear_recamara
        self._sesiones: dict[int, Sesion] = {}
        self._ids = itertools.count(1)

    def crear(self, creador_id: int, nombre: str) -> Sesion:
        sesion = Sesion(next(self._ids), Jugador(creador_id, nombre), self._reloj())
        self._sesiones[sesion.id] = sesion
        return sesion

    def obtener(self, sesion_id: int) -> Sesion:
        try:
            return self._sesiones[sesion_id]
        except KeyError:
            raise PartidaInexistente from None

    def cerrar(self, sesion_id: int) -> None:
        self._sesiones.pop(sesion_id, None)

    def __len__(self) -> int:
        return len(self._sesiones)

    

    def unir(self, sesion_id: int, jugador_id: int, nombre: str, es_bot: bool = False) -> None:
        sesion = self._en_espera(sesion_id)
        if sesion.participa(jugador_id):
            raise YaParticipa
        if len(sesion.jugadores) >= MAX_JUGADORES:
            raise PartidaLlena
        sesion.jugadores.append(Jugador(jugador_id, nombre, es_bot))
        self._tocar(sesion)

    def agregar_bot(self, sesion_id: int, actor_id: int, bot_id: int, nombre: str) -> None:
        self._solo_creador(self._en_espera(sesion_id), actor_id)
        self.unir(sesion_id, bot_id, nombre, es_bot=True)

    def expulsar(self, sesion_id: int, actor_id: int, jugador_id: int) -> None:
        sesion = self._en_espera(sesion_id)
        self._solo_creador(sesion, actor_id)
        self._quitar(sesion, jugador_id)

    def salir(self, sesion_id: int, jugador_id: int) -> bool:
        
        sesion = self._en_espera(sesion_id)
        if jugador_id == sesion.creador_id:
            self.cerrar(sesion_id)
            return True
        self._quitar(sesion, jugador_id)
        return False

    def iniciar(self, sesion_id: int, actor_id: int) -> list[Suceso]:
        sesion = self._en_espera(sesion_id)
        self._solo_creador(sesion, actor_id)
        if len(sesion.jugadores) < MIN_JUGADORES:
            raise FaltanJugadores
        sesion.partida = Partida(sesion.jugadores, self._crear_recamara())
        return self._registrar(sesion, sesion.partida.iniciar())

   

    def disparar(self, sesion_id: int, tirador_id: int, objetivo_id: int,
                 version: int) -> list[Suceso]:
        sesion = self._jugando(sesion_id)
        if version != sesion.partida.version:
            raise AccionCaducada
        return self._registrar(sesion, sesion.partida.disparar(tirador_id, objetivo_id))

    def abandonar(self, sesion_id: int, jugador_id: int) -> list[Suceso]:
        sesion = self._jugando(sesion_id)
        return self._registrar(sesion, sesion.partida.abandonar(jugador_id))

    def decidir_bot(self, sesion_id: int) -> int:
        
        sesion = self._jugando(sesion_id)
        partida = sesion.partida
        if not partida.actual.es_bot:
            raise ObjetivoInvalido
        asiento = elegir_objetivo(sesion.memoria, partida.vidas, partida.asiento_actual)
        return partida.jugadores[asiento].id

    

    def expiradas(self) -> list[Sesion]:
        
        limite = self._reloj() - INACTIVIDAD
        viejas = [s for s in self._sesiones.values()
                  if s.ultima_actividad <= limite and not s.lock.locked()]
        for sesion in viejas:
            self.cerrar(sesion.id)
        return viejas

   

    def _registrar(self, sesion: Sesion, sucesos: list[Suceso]) -> list[Suceso]:
        for suceso in sucesos:
            sesion.memoria.observar(suceso)
        self._tocar(sesion)
        return sucesos

    def _tocar(self, sesion: Sesion) -> None:
        sesion.ultima_actividad = self._reloj()

    def _en_espera(self, sesion_id: int) -> Sesion:
        sesion = self.obtener(sesion_id)
        if sesion.partida is not None:
            raise PartidaEnCurso
        return sesion

    def _jugando(self, sesion_id: int) -> Sesion:
        sesion = self.obtener(sesion_id)
        if sesion.partida is None or sesion.partida.terminada:
            raise PartidaInexistente
        return sesion

    def _solo_creador(self, sesion: Sesion, actor_id: int) -> None:
        if actor_id != sesion.creador_id:
            raise SoloCreador

    def _quitar(self, sesion: Sesion, jugador_id: int) -> None:
        if jugador_id == sesion.creador_id or not sesion.participa(jugador_id):
            raise NoParticipa
        sesion.jugadores = [j for j in sesion.jugadores if j.id != jugador_id]
        self._tocar(sesion)
