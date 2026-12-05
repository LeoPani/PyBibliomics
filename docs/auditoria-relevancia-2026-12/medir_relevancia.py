"""Auditoria de relevância das buscas do Blicsa: fase 1, diagnóstico.

Roda as strings reais dos projetos em 5 níveis de "foco" no OpenAlex e grava:

* contagens.csv  quantos trabalhos cada nível encontra
* amostra.csv    artigos sorteados, com título, resumo, palavras-chave e em quais
                 níveis cada um continua aparecendo (pertencimento exato, consultado
                 na API com o filtro de IDs)
* medicao.log    o que aconteceu, inclusive erros

Não importa nada do app e não altera nenhum arquivo dele. Só biblioteca padrão.

Níveis:
  1 abrangente  default.search                    (o que o Blicsa usa hoje)
  2 amplo       title_abstract_keywords.search    (sem texto completo)
  3 equilibrado title_and_abstract.search
  4 focado      title_and_abstract.search.exact   (sem stemming; cai para .no_stem)
  5 rigoroso    title.search
"""

from __future__ import annotations

import csv
import json
import os
import random
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

MAILTO = "blicsa-auditoria@example.org"
API = "https://api.openalex.org/works"
SEED = 42
TOPO = 1000          # o que o usuário baixa com o limite padrão
N_DO_TOPO = 35       # sorteados entre os 1000 primeiros por relevância
N_DA_CAUDA = 15      # sorteados no conjunto inteiro do nível 1

QUERIES = {
    "PatentBERT": '("patent classification" OR "patent retrieval" OR "patent text mining") '
                  'AND ("BERT" OR "transformer" OR "pretrained language model")',
    "DSR e PI": '("design science research") AND ("technology transfer" OR '
                '"intellectual property management" OR "innovation management")',
    "Grace Period": '"patent" AND "grace period" AND ("disclosure" OR "novelty")',
    "IA Prior Art": '("artificial intelligence" OR "large language model") AND "prior art" '
                    'AND "patent"',
}

NIVEIS = [
    (1, "abrangente", ["default.search"]),
    (2, "amplo", ["title_abstract_keywords.search"]),
    (3, "equilibrado", ["title_and_abstract.search"]),
    (4, "focado", ["title_and_abstract.search.exact", "title_and_abstract.search.no_stem"]),
    (5, "rigoroso", ["title.search", "display_name.search"]),
]

CAMPOS = ("id,doi,title,publication_year,type,language,keywords,abstract_inverted_index,"
          "has_fulltext,relevance_score,cited_by_count,primary_location")

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "resultados")
_log_fh = None


def log(msg: str) -> None:
    linha = f"{time.strftime('%H:%M:%S')}  {msg}"
    print(linha, flush=True)
    if _log_fh:
        _log_fh.write(linha + "\n")
        _log_fh.flush()


def _contexto_ssl():
    try:
        import certifi  # noqa: F401
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


_SSL = None


def buscar(params: dict) -> dict:
    """GET no /works com até 4 tentativas. Erro 4xx sobe na hora (é erro de sintaxe)."""
    global _SSL
    if _SSL is None:
        _SSL = _contexto_ssl()
    params = dict(params, mailto=MAILTO)
    url = f"{API}?{urllib.parse.urlencode(params)}"
    ultimo = None
    for tentativa in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": f"Blicsa-auditoria (mailto:{MAILTO})"})
            with urllib.request.urlopen(req, timeout=60, context=_SSL) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            corpo = e.read().decode("utf-8", "replace")[:300]
            if 400 <= e.code < 500 and e.code != 429:
                raise RuntimeError(f"HTTP {e.code}: {corpo}") from None
            ultimo = f"HTTP {e.code}: {corpo}"
        except Exception as e:  # rede
            ultimo = repr(e)
        time.sleep(2 ** tentativa)
    raise RuntimeError(f"falhou após 4 tentativas: {ultimo}")


def resumo(inv) -> str:
    if not inv:
        return ""
    pos = {}
    for palavra, idxs in inv.items():
        for i in idxs:
            pos[i] = palavra
    return " ".join(pos[i] for i in sorted(pos))


def escolher_campo(nivel_campos, q):
    """Primeiro nome de filtro que a API aceita para este nível."""
    erros = []
    for campo in nivel_campos:
        try:
            d = buscar({"filter": f"{campo}:{q}", "per_page": 1, "select": "id"})
            return campo, int(d["meta"]["count"]), None
        except RuntimeError as e:
            erros.append(f"{campo}: {e}")
    return None, None, " | ".join(erros)


