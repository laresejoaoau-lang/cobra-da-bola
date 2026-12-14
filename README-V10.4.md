# Cobra da Bola V10.4 — Correção de respostas de carreira

Atualização sobre a V10.3. Substitua `server.py`, `arena_extra.py` e `arena_v10.py` no mesmo repositório e faça o deploy normalmente. O banco, a interface e os comandos de hospedagem não mudaram.

- Aceita automaticamente o sobrenome do nome principal cadastrado nas fases de carreira, incluindo Maratona, carreira reversa e treinamento.
- Mantém nomes completos, aliases cadastrados, tolerância anterior a erros de digitação, acentos e maiúsculas/minúsculas.
- Preserva sobrenomes compostos (De Bruyne, Van Dijk, Mac Allister); não aceita fragmentos arbitrários nem sufixos isolados como Junior.
- Sobrenomes compartilhados são aceitos quando pertencem ao jogador da rodada. O nome completo explícito de outro jogador não é aceito.
- A regra nova só se aplica às perguntas de trajetória (listas de clubes), não às perguntas de conhecimentos gerais.
- A identificação automática de sobrenomes usa a forma principal cadastrada e regras de nomes compostos; grafias e apelidos especiais podem ser cadastrados como antes.

Testes: `python -m unittest discover -v` (27 testes aprovados localmente, incluindo 7 novos testes de validação de carreiras). Não houve deploy no Render.
