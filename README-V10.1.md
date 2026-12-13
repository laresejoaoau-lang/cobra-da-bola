# Cobra da Bola V10.1 — Banco de dados (base local + importador)

## O que está incluído e o que NÃO está concluído

A base pronta para jogar contém **2.491 perguntas, 277 trajetórias e 23 desafios de listas**. A V10 continha 2.313, 150 e 4, respectivamente. Os arquivos da interface e da lógica da V10 permanecem idênticos; as entradas antigas mantêm os mesmos índices e conteúdo, com metadados adicionais. Os novos dados editoriais não foram integralmente verificados. As trajetórias são passagens selecionadas em ordem cronológica, não uma garantia de carreira completa. Dezesseis resultados de 1930 foram conferidos diretamente no CSV Fjelstul.

As metas de 10.000 perguntas, 1.000 carreiras, 500 transferências misteriosas, 300 escalações, 500 conexões e 300 listas **não estão presentes no ZIP**. O importador foi preparado para gerar e validar essas quantidades com os arquivos estruturados das fontes externas. O download dos arquivos integrais foi bloqueado no ambiente de elaboração; portanto, a execução com dados reais ainda não está validada. Não há imagens novas de escudos ou uniformes: esses desafios dependem de um acervo visual devidamente licenciado e de suporte da interface. Escalações importadas são desafios de texto com dez titulares e um faltante, e conexões exigem o mesmo titular em três partidas específicas, aceitando os nomes que constam da interseção dos três elencos.

### Base incluída

| Nível | Perguntas | Carreiras |
|---|---:|---:|
| Muito fácil | 311 | 35 |
| Fácil | 311 | 34 |
| Médio | 1.121 | 125 |
| Difícil | 498 | 55 |
| Impossível | 250 | 28 |
| Total | 2.491 | 277 |

As proporções são arredondadas para a base local. A dificuldade é editorial ou heurística, não uma calibração por acertos humanos. O sistema adaptativo da V10 permanece como estava.

## Atualizar no GitHub/Render

**Opção A — base local, sem mudar o deploy:** envie `questions.json` e `lists.json` para a raiz do repositório V10, substituindo os dois arquivos anteriores. Mantenha o Build Command existente e o Start Command `python server.py`. O endereço público permanece o mesmo. A base disponível será de 2.491 perguntas, 277 carreiras e 23 listas.

**Opção B — tentar gerar o banco completo durante o build do Render:**

1. Envie `questions.json`, `lists.json`, `expand_bank.py`, `test_bank.py` e este README para a raiz do mesmo repositório. Não envie o ZIP em vez dos arquivos.
2. Em Render → serviço Cobra da Bola → Settings → Build & Deploy, altere o Build Command para `python expand_bank.py && python expand_bank.py --check --require-full`.
3. Mantenha Start Command `python server.py`.
4. Faça deploy. O script usa apenas a biblioteca padrão do Python, faz download dos CSVs, gera as entradas e confere todas as metas ANTES de substituir os arquivos de dados. Se uma fonte essencial estiver indisponível, se não houver candidatos suficientes ou se a contagem falhar, o build retorna erro, sem fingir que concluiu a expansão. Verifique os logs. A execução real depende da rede, do tamanho dos arquivos e dos limites do build do Render.
5. Somente considere concluído se o log mostrar `IMPORTAÇÃO CONCLUÍDA: 10000 perguntas, 1000 carreiras, 300 listas.` e, em seguida, `Banco válido: 10000 perguntas, 1000 carreiras, 300 listas.`

### Alternativa recomendada para preservar os índices de histórico a longo prazo

Com Python instalado e internet no seu computador, abra o terminal na pasta do projeto e execute:

```
python expand_bank.py --cache-dir .cobra-cache
python expand_bank.py --check --require-full
```

No Windows também pode usar `Gerar-banco-completo.bat`. Após a conclusão, faça upload **dos dois JSON gerados**, para fixar o banco na versão do GitHub e evitar alterações de índices das novas entradas a cada reconstrução futura. Não envie a pasta `.cobra-cache`, os CSVs de origem ou banco SQLite. O Render pode voltar ao Build Command anterior após os JSON completos serem versionados. O script não modifica um banco já completo e validado. Se quiser fornecer os arquivos fonte manualmente, use `python expand_bank.py --data-dir CAMINHO` com subpastas `tm/`, `wc/`, `br/` e `lib/` contendo os CSVs documentados no código (ou nomes prefixados `tm_`, `wc_`, etc.).

### Metas validadas pelo importador

| Nível | Perguntas | Carreiras |
|---|---:|---:|
| Muito fácil | 1.250 | 125 |
| Fácil | 1.250 | 125 |
| Médio | 4.500 | 450 |
| Difícil | 2.000 | 200 |
| Impossível | 1.000 | 100 |
| Total | 10.000 | 1.000 |

As transferências misteriosas, escalações e conexões fazem parte das 10.000 perguntas, não são contadas duas vezes. As 300 listas são um banco separado. Não há garantia de 1.000 perguntas por categoria: a seleção prioriza a variedade e os dados disponíveis. A categoria Geral continua agregando as categorias existentes. A revisão detecta duplicatas textuais normalizadas e evita parte das repetições de fatos de transferências, mas não é auditoria semântica completa. Cada entrada importada contém origem, referência do registro, explicação e data/recorte. Nos registros antigos e editoriais, as referências temáticas ou sugeridas não constituem verificação individual.

## Fontes para importação e atribuição

- dcaribou/transfermarkt-datasets — https://github.com/dcaribou/transfermarkt-datasets (licença do repositório CC0; dados de Transfermarkt; consulte os termos da origem). CSVs de jogadores, clubes, transferências, jogos e aparições. Recorte de eventos até 31/12/2024; atributos de perfil podem refletir a ficha publicada em data posterior. Carreiras importadas são sequências conectadas das transferências registradas; não é seguro afirmar que o primeiro clube exibido seja o primeiro da carreira profissional. O importador evita completar lacunas inventando clubes.
- The Fjelstul World Cup Database v1.2.0, Joshua C. Fjelstul, Ph.D., 2023 — https://github.com/jfjelstul/worldcup — CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/. Dados transformados em perguntas em português, listas de elencos e desafios de titulares; o conteúdo derivado dessa fonte é disponibilizado sob a mesma licença. Copas masculinas de 1930 a 2022; escalações a partir da disponibilidade de registros confiáveis (1970 em diante).
- Adão Duque, Brasileirão Dataset — https://github.com/adaoduque/Brasileirao_Dataset (fonte adicional de resultados). Ricardo Mattos, Brazilian Soccer Data — https://github.com/ricardo-mattoss/Brazilian-Soccer-Data (fonte adicional da Libertadores, atribuição conforme origem). Importação destas tabelas é opcional se não estiverem acessíveis. Consulte as licenças e condições dos dados de origem antes de redistribuição comercial.

## Testes

`python -m unittest test_bank.py test_v10.py` executa 14 testes: nove regressões do jogo, cinco verificações do banco/importador. Os testes de importação utilizam fixtures simuladas explicitamente marcadas, que nunca são incorporadas ao banco do jogo. As metas de contagem foram exercitadas com candidatos simulados, não com os CSVs completos reais. O banco local foi validado com dados reais já presentes no projeto e as novas entradas editoriais. Não houve publicação no seu Render ou teste de download real dos CSVs completos neste ambiente.
