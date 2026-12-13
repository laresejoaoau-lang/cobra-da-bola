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
