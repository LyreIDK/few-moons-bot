import discord
from discord.ext import commands

class General(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()

    async def on_message(self, mensage: discord.Message):
        if mensage.author.bot:
            return

        botsito = self.bot.user.id

        if mensage.content.strip() in (f"<@{botsito}>", f"<@!{botsito}>"):
            await mensage.reply(self.bot.respuestas.obtener(
                "vacias", usuario = mensage.author.display_name
            ))

    @commands.hybrid_command(name = "soy_tonto", description = "Lista de comandos")

    async def ayuda(self, ctx: commands.Context) -> None:
       
        lineas = [f"• **{c.name}**: {c.description}"
                  for c in sorted(self.bot.commands, key=lambda c: c.name)
                  if not c.hidden]
        await ctx.send("Mencióname o usa /\n" + "\n".join(lineas))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(General(bot))
