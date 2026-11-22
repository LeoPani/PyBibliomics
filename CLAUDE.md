# Blicsa (PyBibliomics)

App desktop gratuito de análise bibliométrica. Python + CustomTkinter, mapas em Sigma.js v3 dentro de `pywebview`, busca via OpenAlex / Crossref / PubMed. Local-first: sem backend, sem conta, sem nuvem.

## Comandos

- Testes: `venv/bin/pytest -q` (os marcados `live` ficam fora por padrão)
- Testes de rede: `venv/bin/pytest -m live -q`
- Um arquivo: `venv/bin/pytest tests/test_x.py -q`
- Rodar o app: `venv/bin/python main.py`

## Regras invioláveis

1. **Sem regressões.** A suíte existente continua passando; lógica nova ganha teste em `tests/`.
2. **Prova visual.** Mudança em mapa, tela, tema, ícone ou asset só está pronta com PNG renderizado e conferido em `reports/provas/`. Diagnóstico antes da correção: o bug report vem antes do patch.
3. **i18n.** Toda string visível passa por `t()` e existe nos três catálogos de `locales/` (pt_BR, en, fr). Falta de chave quebra o CI.
4. **Design system neoplasticista.** Raio de canto zero, zero sombras, zero gradientes. Cor só de `assets/theme/blicsa.json`. O mockup é lei.
5. **Trilha de contagem.** No pipeline de busca, sempre visível e logado: encontrados N · baixados M (limite) · após deduplicação K.
6. **Local-first.** Sem backend próprio, sem conta, sem nuvem, sem API paga. Scopus e Web of Science só por importação de arquivo.

## Como dividir o trabalho

O modelo caro pensa; os baratos executam. Nesta sessão você é o orquestrador: diagnostica, planeja, decide e revisa o resultado. Delegue o resto.

| Situação | Subagente | Modelo |
| :- | :- | :- |
| Varrer o repositório atrás de onde algo está | `explorador` | haiku |
| Implementar um plano já decidido | `executor` | sonnet |
| Rodar a suíte e resumir as falhas | `testador` | haiku |
| Revisar a mudança contra as regras acima | `revisor` | opus, só leitura |
| Renderizar e conferir qualquer coisa visual | `provador-visual` | sonnet |

Quem revisa nunca é quem escreveu. Toda tarefa não trivial termina com `testador` e `revisor`; as visuais terminam também com `provador-visual`.

Atalhos: `/pipeline <tarefa>` roda o fluxo inteiro, `/verificar` confere o diff atual.

## Fora do escopo sem eu pedir

Commit, push, mexer em versão, release ou CI. Reescrever módulo inteiro quando o pedido era uma correção pontual.

# Compact instructions

Ao compactar, preserve: a tarefa em andamento e seus critérios de aceitação, os arquivos já tocados e o que mudou em cada um, as decisões tomadas e por quê, os achados de revisão ainda abertos, e o último resultado de teste. Descarte a saída bruta de ferramentas, os trechos de código já aplicados e as buscas que não levaram a nada.
