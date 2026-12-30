from discord.ext import commands 
from ...bot.calculadora import calcular, formatear

class Calculadora(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.hybrid_command(name="calc", description="Calculadora del manymuns")

    async def calc(self, ctx: commands.Context, *, expresion: str = ""):
        resultado = calcular(expresion)
        await ctx.send(self.bot.respuestas.obtener(
            "resultado",
            usuario = ctx.author.display_name,
            resultado = formatear(resultado)
        ))

async def setup(bot: commands.Bot):
    await bot.add_cog(Calculadora(bot))
