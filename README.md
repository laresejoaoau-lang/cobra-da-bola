# Atualização V11 — Game Show Edition

Consulte [README-V11.md](README-V11.md) para novidades, implantação, testes e limitações.

# Cobra da Bola V10.3 — Categorias combinadas + expansão editorial parcial

## O que mudou
- Seletor com caixas de seleção para combinar quantas categorias quiser, sem Ctrl. O botão Geral utiliza todas as categorias. Contagem atualizada pela API /api/categories, sem expor as respostas. As predefinições salvam as categorias.
- Servidor valida a seleção, mantém as opções antigas compatíveis e filtra o banco pelo conjunto escolhido, respeitando as dificuldades. O sorteio alterna categorias e estilos quando há opções, preservando a aleatoriedade e evitando repetição até o fim do baralho normal. As regras categoria fixa por dupla e virada usam apenas categorias da sala. O Desafio Diário permanece Geral para manter a competição comum. Maratona de carreiras e Lista Infinita usam seus bancos específicos.
- Banco com **1.200 perguntas**, sendo 600 originais da V10.2 e 600 adicionadas (436 entradas escritas/reformuladas individualmente, 164 selecionadas do acervo anterior). A expansão é parcial: a meta de 600 perguntas por categoria (7.200) NÃO foi alcançada. Não foram importadas perguntas de partidas aleatórias. O filtro evita datas completas, placares de jogos comuns e repetição textual exata; não garante ausência de duplicação semântica ou erros factuais. As referências são principalmente temáticas, não uma auditoria de cada pergunta.
- 120 perguntas em Brasileirão, Libertadores, Champions League, Copa do Mundo, Seleções e História. 80 em Futebol europeu, Mercado de transferências, Recordes, Ídolos, Início de carreira e Desafios especiais. Cada categoria respeita 12,5% muito fáceis, 12,5% fáceis, 45% médias, 20% difíceis, 10% impossíveis.
- 277 carreiras e 23 listas locais preservadas. Se o Render tiver gerado 1.000 carreiras em um build anterior, faça backup do arquivo de dados antes de substituí-lo ou reimporte usando o comando opcional de carreiras da V10.2. A importação de carreiras não foi testada com dados externos nesta atualização.

## Atualizar no Render
Extraia o ZIP e envie os arquivos à raiz do mesmo repositório. Build Command: `python expand_bank.py --check`. Start Command: `python server.py`. O comando antigo com `--require-full` ainda é compatível (aviso de legado); para exigir explicitamente 600 por categoria use `python expand_bank.py --check --require-600-per-category`, que atualmente FALHA de propósito porque a meta não foi atingida. Não use esse último comando para publicar a versão parcial.

Se houver banco SQLite persistente, faça backup. Os primeiros 600 índices de perguntas da V10.2 são preservados. Entradas administrativas previamente adicionadas a partir do índice 600 são arquivadas pela migração para evitar associação com as novas perguntas. Correções existentes dos primeiros 600 índices são preservadas na atualização da V10.2. O ranking diário do dia da migração é reiniciado. A migração legada da V10.2 continua aplicável a quem atualizar diretamente de versões anteriores.

## Testes
`python -m unittest test_bank test_v10 test_categories -v` — 20 testes passaram, inclusive 14 anteriores e seis novos para validação, união de categorias, dificuldades, sorteio, Show do Milhão e regras de equipe. JavaScript passou em `node --check`. O seletor, o preset, a largura de celular e a criação de partida contra bots com duas categorias foram testados em Chromium via ponte HTTP para o servidor local. A navegação HTTP direta foi bloqueada pelo ambiente. Não houve teste no Render nem auditoria factual integral. As proporções e a ausência de duplicatas de texto normalizado foram validadas automaticamente.


---

## Documentação das versões anteriores (histórico)

# AVISO — V10.2: banco editorial

As instruções de expansão automática de perguntas da V10.1 estão obsoletas. Consulte [README-V10.2.md](README-V10.2.md) para atualização, validação e importação opcional de carreiras.

# Atualização V10.1

