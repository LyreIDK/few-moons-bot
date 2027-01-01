from dataclasses import dataclass

VIDAS_INICIALES = 3


@dataclass
class Jugador:
    id: int
    nombre: str
    es_bot: bool = False
    vidas: int = VIDAS_INICIALES

    @property
    def activo(self) -> bool:
        return self.vidas > 0

    def penalizar(self) -> None:
        self.vidas = max(0, self.vidas - 1)

    def retirar(self) -> None:
        self.vidas = 0
