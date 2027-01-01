from dataclasses import dataclass

from .azar import Recamara
from .errores import FaltanJugadores, NoEsTuTurno, NoParticipa, ObjetivoInvalido, PartidaInexistente
from .jugador import Jugador

MIN_JUGADORES = 2
MAX_JUGADORES = 4


@dataclass(frozen=True)
class RondaIniciada:
    numero: int
    normales: int
    penalizaciones: int


@dataclass(frozen=True)
class Disparo:
    tirador_id: int
    objetivo_id: int
    penalizacion: bool


@dataclass(frozen=True)
class Eliminacion:
    jugador_id: int
    abandono: bool = False


@dataclass(frozen=True)
class Victoria:
    ganador_id: int


Suceso = RondaIniciada | Disparo | Eliminacion | Victoria


def siguiente_asiento(vidas, desde: int) -> int:
    
    for paso in range(1, len(vidas) + 1):
        asiento = (desde + paso) % len(vidas)
        if vidas[asiento] > 0:
            return asiento
    raise ValueError("No quedan participantes activos")


def turno_tras_disparo(vidas, tirador: int, objetivo: int, penalizacion: bool) -> int:
    
    if tirador == objetivo:
        if not penalizacion:
            return tirador
        return siguiente_asiento(vidas, tirador)
    if vidas[objetivo] > 0:
        return objetivo
    return siguiente_asiento(vidas, objetivo)


class Partida:
    def __init__(self, jugadores: list[Jugador], recamara: Recamara | None = None):
        ids = {j.id for j in jugadores}
        if len(ids) != len(jugadores):
            raise ValueError("Hay participantes repetidos")
        if not MIN_JUGADORES <= len(jugadores) <= MAX_JUGADORES:
            raise FaltanJugadores

        self.jugadores = list(jugadores)
        self._recamara = recamara or Recamara()
        self._turno = 0
        self.ronda = 0
        self.version = 0  
        self.ganador: Jugador | None = None

    @property
    def terminada(self) -> bool:
        return self.ganador is not None

    @property
    def actual(self) -> Jugador:
        return self.jugadores[self._turno]

    @property
    def asiento_actual(self) -> int:
        return self._turno

    @property
    def activos(self) -> list[Jugador]:
        return [j for j in self.jugadores if j.activo]

    @property
    def vidas(self) -> tuple[int, ...]:
        return tuple(j.vidas for j in self.jugadores)

    def asiento(self, jugador_id: int) -> int:
        for indice, jugador in enumerate(self.jugadores):
            if jugador.id == jugador_id:
                return indice
        raise NoParticipa

    def jugador(self, jugador_id: int) -> Jugador:
        return self.jugadores[self.asiento(jugador_id)]

    def iniciar(self) -> list[Suceso]:
        if self.ronda:
            raise ValueError("La partida ya empezó")
        return [self._nueva_ronda()]

    def disparar(self, tirador_id: int, objetivo_id: int) -> list[Suceso]:
        self._comprobar_en_juego()
        if tirador_id != self.actual.id:
            raise NoEsTuTurno

        objetivo_asiento = self.asiento(objetivo_id)
        objetivo = self.jugadores[objetivo_asiento]
        if not objetivo.activo:
            raise ObjetivoInvalido

        penalizacion = self._recamara.consumir()
        if penalizacion:
            objetivo.penalizar()

        sucesos: list[Suceso] = [Disparo(tirador_id, objetivo_id, penalizacion)]
        if not objetivo.activo:
            sucesos.append(Eliminacion(objetivo_id))
        self.version += 1

        if self._comprobar_victoria(sucesos):
            return sucesos

        self._turno = turno_tras_disparo(self.vidas, self._turno, objetivo_asiento, penalizacion)
        if self._recamara.vacia:
            sucesos.append(self._nueva_ronda())
        return sucesos

    def abandonar(self, jugador_id: int) -> list[Suceso]:
        self._comprobar_en_juego()
        asiento = self.asiento(jugador_id)
        jugador = self.jugadores[asiento]
        if not jugador.activo:
            raise NoParticipa

        jugador.retirar()
        self.version += 1
        sucesos: list[Suceso] = [Eliminacion(jugador_id, abandono=True)]

        if not self._comprobar_victoria(sucesos) and asiento == self._turno:
            self._turno = siguiente_asiento(self.vidas, asiento)
        return sucesos

    def _comprobar_en_juego(self) -> None:
        if not self.ronda or self.terminada:
            raise PartidaInexistente

    def _comprobar_victoria(self, sucesos: list[Suceso]) -> bool:
        activos = self.activos
        if len(activos) != 1:
            return False
        self.ganador = activos[0]
        self._turno = self.asiento(self.ganador.id)
        sucesos.append(Victoria(self.ganador.id))
        return True

    def _nueva_ronda(self) -> RondaIniciada:
        normales, penalizaciones = self._recamara.cargar()
        self.ronda += 1
        return RondaIniciada(self.ronda, normales, penalizaciones)