Veja `README-V10.1.md` para contagens atuais, importador, fontes, instruções de atualização e limitações. O histórico abaixo descreve a V10 original.

# Cobra da Bola — Arena V10 (versão de testes)

## Atualização do GitHub e Render
Extraia o ZIP e envie **todos os arquivos** para a raiz do mesmo repositório. Não envie o ZIP, banco de dados, nem chaves privadas. No Render mantenha `python server.py` como Start Command. Não há novas dependências externas. Após o deploy, recarregue a página. As salas atuais são mantidas em memória e serão encerradas durante um reinício.

## V10
- Preserva a V9.3: confrontos fixos, rotação após acerto/erro, passe unânime com a mesma dupla, revelação progressiva e congelamento do texto.
- Configurações opcionais recolhidas: escalação secreta, jogadores prontos, duas pontuações, dificuldade progressiva, limite de passes, três perguntas por dupla, categoria por dupla, virada, desafio do capitão, sem pressa e carreira reversa. A escalação secreta é exclusiva do torneio multiplayer de equipes. A opção de virada escolhe a categoria da pergunta seguinte, não da pergunta atual.
- Preparação no lobby: nome/cor da equipe, teste de buzzer, tela cheia, prontidão e escalações. Predefinições são guardadas no dispositivo. No passe do duelo o jogador que votou fica aguardando a ação do rival.
- Treinamento: 10 rodadas, categorias, revisão de erros e pontos fracos com perfil, carreiras, reação e antecipação. Sem ELO; sem histórico, usa perguntas da categoria. Treino de antecipação mantém o texto parcial congelado.
- Lista infinita: dois adversários, alternando respostas válidas e diferentes, primeiro a dois pontos (quatro temas iniciais). Quem repete, passa ou erra perde a lista. Se todos os itens forem citados, quem citar o último ganha. Fontes: FIFA, UEFA e France Football (em `lists.json`).
- Campeonato: com seis ou mais participantes, dois grupos, cinco perguntas por grupo; os dois melhores de cada grupo avançam para semifinais cruzadas e final. Empates na classificação usam a ordem sorteada inicial.
- Relatório de partida: acertos, erros, pontos, passes, reação, combo, premiações. Os relatórios são da sala atual. O histórico de perfis continua usando SQLite. Estatísticas do treino não alteram ELO. As novas estimativas de dificuldade excluem passes e respostas antecipadas, com 30 tentativas completas antes da recalibração.
- Bots: decisões probabilísticas em intervalos, com personalidade, categoria e fração revelada; não são um modelo semântico de conhecimento. O equilíbrio necessita de partidas reais. Trilha sintetizada opcional (desligada por padrão), volume separado do narrador/efeitos/trilha, vibração e tela cheia quando suportadas.
- WebSocket de leitura para estados da sala; ações continuam via HTTP. Se o WebSocket falhar, o navegador retorna a consultas HTTP. IDs de solicitações evitam repetição de ações já aceitas no mesmo jogo. O servidor revoga a sessão na saída. Conexões SQLite fechadas automaticamente. `test_v10.py` contém testes de regressão.
- Banco: 2.313 perguntas (2.170 antigas + 143 de transferências derivadas das trajetórias cadastradas), 150 carreiras e quatro listas separadas. Não há perguntas com texto exatamente repetido após normalização. As 143 novas têm explicações e referência interna à base de carreiras, NÃO são auditoria externa. A distribuição exata dos 2.000 itens originais foi mantida; a ampliação altera a distribuição agregada e o total da categoria transferências.

