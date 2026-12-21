"""
Bot de Discord - Feedback com recompensa por botão

Funcionalidade:
- Envia uma mensagem (embed) com dois botões:
    1) "Resgatar"          -> abre um formulário (modal) pedindo o feedback;
                              o feedback é repostado no canal configurado como se
                              fosse uma mensagem da própria pessoa (nome e foto dela,
                              via webhook); só depois do envio, ela recebe automaticamente
                              um cargo (role) como recompensa
    2) "Feedbacks Válidos" -> responde (de forma privada/ephemeral) apontando o
                              canal onde os feedbacks enviados ficam registrados
- Comando /configurar: deixa um administrador trocar o cargo de recompensa e o
  canal de feedback direto pelo Discord, sem precisar editar código.

Como configurar:
1. Crie um arquivo ".env" (veja ".env.example") com seu token do bot.
2. (Opcional) Defina CARGO_ID e CANAL_FEEDBACK_ID como valores padrão iniciais.
   Depois disso, dá pra trocar os dois a qualquer momento com /configurar.
3. Instale as dependências:  pip install -r requirements.txt
4. Rode o bot:               python bot.py
5. Dentro do Discord, use /painel-feedback para publicar o painel, e
   /configurar para ajustar cargo e canal quando quiser.

Permissões necessárias para o bot no Developer Portal / servidor:
- Intents: Server Members (para gerenciar cargos)
- Permissões no servidor: Manage Roles, Manage Webhooks
  (o cargo do bot deve estar ACIMA do cargo que ele vai distribuir)
"""

import json
import os

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

CONFIG_PATH = "config.json"


def carregar_config():
    """Lê config.json; se não existir, usa as variáveis de ambiente como padrão."""
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "cargo_id": int(os.getenv("CARGO_ID", "0")),
        "canal_feedback_id": int(os.getenv("CANAL_FEEDBACK_ID", "0")),
    }


def salvar_config():
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f)


config = carregar_config()

intents = discord.Intents.default()
intents.members = True  # necessário para atribuir cargos

bot = commands.Bot(command_prefix="!", intents=intents)


async def get_feedback_webhook(canal: discord.TextChannel) -> discord.Webhook:
    """Reaproveita um webhook já criado pelo bot nesse canal, ou cria um novo."""
    webhooks = await canal.webhooks()
    for wh in webhooks:
        if wh.user and wh.user.id == bot.user.id:
            return wh
    return await canal.create_webhook(name="Feedback")


class FeedbackModal(discord.ui.Modal, title="Enviar Feedback"):
    feedback = discord.ui.TextInput(
        label="Seu feedback",
        style=discord.TextStyle.paragraph,
        placeholder="Conte o que você achou, sugestões, problemas encontrados...",
        required=True,
        max_length=1000,
    )

    async def on_submit(self, interaction: discord.Interaction):
        cargo = interaction.guild.get_role(config["cargo_id"])
        canal = interaction.guild.get_channel(config["canal_feedback_id"])

        # posta o feedback no canal, aparecendo com o nome e a foto de quem enviou
        if canal is not None:
            try:
                webhook = await get_feedback_webhook(canal)
                await webhook.send(
                    content=self.feedback.value,
                    username=interaction.user.display_name,
                    avatar_url=interaction.user.display_avatar.url,
                )
            except discord.Forbidden:
                await canal.send(
                    f"**{interaction.user.display_name}:** {self.feedback.value}"
                )

        if cargo is None:
            await interaction.response.send_message(
                "✅ Feedback recebido! (O cargo de recompensa ainda não foi "
                "configurado — peça a um administrador para rodar /configurar.)",
                ephemeral=True,
            )
            return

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
        canal = interaction.guild.get_channel(config["canal_feedback_id"])

        if canal is None:
            await interaction.response.send_message(
                "⚠️ O canal de feedback não está configurado. Peça a um administrador "
                "para rodar /configurar.",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            f"📋 Os feedbacks enviados ficam registrados em {canal.mention}!",
            ephemeral=True,
        )


@bot.event
async def on_ready():
    bot.add_view(PainelFeedback())
    await bot.tree.sync()
    print(f"✅ Bot conectado como {bot.user}")


@bot.tree.command(name="painel-feedback", description="Envia o painel de feedback com os botões")
@app_commands.checks.has_permissions(administrator=True)
async def painel_feedback(interaction: discord.Interaction):
    embed = discord.Embed(
        title="📣 Deixe seu feedback",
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


@bot.tree.command(
    name="configurar",
    description="Configura o cargo de recompensa e/ou o canal de feedback",
)
@app_commands.describe(
    cargo="Cargo que será dado como recompensa (deixe em branco para não mudar)",
    canal="Canal onde os feedbacks serão registrados (deixe em branco para não mudar)",
)
@app_commands.checks.has_permissions(administrator=True)
async def configurar(
    interaction: discord.Interaction,
    cargo: discord.Role = None,
    canal: discord.TextChannel = None,
):
    if cargo is None and canal is None:
        cargo_atual = interaction.guild.get_role(config["cargo_id"])
        canal_atual = interaction.guild.get_channel(config["canal_feedback_id"])
        await interaction.response.send_message(
            "⚙️ Configuração atual:\n"
            f"• Cargo de recompensa: {cargo_atual.mention if cargo_atual else 'não configurado'}\n"
            f"• Canal de feedback: {canal_atual.mention if canal_atual else 'não configurado'}",
            ephemeral=True,
        )
        return

    mudancas = []
    if cargo is not None:
        config["cargo_id"] = cargo.id
        mudancas.append(f"Cargo de recompensa definido para {cargo.mention}")
    if canal is not None:
        config["canal_feedback_id"] = canal.id
        mudancas.append(f"Canal de feedback definido para {canal.mention}")

    salvar_config()

    await interaction.response.send_message(
        "✅ " + "\n✅ ".join(mudancas), ephemeral=True
    )


@configurar.error
async def configurar_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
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
