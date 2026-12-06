#!/usr/bin/env python3
"""checar_benchmark.py - o veredito do benchmark mensal da calibragem.

Lê o JSON do `calibrar.py medir` e decide se a nota do gancho ainda separa
vídeo bom de vídeo ruim dentro do mesmo canal:

  - menos de 60 vídeos: SEMENTE, sem veredito. O acervo do pacote
    (acervo-semente.tsv, 12 ganchos: 6 bons dos exemplos e 6 ruins de
    propósito) existe para testar o pipeline, não para medir. Um veredito
    com 12 ganchos seria número inventado.
  - 60 vídeos ou mais e AUC dentro-do-canal abaixo de 0,55: FALHA. A nota
    está perto de cara ou coroa (0,50) e precisa ser recalibrada — ou o
    acervo mudou de nicho.
  - 60 vídeos ou mais e AUC 0,55 ou mais: OK.

Uso (é o que o workflow .github/workflows/calibragem-mensal.yml roda):
  python3 calibrar.py medir --tsv acervo-semente.tsv --saida medir.json
  python3 checar_benchmark.py medir.json
  Sai com código 1 só no caso de FALHA.
"""

import argparse
import json
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MINIMO_VIDEOS = 60
PISO_AUC = 0.55


def veredito(m):
    """(ok, mensagem) a partir do dict do medir."""
    videos = m.get("videos") or 0
    auc = m.get("auc_dentro_do_canal")
    if videos < MINIMO_VIDEOS:
        return True, (f"SEMENTE — sem veredito: só {videos} vídeo(s) medido(s), e o veredito "
                      f"exige {MINIMO_VIDEOS}. O acervo é teste do pipeline, não medição.")
    if auc is None:
        return True, ("sem AUC dentro-do-canal (poucos vídeos por canal para calcular) — sem veredito.")
    if auc < PISO_AUC:
        return False, (f"FALHA — AUC dentro-do-canal {str(auc).replace('.', ',')} < 0,55: a nota não separa vídeo "
                       "bom de vídeo ruim neste acervo. Recalibre o nicho (calibrar.py nicho "
                       "<nicho>) ou confira se o acervo mudou de assunto.")
    return True, f"OK — AUC dentro-do-canal {auc} em {videos} vídeos."


def main():
    ap = argparse.ArgumentParser(description="Veredito do benchmark mensal da calibragem.")
    ap.add_argument("arquivo", help="o JSON do calibrar.py medir --saida")
    a = ap.parse_args()
    try:
        with open(a.arquivo, encoding="utf-8") as fh:
            m = json.load(fh)
    except (OSError, ValueError) as e:
        ap.error(f"não li {a.arquivo}: {e}")
    ok, msg = veredito(m)
    print(msg)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