## Limitações e próximos itens
- Narrador continua usando voz pt-BR do navegador: não há narrador neural, áudio pré-gerado nem alinhamento palavra a palavra profissional. Não foi feita integração com serviço pago. Trilha é sintetizada, não gravação de estádio.
- A meta de 10.000 perguntas e 1.000 carreiras e os acervos de escudos, uniformes, escalações, conexões e narrações não foram atingidos. Não foi feita auditoria factual ou de duplicidade semântica completa. Só quatro listas de demonstração.
- Não inclui espectador com vaga separada, QR Code, escudo personalizável, ping individual distribuído, adição manual de bots por vaga, modo broadcast, recuperação de sala após reinício ou ambiente de staging criado. Sem compensação de latência e sem proteção antitrapaça competitiva completa.
- `COBRA_ADMIN_KEY` permanece igual. `COBRA_DB` pode apontar para um disco persistente montado (por exemplo, `/var/data/arena.sqlite3`). No plano sem disco persistente, SQLite pode ser perdido ao reiniciar. Não há migração para banco externo nesta versão. Não foi feito deploy no Render do usuário.
- Testes locais: `python -m unittest -v test_v10.py` (9 testes: formatos clássicos, dupla fixa/passes, escalação secreta, pontuação dupla, treino, lista, grupos, carreira reversa, pontuação por erro). Testes HTTP e WebSocket reais locais passaram para criação, conexão, ação repetida e saída. Chromium com ponte HTTP confirmou a home, 5x5 e treino de antecipação; o ambiente bloqueou navegação direta. Não foram testadas todas as combinações opcionais, a voz real, nem jogadores em redes distintas.

---

## Documentação histórica da V9 (referência)

# Cobra da Bola — Arena V9

## Novidades da V9
- Home organizada por modalidade, páginas separadas para salas, perfil/ranking e administração; formulário com opções avançadas recolhidas e campos relevantes à modalidade.
- Placar compacto, cronômetro integrado, pergunta e buzzer em destaque, chat e moderação recolhidos. Layout responsivo.
- Áudio: abra **Áudio** para selecionar e testar uma voz pt-BR do dispositivo e ligar/desligar narração. Não é usado fallback para vozes estrangeiras. Se não houver pt-BR, o texto e os efeitos continuam funcionando. A voz não é um arquivo de áudio profissional nem um serviço TTS externo.
- Nos duelos clássicos, a narração usa somente palavras autorizadas pelo servidor, em pequenos trechos sem fila de fala acumulada. O início da fala e eventos de palavra guiam a exibição, com fallback de até aproximadamente 650 ms após recebimento de cada palavra (dependendo do navegador e rede). Em caso de voz lenta, palavras podem aparecer antes de serem faladas ou serem omitidas da narração para evitar atraso crescente. O clique local cancela a voz, envia a contagem de palavras visíveis e o servidor congela a pergunta para todos. Sincronização absoluta entre dispositivos não é garantida.
- Ritmo padrão de 0,55 s por palavra, configurável em opções avançadas.
- Carreiras e modalidades arcade mantêm suas regras anteriores de apresentação, com leitura de pistas/pergunta sem fila acumulada.
- Banco de perguntas e persistência da V8 preservados. Para atualizar, envie todos os 11 arquivos ao mesmo repositório e aguarde o deploy do Render.
- Validação: Chromium com HTML carregado localmente e ponte de chamadas HTTP ao servidor Python (a navegação direta foi bloqueada no ambiente). Testes de navegação das oito modalidades, layout 390 px, acesso a perfil/salas, início de partida contra bot e buzzer com voz simulada pt-BR. Voz real e sincronização entre dispositivos físicos ainda não validadas.

# Cobra da Bola — Arena V8 (prévia ampliada)

Projeto independente inspirado no formato descrito pelo usuário. Não é produto oficial do canal. A V8 preserva o jogo original e acrescenta módulos, sem dependências externas de Python.

## Atualizar o site existente no Render

