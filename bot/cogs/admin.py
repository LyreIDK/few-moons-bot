from discord.ext import commands

class Admin(commands.Cog):

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_check(self, ctx: commands.Context):
        if not await self.bot.is_owner(ctx.author):
            raise commands.NotOwner
        return True

    @commands.command(hidden = True)

    async def recargar(self, ctx: commands.Context):
        try:
            self.bot.respuestas.cargar()
            ruleta = getattr(self.bot, "respuestas_ruleta", None)
            if ruleta:
                ruleta.cargar()
        except(OSError, ValueError) as error:
            await ctx.send(f"No se pudo recargar el json. {error}")
        else:
            await ctx.send("Respuestas recargadas.")


    @commands.command(hidden = True)

    async def sincronizar(self, ctx: commands.Context):
        comandos = await self.bot.tree.sync()

        await ctx.send(f"Comandos / sincronizados: {len(comandos)}")

async def setup(bot: commands.Bot):
    await bot.add_cog(Admin(bot))