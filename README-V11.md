# Cobra da Bola V11 — Game Show Edition

Atualização visual e de experiência baseada na V10.5. Não altera o banco de perguntas (1.345 perguntas, 318 carreiras e 23 listas), nem as regras de confrontos fixos, pontuação, validação de sobrenomes ou seleção múltipla de categorias.

## Atualizar
- Envie os arquivos do ZIP para a raiz do repositório existente no GitHub (substitua os anteriores).
- Render Build Command: `python expand_bank.py --check`
- Render Start Command: `python server.py`
- Após o deploy, atualize o navegador. Não requer dependências ou contas externas adicionais.

## Novidades
- Página inicial com arte vetorial de estádio própria, atalhos para partidas, dez modalidades e identidade esportiva.
- Duelo com apresentação dos adversários, placar segmentado, destaque do jogador ativo, estados de rodada, animação de ponto, alertas de empate e match point, Sniper, Hat-trick, On Fire e Enciclopédia (conforme os dados de partida disponíveis).
- Layout desktop com pergunta e equipes lado a lado; mobile com as duas listas completas e mais compactas.
- Cores próprias por modalidade, linha do tempo das carreiras com emblemas genéricos de iniciais (não são escudos oficiais), celebração de vitória e efeito sintetizado de torcida.
- Carta do perfil baseada em dados reais (OVR estimado), raridades por XP, acompanhamento das missões diárias/semanais (UTC) e acabamentos cosméticos locais do buzzer desbloqueados por XP. Missões são metas de desempenho, não concedem bônus de XP adicionais.
- Histórico de rivalidades em duelos 1x1 concluídos entre dois perfis humanos, registrado a partir desta versão. Não contabiliza os confrontos internos das equipes nem partidas contra bots.
- Opção de gráficos reduzidos; controles separados de áudio e tela cheia. Redução de rolagem automática e preservação de campos e painéis abertos durante atualizações de estado.

## Limitações
- Narração mantém o sintetizador pt-BR do navegador. Não há voz neural profissional nem áudios pré-gerados; requer serviço externo e integração posterior. Não há fotos de jogadores nem escudos oficiais licenciados. Arte e efeito de torcida são sintetizados, não gravações reais.
- A arquitetura ainda reconstrói partes do DOM ao mudar o estado da rodada; atualizações de palavras continuam incrementais. Não há garantia de 60 FPS, nem benchmark em dispositivos reais.
- As estatísticas e rivalidades usam SQLite existente; armazenamento efêmero no Render gratuito não preserva dados após reinicialização. O cosmético escolhido fica local no navegador.
- Não alterado o banco de dados. Meta antiga de 7.200 perguntas/1.000 carreiras não atingida por esta atualização.

## Testes
`python -m unittest discover -v` — 32 testes, incluindo regressão e novos testes de missões, rivalidade única e sigilo do texto. Verificação do banco via `python expand_bank.py --check`. Teste visual no Chromium com servidor Python real por ponte HTTP (restrições de navegação do ambiente), desktop e mobile de 390 px, criação de partida 5x5. Não é teste de deploy, de áudio real, nem de WebSocket ponta a ponta no navegador.
