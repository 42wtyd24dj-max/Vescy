"""
Bot de Discord - Feedback com recompensa por botão

Funcionalidade:
- Envia uma mensagem (embed) com dois botões:
    1) "Resgatar"          -> abre um formulário (modal) pedindo o feedback;
                              só depois de enviado, o usuário recebe automaticamente
                              um cargo (role) como recompensa
    2) "Feedbacks Válidos" -> responde (de forma privada/ephemeral) apontando o
                              canal onde os feedbacks enviados ficam registrados

Como configurar:
1. Crie um arquivo ".env" (veja ".env.example") com seu token do bot.
2. Edite as constantes CARGO_ID e CANAL_FEEDBACK_ID abaixo (ou via .env).
3. Instale as dependências:  pip install -r requirements.txt
4. Rode o bot:               python bot.py
5. Dentro do Discord, use o comando de barra /painel-feedback no canal
   onde você quer que a mensagem com os botões apareça.

Permissões necessárias para o bot no Developer Portal:
- Intents: Server Members (para gerenciar cargos), Message Content (opcional)
- Permissões no servidor: Manage Roles (o cargo do bot deve estar ACIMA do
  cargo que ele vai distribuir, na lista de cargos do servidor)
"""

import os
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

# ID do cargo que será dado automaticamente após o envio do feedback
CARGO_ID = int(os.getenv("CARGO_ID", "0"))

# ID do canal onde os feedbacks enviados pelo formulário serão registrados
CANAL_FEEDBACK_ID = int(os.getenv("CANAL_FEEDBACK_ID", "0"))

intents = discord.Intents.default()
intents.members = True  # necessário para atribuir cargos

bot = commands.Bot(command_prefix="!", intents=intents)


class FeedbackModal(discord.ui.Modal, title="Enviar Feedback"):
    feedback = discord.ui.TextInput(
        label="Seu feedback",
        style=discord.TextStyle.paragraph,
        placeholder="Conte o que você achou, sugestões, problemas encontrados...",
        required=True,
        max_length=1000,
    )

    async def on_submit(self, interaction: discord.Interaction):
        cargo = interaction.guild.get_role(CARGO_ID)

        if cargo is None:
            await interaction.response.send_message(
                "⚠️ O cargo de recompensa não está configurado corretamente. "
                "Avise um administrador.",
                ephemeral=True,
            )
            return

        # registra o feedback no canal configurado, se existir
        canal = interaction.guild.get_channel(CANAL_FEEDBACK_ID)
        if canal is not None:
            log_embed = discord.Embed(
                title="📋 Novo feedback recebido",
                description=self.feedback.value,
                color=discord.Color.blurple(),
            )
            log_embed.set_author(
                name=str(interaction.user),
                icon_url=interaction.user.display_avatar.url,
            )
            await canal.send(embed=log_embed)

        if cargo in interaction.user.roles:
            await interaction.response.send_message(
                "Obrigado pelo feedback! Você já tinha resgatado essa recompensa antes. ✅",
                ephemeral=True,
            )
            return

        try:
            await interaction.user.add_roles(cargo, reason="Feedback enviado via painel")
        except discord.Forbidden:
            await interaction.response.send_message(
                "✅ Feedback recebido! Porém não consegui te dar o cargo automaticamente "
                "(avise um administrador — o cargo do bot precisa estar acima do cargo de recompensa).",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            f"🎉 Obrigado pelo feedback! Você recebeu o cargo {cargo.mention}.",
            ephemeral=True,
        )


class PainelFeedback(discord.ui.View):
    def __init__(self):
        # timeout=None mantém os botões funcionando para sempre,
        # mesmo depois do bot reiniciar (view "persistente")
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Resgatar",
        style=discord.ButtonStyle.secondary,
        custom_id="painel_feedback:resgatar",
    )
    async def resgatar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(FeedbackModal())

    @discord.ui.button(
        label="Feedbacks Válidos",
        style=discord.ButtonStyle.secondary,
        emoji="📋",
        custom_id="painel_feedback:canal",
    )
    async def feedbacks_validos(self, interaction: discord.Interaction, button: discord.ui.Button):
        canal = interaction.guild.get_channel(CANAL_FEEDBACK_ID)

        if canal is None:
            await interaction.response.send_message(
                "⚠️ O canal de feedback não está configurado corretamente. "
                "Avise um administrador.",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            f"📋 Os feedbacks enviados ficam registrados em {canal.mention}!",
            ephemeral=True,
        )


@bot.event
async def on_ready():
    # registra a view para que os botões continuem funcionando
    # mesmo após o bot ser reiniciado
    bot.add_view(PainelFeedback())
    await bot.tree.sync()
    print(f"✅ Bot conectado como {bot.user}")


@bot.tree.command(name="painel-feedback", description="Envia o painel de feedback com os botões")
@app_commands.checks.has_permissions(administrator=True)
async def painel_feedback(interaction: discord.Interaction):
    embed = discord.Embed(
        title=" **🎉reagate seu Nitro gratis**",
        description=(
            "> Obrigado pelo seu interesse em contribuir com um feedback!\n"
            "> Use os botões abaixo para enviar seu feedback e resgatar sua recompensa."
        ),
    )
    embed.add_field(
        name="📌 Detalhes",
        value=(
            "• Envie um feedback honesto e detalhado.\n"
            "• Seus feedbacks ajudam a melhorar nosso servidor.\n"
            "• Clique em **Resgatar** para abrir o formulário — a recompensa "
            "é liberada automaticamente após o envio."
        ),
        inline=False,
    )
    embed.set_thumbnail(url=bot.user.display_avatar.url)

    # manda o painel como mensagem normal do canal (sem o aviso "usou /comando"),
    # e confirma pro admin em privado que foi enviado
    await interaction.channel.send(embed=embed, view=PainelFeedback())
    await interaction.response.send_message("✅ Painel enviado!", ephemeral=True)


@painel_feedback.error
async def painel_feedback_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message(
            "⚠️ Só administradores podem usar esse comando.", ephemeral=True
        )
    else:
        raise error


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("Defina DISCORD_TOKEN no arquivo .env antes de rodar o bot.")
    bot.run(TOKEN)
