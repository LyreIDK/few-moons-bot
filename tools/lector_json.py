import json


def abrirJson(archivo):
    with open(archivo, "r", encoding="utf-8") as f_cargado:
        frases = json.load(f_cargado)
    return frases





print(abrirJson("responses/respuestas.json"))