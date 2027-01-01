
import discord
from discord.ext import commands


class FelicitarAñoNuevo(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(
        name="feliz_año_nuevo",
        description="¡Feliz año nuevo!"
    )
    async def feliz_año_nuevo(self, ctx: commands.Context):

        embed = discord.Embed(
            title="¡Feliz año nuevo, miserables ratas!",
            description=(
                "**¡Feliz año nuevo a cada una de las Lunitas de esta maravillosa comunidad SIN DUDA!**"
                "**\nEspero que lo pasen de maravilla de parte de LuisiBOT. **"
                "\n\nQue este nuevo año venga cargado de buenos momentos para todos. OU YEAH"
            ),
            color=discord.Color.gold()
        )

        file = discord.File(
            r"C:\Users\zayed\Desktop\ImagesAnime\luisiBOT_añonuevo.jpeg",
            filename="añonuevo.jpeg"
        )

        embed.set_image(url="attachment://añonuevo.jpeg")

        embed.set_footer(
            text="LuisiBOT • Tecnología superior, sentimientos cuestionables."
        )

        await ctx.send(embed=embed, file=file)


async def setup(bot: commands.Bot):
    await bot.add_cog(FelicitarAñoNuevo(bot))
