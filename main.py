from bot.cliente import ñuisiBot
from bot.config import cargar_config

def main():
    config = cargar_config()
    botsito = ñuisiBot(config)

    botsito.run(config.token, root_logger = True)


if __name__ == "__main__":
    main()