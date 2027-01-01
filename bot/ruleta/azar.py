import random

MIN_EVENTOS = 2
MAX_EVENTOS = 8


class Recamara:
    

    def __init__(self, rng: random.Random | None = None):
        self._rng = rng or random.Random()
        self._eventos: list[bool] = []

    @property
    def vacia(self) -> bool:
        return not self._eventos

    def cargar(self) -> tuple[int, int]:
        
        total = self._rng.randint(MIN_EVENTOS, MAX_EVENTOS)
        penalizaciones = self._rng.randint(1, total - 1)
        normales = total - penalizaciones

        self._eventos = [True] * penalizaciones + [False] * normales
        self._rng.shuffle(self._eventos)
        return normales, penalizaciones

    def consumir(self) -> bool:
        if not self._eventos:
            raise IndexError("La recámara está vacía")
        return self._eventos.pop()
