# V10.5 — expansão editorial parcial

Esta versão preserva os IDs das 1.200 perguntas e 277 carreiras da V10.4, as mecânicas, a seleção múltipla e a correção de sobrenomes. Acrescenta 145 perguntas e 41 trajetórias de principais clubes profissionais, sem prometer cobertura de todas as passagens. O acervo é de 1.345 perguntas, 318 carreiras e 23 listas. As novas entradas ainda não foram auditadas individualmente. As referências temáticas não provam a verificação factual de cada entrada.

A meta de 600 perguntas por categoria e 1.000 carreiras não foi atingida neste pacote. As quotas dos cinco níveis são arredondadas pelo método dos maiores restos por categoria; na meta de 600 serão exatamente 75/75/270/120/60. As carreiras continuam próximas da distribuição pretendida.

## Atualização no Render

Substitua os arquivos de atualização no mesmo repositório GitHub. O Build Command permanece `python expand_bank.py --check`, e Start Command `python server.py`. A validação de meta integral, quando disponível, é `python expand_bank.py --check --require-600-per-category` (valida apenas a meta de perguntas; o importador de carreiras valida sua própria meta).

## Importador opcional de carreiras

A base OpenFootballBase-Data (release data-1.46.4) deriva dados de Wikipedia, Wikidata e outras fontes. Consulte os créditos e licenças originais: https://github.com/florentfougeres/OpenFootballBase-Data. O arquivo integral não pôde ser baixado neste ambiente; a leitura real do Parquet e o alcance da quota ainda não foram testados. A transformação de trajetórias foi testada em exemplos simulados. Não altere o comando do Render para obrigar essa importação antes de validar localmente.

Em uma máquina com acesso à internet e Python:

```
python -m pip install duckdb
python import_openfootball_careers.py --download
```

O comando acima só simula. Se confirmar 1.000 carreiras, rode `python import_openfootball_careers.py --download --apply`. Também pode baixar a fonte em https://github.com/florentfougeres/OpenFootballBase-Data/releases/download/data-1.46.4/openfootballbase-data.tar.gz e usar `--archive caminho-do-arquivo.tar.gz` em vez de `--download`. O importador confere SHA256, preserva os índices anteriores, rejeita registros inconsistentes e só grava se atingir exatamente 1.000 carreiras e a quota. Envie então apenas o `questions.json` atualizado ao GitHub. O jogo não precisa de DuckDB em produção.

## Importador editorial

`python import_editorial.py arquivo-revisado.json --require-full` valida uma coleção de novas perguntas no mesmo formato do array quiz de questions.json. Use `--apply` para gravar somente após passar na validação. Não gera automaticamente perguntas; detecta duplicatas textuais e possíveis duplicatas semânticas, exige fontes e filtra placares/datas de partidas isoladas. Esses controles não substituem revisão humana. Não há 6 mil perguntas adicionais prontas neste importador.

## Testes

29 testes automatizados locais passaram, incluindo regressões e duas verificações do importador com registros simulados. O deploy e a importação da base real ainda não foram realizados.