1. Extraia o ZIP e envie **todos os arquivos** diretamente na raiz do mesmo repositório GitHub. Substitua os anteriores, não envie só o ZIP. Não envie `arena.sqlite3` (criado pelo servidor) nem chaves secretas. O endereço do site permanece igual.
2. Commit changes; Auto-Deploy ou Manual Deploy → Deploy latest commit. Build Command `echo Ready`, Start Command `python server.py`, Python 3.10+ (Render já usa versões recentes). Salas abertas são encerradas pelo deploy.
3. Opcional: em Environment no Render, defina `COBRA_ADMIN_KEY` para uma senha aleatória, forte e privada. Não a escreva no GitHub nem compartilhe com amigos. Sem essa variável o painel administrativo fica desativado. O painel permite carregar/editar/adicionar por JSON e listar denúncias.
4. **Persistência real:** o banco SQLite é salvo em `arena.sqlite3` por padrão. O plano Free do Render apaga arquivos locais em restart/redeploy/suspensão. Para manter perfis, ranking, denúncias e edições, anexe um disco persistente num plano pago, por exemplo `/var/data`, e defina `COBRA_DB=/var/data/arena.sqlite3`. A V8 não possui integração com PostgreSQL. Não use o ranking como histórico durável até configurar armazenamento. Documentação: https://render.com/docs/free e https://render.com/docs/disks. As salas continuam em memória mesmo com disco.
5. Para testar no PC, abra terminal na pasta e rode `python server.py`, abra http://localhost:8080. Use `PORT` para mudar a porta.

## Modos

- Original: 1x1, individual de 3, 2x2 a 5x5; pontos, classificação, carreira progressiva, final e semifinal preservados. Amigo ou bot. Buzzer com revelação palavra por palavra e congelamento no servidor. Erro vale ponto do adversário, unanimidade para passar. Preparação, duração, velocidade e resultado configuráveis; morte súbita opcional (dois de diferença ao alcançar o alvo). Handicap de até 3 pontos em 1x1 contra bot. Ordem de chegada do servidor continua sendo a regra; não existe compensação de latência implementada nesta versão.
- Show do Milhão: 15 perguntas, prêmios virtuais, marcos de segurança, 3 pulos e uma ajuda de cada tipo (Cartas, Placas clicáveis, Universitários). Os universitários usam respostas simuladas. Pulso sonoro a partir da quinta pergunta. Sem dinheiro real.
- Sobrevivência: respostas simultâneas, três vidas por pessoa; erros, passes ou tempo esgotado custam vida. Último sobrevivente ganha (se todos forem eliminados juntos, maior pontuação; empate usa ordem interna).
- Contra o relógio: solo, 60/120/180 s, respostas e passes, contagem total.
- Maratona: solo ou grupo/bots; clubes progressivos, erro bloqueia aquela carreira, votos para passar, primeiro acerto encerra a carreira. Vence quem atingir a meta de acertos.
- Rei da mesa: dois ativos por pergunta; um acerto isolado mantém o vencedor e desloca o perdedor ao fim da fila. Meta de acertos define campeão. Empate na pergunta mantém a dupla.
- Campeonato: classificação em cinco perguntas simultâneas (grupo único), até quatro classificados, semifinais e final, duelos com meta configurada. Com três, líder vai direto à final. Empates na fase de grupo seguem ordem interna sorteada. Não é ainda um campeonato de múltiplos grupos.
- Desafio diário: solo, dez perguntas sorteadas por data UTC. Só o primeiro resultado final de cada perfil é registrado no ranking diário; sem perfil, não há registro. Não há garantia contra pessoas que consultem respostas ou joguem como convidado antes.

## Perfis e dados

Cadastro opcional, chave de recuperação privada (guarde a chave), XP, nível, ELO, precisão, melhor combo, conquistas, reação média, recorde do milhão, histórico e desempenho por categoria. Ranking global, mensal (incrementos ELO mensais), favoritos no navegador a partir do ranking global e ranking diário. Ranqueada apenas 1x1 humano, ambos com perfil. Não há matchmaking automático, email, senha tradicional, recuperação da chave perdida nem proteção suficiente para competição pública de alto risco. Favoritos são locais e limitados aos 50 perfis do ranking global. As estatísticas são iniciais, não auditadas para uso competitivo.

Dificuldade adaptativa opcional: usa acertos/tentativas e passes de humanos após pelo menos 30 registros; antes disso conserva nível editorial. A classificação pode mudar as proporções dentro do filtro; a distribuição original do banco fica intacta. Bots não contam na telemetria; o modo adaptativo também ajusta periodicamente o nível de bots em duelos. Perguntas já vistas por perfis são preteridas quando o baralho é refeito; não é uma garantia absoluta de ausência de repetição entre partidas. O milhão prioriza a progressão de dificuldade.

