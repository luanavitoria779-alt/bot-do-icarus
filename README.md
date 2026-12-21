# Bot do Ícarus — versão ampliada, sem Gartic

## Conteúdo incluído
- Verdade ou Desafio: 50 perguntas de verdade e 50 desafios.
- Adivinhe as Palavras: banco com 179 respostas diferentes.
- Adivinhe pelos Emojis: 113 enigmas.
- Correio Anônimo.
- Ranking geral.

## Regra de não repetição
Palavras, enigmas, perguntas e desafios são sorteados sem repetir enquanto ainda houver itens inéditos daquele banco. Quando o banco inteiro acabar, um novo ciclo começa. O histórico é guardado no mesmo banco SQLite do ranking.

## Render
Build command: `pip install -r requirements.txt`
Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`

Variáveis de ambiente:
- `BOT_TOKEN`: token do bot do Telegram. Não compartilhe.
- `WEBHOOK_SECRET`: segredo aleatório longo para o webhook.
- `GRUPO_ID`: ID numérico do grupo para o Correio Anônimo.
- `RENDER_EXTERNAL_URL`: endereço público do Render (normalmente automático).
- `DB_PATH`: opcional; caminho do banco SQLite. O padrão é `icarus.sqlite3`.

## Comandos
- `/start` e `/ajuda`
- `/palavras`: rodada com até 10 palavras inéditas
- `/emoji`: rodada com até 10 enigmas inéditos de emojis
- `/dica`: próxima dica; pontuação por acerto 30/20/10/5
- `/pular`: pula o desafio, sem pontos
- `/vd`: entra na lista de Verdade ou Desafio
- `/vd_iniciar`: começa com pelo menos 2 participantes
- `/vd_sair`: sai da lista
- `/placar`: ranking geral
- `/anonimo`: no privado, envia um recado ao grupo sem exibir o nome

## Importante sobre armazenamento e testes
O histórico de não repetição e o ranking usam SQLite. No Render, o arquivo pode ser perdido em reinicializações/deploys se ficar no disco temporário. Para manter ranking e histórico entre reinicializações, é necessário usar armazenamento persistente e apontar `DB_PATH` para esse local. Sem isso, o bot não consegue garantir que continuará lembrando os itens já usados após perder o arquivo.

As partidas em andamento e a lista de participantes do Verdade ou Desafio ficam na memória do processo e podem ser perdidas quando o serviço reiniciar ou dormir. Os participantes precisam abrir o privado do bot e enviar `/start` antes de receber mensagens privadas. O Correio Anônimo oculta o nome no grupo, mas não garante anonimato perante administradores do bot, Telegram ou hospedagem.

Este pacote passou por verificação de sintaxe Python e revisão estática dos bancos de conteúdo. Ainda precisa ser implantado e testado no Telegram/Render; a integração completa não foi executada neste ambiente.
