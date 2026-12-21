# Bot de Feedback com Recompensa

Bot que publica uma mensagem com dois botões:
- **Resgatar** — dá automaticamente um cargo a quem clicar (uma vez só por pessoa).
- **Feedbacks Válidos** — mostra qual canal usar para enviar o feedback.

## Passo a passo

1. **Crie o bot** em https://discord.com/developers/applications
   - "New Application" → aba **Bot** → "Add Bot"
   - Em **Privileged Gateway Intents**, ative **Server Members Intent**
   - Clique em "Reset Token" e copie o token

2. **Convide o bot pro servidor**
   - Aba **OAuth2 > URL Generator**
   - Scopes: `bot`, `applications.commands`
   - Permissions: `Manage Roles`, `Send Messages`, `Use Slash Commands`
   - Abra o link gerado e adicione ao seu servidor

3. **Organize os cargos**
   - Nas configurações do servidor, arraste o cargo do **bot** para
     **acima** do cargo de recompensa (senão ele não consegue atribuí-lo)

4. **Configure o projeto**
   ```
   cp .env.example .env
   ```
   Edite `.env` com:
   - `DISCORD_TOKEN` (do passo 1)
   - `CARGO_ID` (ID do cargo de recompensa — ative o Modo Desenvolvedor em
     Configurações > Avançado, depois botão direito no cargo > Copiar ID)
   - `CANAL_FEEDBACK_ID` (ID do canal de feedback — botão direito no canal > Copiar ID)

5. **Instale e rode**
   ```
   pip install -r requirements.txt
   python bot.py
   ```

6. **Use o bot**
   No seu servidor, digite `/painel-feedback` em qualquer canal (precisa
   ser administrador) — isso publica a mensagem com os dois botões.

## Observações
- Cada pessoa só consegue resgatar o cargo uma vez (o bot verifica se ela já tem).
- Os botões continuam funcionando mesmo se o bot reiniciar.