## Moderação, narração e conteúdo

Chat e reações, lista de salas públicas, expulsão e bloqueio por nome no lobby, denúncia de pergunta, contestação de resposta em duelos humanos (unanimidade dos demais humanos; corrige o ponto se aceita), replay do trecho congelado no buzzer. O botão Sair comunica ao servidor e revoga o token; opcionalmente um bot assume a vaga no torneio original. Aviso de fechamento e tolerância de reconexão preservados. Não há garantia de bloquear uma pessoa que troque de nome. O texto e as respostas permanecem no servidor até o momento de revelar. A narração opcional do navegador lê apenas o texto liberado e é cancelada no buzzer; qualidade, atraso e disponibilidade da voz pt-BR dependem do navegador. Não é narração profissional ou sincronização exata por fonema. PWA com manifesto e service worker; precisa de internet, instalação depende do navegador.

Banco: 2.170 perguntas (2.150 da V7 + 20 desafios especiais) e 150 carreiras. Novos exemplos de dicas, companheiros em comum, estatísticas, bandeira, uniforme ilustrativo e escalação parcial. As 20 entradas extras são uma amostra, sem distribuição fixa por nível; as 10 categorias originais mantêm suas 200 perguntas e a distribuição 25/25/90/40/20. A categoria início tem 150 perguntas. As carreiras mantêm 19/19/67/30/15. Dados herdados e novos não passaram por auditoria factual integral. Não há ainda banco real de escudos, narrações históricas licenciadas, uniformes históricos completos ou desafio alternado de listas de nomes. Também não há avatares individuais de bots ou serviço externo de autenticação. Bots têm nomes, personalidade, diferenças de reação e precisão; equilíbrio ainda experimental.

## Testes e limites

Testes executados no ambiente: compilação Python, sintaxe JavaScript via Node, progressão lógica dos seis formatos antigos e seis modalidades adicionais (incluindo maratona multi e solo), contestação com correção de placar, ajudas, e HTTP local com duas sessões, criação/entrada/saída, perfil, listagem pública e admin. Não foi realizada validação visual em navegador, narração/PWA em aparelhos reais ou simulação de latência Brasil–Austrália; não foi publicado no Render. A versão é uma prévia ampla para testes, não uma plataforma de competição pronta para escala. Recomendamos manter repositório privado, não compartilhar chaves, usar HTTPS e não usar o ranking para prêmios de valor real. Banco e perfis são pessoais da instância; proteja o disco e faça backups. Sem garantias de disponibilidade/antiabuso de nível de produção.

### V9.1 — Correção de formatos contra bots
- A troca entre amigos e bots e o retorno à seleção de modalidades não redefinem o formato escolhido.
- O formulário informa quantos bots e participantes serão criados no torneio original.
- A configuração inicial é 1x1, mas os seis formatos continuam disponíveis.


## V9.2 — correção do duelo de equipes
- Ambas as equipes aparecem completas durante a fase de duelos, inclusive no celular. Os participantes ativos, quem está respondendo e quem passou recebem identificação.
- Se os dois duelistas votarem em Passar, uma nova pergunta é sorteada para a mesma dupla após a exibição da resposta, sem pontuar nem consumir a vez. Acertos, erros e esgotamento do tempo sem buzzer conservam a rotação anterior.
- Para atualizar a V9.1, substitua `server.py` e `index.html` no repositório.


## V9.3 — adversários fixos
- O sorteio inicial define os confrontos por posição nas duas equipes. A mesma sequência de duplas se repete durante toda a fase de equipes, nos formatos 2x2, 3x3, 4x4 e 5x5, com humanos e bots.
- Passe unânime mantém a dupla e o placar; acerto, erro ou esgotamento do tempo de buzzer sem resposta avançam para a próxima dupla.
- Quando a substituição por bot está habilitada, ele assume a posição do jogador que saiu, mantendo o adversário daquela vaga. Uma nova partida pode sortear outras duplas.
- Para atualizar a V9.2, basta substituir `server.py`.
