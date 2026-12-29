import json
import pathlib

rutas = {
    "respuestas": pathlib.Path(__file__).parent.parent / "responses" / "respuestas.json"
}

class EditoresTexto:
    def __init__(self):
        pass

    def abrirJson(self, archivo):
        with open(archivo, "r", encoding="utf-8") as f_cargado:
            frases = json.load(f_cargado)
        return frases



editor = EditoresTexto

print(editor.abrirJson(rutas["respuestas"]))