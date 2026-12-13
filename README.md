# Cobra da Bola — Arena V6

Projeto independente, inspirado no formato descrito pelo usuário. Não é um produto oficial do canal.

## Rodar
1. Instale Python 3.9+ (se ainda não tiver).
2. Extraia o ZIP e abra o terminal na pasta extraída.
3. Execute `python server.py` (Windows: também pode usar `py server.py`).
4. Abra http://localhost:8080 no navegador.

Na mesma rede Wi-Fi, os amigos acessam `http://IP-DO-COMPUTADOR:8080` (libere o acesso do Python no firewall se necessário). Para amigos fora da rede, hospede o servidor em uma plataforma que execute Python continuamente e abra a URL pública; se você ainda não tiver hospedagem. O servidor aceita a variável de ambiente PORT. Não exponha o servidor de desenvolvimento diretamente à internet sem um proxy HTTPS e controles de segurança.

## Novos formatos (V3)

- 1x1: dois jogadores, final direta até a pontuação configurada (10 por padrão).
- Individual de 3: todos disputam a fase de carreira; os dois primeiros classificados disputam a final.
- Os modos de equipes 2x2 a 5x5 continuam disponíveis.
- Para atualizar no Render, substitua os arquivos na raiz do repositório GitHub e faça commit. Se Auto-Deploy estiver desativado, use Manual Deploy → Deploy latest commit. Salas em andamento serão perdidas na reinicialização.

## Banco de perguntas V6

- 10 categorias, cada uma com 200 perguntas: 25 muito fáceis (12,5%), 25 fáceis (12,5%), 90 médias (45%), 40 difíceis (20%), 20 impossíveis (10%). Geral reúne as 2.000 perguntas sem criar cópias.
- 150 carreiras: 19 muito fáceis, 19 fáceis, 67 médias, 30 difíceis e 15 impossíveis. Arredondamento necessário porque 25% e 45% de 150 não são números inteiros.
- O anfitrião escolhe categoria, dificuldade das perguntas e dificuldade das carreiras separadamente na criação da sala. O padrão é Geral + Mista. No modo misto, todo o conjunto escolhido é embaralhado no servidor; a distribuição é a do banco, não uma cota rígida a cada 10 perguntas.
- As perguntas não se repetem até acabar o conjunto selecionado; a revanche preserva o baralho restante enquanto o servidor e a sala existirem.
- Recorte histórico: campeonatos, resultados e estatísticas em geral até 2024; carreiras com passagens registradas até 2025. A data da pista é o ano de início da passagem/chegada, não o período integral de contrato. Algumas trajetórias incluem empréstimos e times B; não são necessariamente exaustivas. Dificuldade é estimativa editorial.
- Referências históricas de consulta no campo `notes` do JSON: FIFA, UEFA, RSSSF, France Football e ge. As 2.000 perguntas e 150 trajetórias não foram verificadas individualmente; revise eventuais ambiguidades antes de competições formais.
- Para atualizar o Render existente: substitua os quatro arquivos juntos, porque o novo formato de `questions.json` requer o `server.py` e `index.html` da V6. O endereço público permanece o mesmo.

## Regras
- Duas equipes de 2–5 jogadores; anfitrião inicia quando as vagas estiverem completas. Todos participam, inclusive o anfitrião.
- Duelo por pergunta, com alternância de participantes. Buzzer por ordem de recebimento no servidor; o adversário ganha um ponto se o primeiro errar ou estourar o tempo; não há segunda tentativa. Os dois duelistas precisam votar Passar para pular sem pontuação.
- A equipe que atingir o alvo (10 por padrão) vence. No 2x2, seus integrantes vão direto à final. Nos outros modos, acertar uma carreira garante uma vaga (2 ou 4). Os demais disputam as vagas restantes. Cada carreira começa mostrando apenas o primeiro clube do banco. Um palpite errado (ou tempo de resposta esgotado) elimina o participante somente daquela carreira e revela a próxima pista, quando houver. O botão Passar (tecla P) registra um voto por pista; a próxima pista aparece quando todos os participantes ainda aptos passam. Os votos são reiniciados a cada pista ou erro. Quem passou ainda pode acionar o buzzer enquanto a pista não mudar. Sem limite de tempo para decidir entre buzzer e passar nessa fase; o tempo para digitar a resposta permanece. Se todos errarem ou todos passarem na última pista, a resposta é revelada e começa outra carreira. Ao acertar, a vaga é garantida e a trajetória do banco é revelada.
- No 5x5, semifinais 1º x 4º e 2º x 3º, sucessivas; vencedores vão à final. Final e semifinal usam o mesmo alvo de pontos.
- Todos permanecem na sala como espectadores quando eliminados. Anfitrião pode reiniciar o torneio após a final, mas não pode pular perguntas unilateralmente. O botão Sair da sala encerra a sessão no servidor e libera a vaga. Se o anfitrião sair, outro participante assume automaticamente.
- Banco editável: `questions.json` com 2.000 perguntas em 10 categorias e 150 trajetórias. Respostas aceitam aliases, acentos e pequenas diferenças. Perguntas embaralhadas e sem repetição até esgotar o conjunto selecionado.

## Limites do protótipo
Estado em memória: reiniciar o servidor apaga as salas. Reconexão no mesmo navegador funciona enquanto a vaga estiver reservada (60 segundos no lobby e 120 segundos durante o torneio). Sincronização por polling de 300 ms e arbitragem do buzzer pelo servidor, com possível diferença de latência entre jogadores. Sem cadastro, ranking global, bots, chat, painel de apresentador separado, persistência, controles de moderação. As perguntas ainda não foram auditadas individualmente em fontes externas. Para implantação pública, adicione HTTPS, rate limiting, expiração de salas, autenticação e monitoramento.

## Saída e desconexão (V5, preservada na V6)

- Sair da sala libera a vaga imediatamente; o anfitrião é transferido automaticamente. Salas vazias são apagadas.
- Fechar a aba ou perder conexão libera a vaga após 60 segundos no lobby ou 120 segundos durante o torneio, se não houver reconexão.
- Se um competidor ainda em disputa sair, o torneio retorna ao lobby para reposição da vaga; espectadores eliminados podem sair sem interromper o jogo.

## Ritmo e áudio (V6)

- 4 segundos de leitura antes do buzzer, 20 segundos para acionar (configurável), 18 segundos para responder (configurável), 6 segundos para exibir o resultado.
- Som sintetizado localmente via Web Audio API, com opção de silenciar. O navegador pode exigir um clique ou toque para habilitar áudio.
- Fase de carreira mantém o bloqueio após erro e a votação por pista.
- Níveis estimados com critérios de notoriedade e especificidade; 55 perguntas repetitivas de História e Seleções substituídas. As 2.150 entradas não passaram por auditoria factual integral.
- Testes: contagem e unicidade de perguntas, filtros, seis formatos de torneio e API HTTP com duas sessões. Teste visual em navegador bloqueado pelo ambiente; validar som e interface em aparelhos reais após deploy.
