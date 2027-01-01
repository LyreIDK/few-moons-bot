from bot.errores import Errores


class ErrorRuleta(Errores):
    
    clave = "error_general"


class PartidaInexistente(ErrorRuleta):
    clave = "partida_inexistente"


class PartidaEnCurso(ErrorRuleta):
    clave = "partida_en_curso"


class PartidaLlena(ErrorRuleta):
    clave = "partida_llena"


class YaParticipa(ErrorRuleta):
    clave = "ya_participa"


class NoParticipa(ErrorRuleta):
    clave = "no_participa"


class SoloCreador(ErrorRuleta):
    clave = "solo_creador"


class FaltanJugadores(ErrorRuleta):
    clave = "faltan_jugadores"


class NoEsTuTurno(ErrorRuleta):
    clave = "no_es_tu_turno"


class ObjetivoInvalido(ErrorRuleta):
    clave = "objetivo_invalido"


class AccionCaducada(ErrorRuleta):
    clave = "accion_caducada"