def ids_do_topo(campo, q, n):
    ids, pagina = [], 1
    while len(ids) < n:
        d = buscar({"filter": f"{campo}:{q}", "per_page": 200, "page": pagina,
                    "select": "id"})
        lote = [w["id"] for w in d.get("results", [])]
        if not lote:
            break
        ids.extend(lote)
        pagina += 1
        time.sleep(0.15)
    return ids[:n]


def detalhes(ids, campo_busca=None, q=None):
    """Registros completos dos IDs (com relevance_score quando há busca no filtro)."""
    out = {}
    for i in range(0, len(ids), 50):
        bloco = [x.rsplit("/", 1)[-1] for x in ids[i:i + 50]]
        flt = f"openalex:{'|'.join(bloco)}"
        if campo_busca:
            flt = f"{campo_busca}:{q},{flt}"
        d = buscar({"filter": flt, "per_page": 50, "select": CAMPOS})
        for w in d.get("results", []):
            out[w["id"]] = w
        time.sleep(0.15)
    return out


def main() -> int:
    global _log_fh
    os.makedirs(SAIDA, exist_ok=True)
    _log_fh = open(os.path.join(SAIDA, "medicao.log"), "w", encoding="utf-8")
    log("Auditoria de relevância, fase 1. Não altera nada no Blicsa.")
    rng = random.Random(SEED)
    contagens, amostra = [], []

    for nome, q in QUERIES.items():
        log(f"== {nome}: {q}")
        campos = {}
        for num, rotulo, opcoes in NIVEIS:
            campo, n, erro = escolher_campo(opcoes, q)
            campos[num] = campo
            contagens.append({"projeto": nome, "nivel": num, "rotulo": rotulo,
                              "filtro": campo or "", "encontrados": "" if n is None else n,
                              "erro": erro or ""})
            log(f"   nível {num} {rotulo:<11} {campo or '(recusado)':<36} {n if n is not None else erro}")
            time.sleep(0.15)

        c1 = campos[1]
        if not c1:
            log("   nível 1 falhou; pulando amostra deste projeto")
            continue
        topo = ids_do_topo(c1, q, TOPO)
        do_topo = rng.sample(topo, min(N_DO_TOPO, len(topo)))
        try:
            d = buscar({"filter": f"{c1}:{q}", "sample": N_DA_CAUDA + 10, "seed": SEED,
                        "per_page": N_DA_CAUDA + 10, "select": "id"})
            cauda = [w["id"] for w in d.get("results", []) if w["id"] not in set(do_topo)]
        except RuntimeError as e:
            log(f"   sorteio da cauda falhou: {e}")
            cauda = []
        cauda = cauda[:N_DA_CAUDA]
        origem = {i: "topo1000" for i in do_topo}
        origem.update({i: "conjunto_inteiro" for i in cauda})
        posicao = {i: k + 1 for k, i in enumerate(topo)}
        sorteados = list(origem)
        log(f"   amostra: {len(do_topo)} do topo {len(topo)} + {len(cauda)} do conjunto inteiro")

        base = detalhes(sorteados, c1, q)
        pertence = {}
        for num, _, _ in NIVEIS[1:]:
            if campos[num]:
                achados = detalhes(sorteados, campos[num], q)
                pertence[num] = set(achados)
        for wid in sorteados:
            w = base.get(wid)
            if not w:
                continue
            loc = (w.get("primary_location") or {}).get("source") or {}
            linha = {
                "projeto": nome,
                "id": wid.rsplit("/", 1)[-1],
                "origem": origem[wid],
                "posicao_ranking": posicao.get(wid, ""),
                "relevance_score": w.get("relevance_score", ""),
                "ano": w.get("publication_year", ""),
                "tipo": w.get("type", ""),
                "idioma": w.get("language", ""),
                "fonte": loc.get("display_name", ""),
                "tem_texto_completo": w.get("has_fulltext", ""),
                "titulo": (w.get("title") or "").replace("\n", " "),
                "palavras_chave": "; ".join(k.get("display_name", "") for k in w.get("keywords") or []),
                "resumo": resumo(w.get("abstract_inverted_index")).replace("\n", " "),
                "doi": w.get("doi") or "",
            }
            for num, _, _ in NIVEIS[1:]:
                linha[f"no_nivel_{num}"] = (wid in pertence[num]) if num in pertence else ""
            linha["relevante"] = ""      # para rotular: s / n / ?
            linha["motivo"] = ""
            amostra.append(linha)

    with open(os.path.join(SAIDA, "contagens.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(contagens[0]))
        w.writeheader()
        w.writerows(contagens)
    if amostra:
        with open(os.path.join(SAIDA, "amostra.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(amostra[0]))
            w.writeheader()
            w.writerows(amostra)
    log(f"Pronto: {len(contagens)} contagens, {len(amostra)} artigos na amostra.")
    log(f"Arquivos em {SAIDA}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        log(f"ERRO: {e!r}")
        sys.exit(1)
