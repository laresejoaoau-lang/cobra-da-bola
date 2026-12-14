# Cobra da Bola V10.2 — Banco editorial

## Atualização
Esta versão substitui o banco de perguntas da V10.1 por 600 perguntas, em 12 categorias + Geral. São 377 enunciados escritos/reformulados individualmente nesta revisão e 223 selecionados do banco anterior. Proporções globais: 75 muito fáceis, 75 fáceis, 270 médias, 120 difíceis e 60 impossíveis. Cada categoria tem todos os níveis, mas não necessariamente as mesmas proporções/quantidades. A categoria Geral usa a união de todas as perguntas.

Não há geração automática de perguntas por placar/data de jogos comuns. O importador antigo foi desativado para perguntas. Foram preservadas as regras e a interface V10.1, as 277 carreiras e as 23 listas presentes no pacote local anterior. Os dados importados externamente durante um build antigo não estão incluídos neste ZIP. As referências são temáticas, não uma auditoria factual individual; a dificuldade é editorial, não uma medição de jogadores reais.

## Render
Substitua os arquivos do pacote de atualização no repositório. O Build Command recomendado é `python expand_bank.py --check`. O Start Command continua `python server.py`. O comando legado `python expand_bank.py && python expand_bank.py --check --require-full` também é aceito para permitir a atualização automática: a antiga meta de 10.000 perguntas é explicitamente ignorada com aviso no log e só é validado o novo banco editorial.

Se quiser reconstruir as carreiras importadas (até 1.000), use o Build Command opcional `python expand_bank.py --careers-only && python expand_bank.py --check`. Isso depende da disponibilidade e do esquema dos CSVs externos; não foi validado com os arquivos completos nesta revisão. A opção não gera perguntas. As carreiras importadas podem ser trajetórias parciais. Se tiver um backup das carreiras já importadas, preserve-o antes de substituir o banco.

## Histórico
Se houver SQLite persistente, uma migração única arquiva IDs antigos das perguntas e IDs de carreiras importadas acima das 277 entradas base, preservando estatísticas agregadas, perfis e ELO. Histórico de revisão de perguntas e correções antigas não será aplicado aos novos IDs. O ranking diário do dia da migração é reiniciado. Faça backup do SQLite antes do deploy, especialmente se utilizar armazenamento persistente. Como antes, o Render gratuito não garante persistência local. Salas ativas são interrompidas em um deploy.

## Testes locais
`python -m unittest test_bank.py test_v10.py -v` — 14 testes aprovados, incluindo contagem/proporções, bloqueio de perguntas com data completa, migração de índices, seis formatos de jogo, adversários fixos, passes consecutivos, grupos, listas, treinamento, carreira reversa e pontuação. Não houve teste no Render nem auditoria factual individual integral. O teste de importação de carreiras verifica a lógica de uma sequência conectada, não o download de bases completas.
