#!/usr/bin/env python3
"""empacotar.py - os 13 ZIPs para o Claude no navegador (claude.ai).

Cada ZIP tem uma pasta com o nome da skill e o SKILL.md dentro, do jeito que
o claude.ai pede (Personalizar > Skills > Enviar uma skill). Eles vão para a
página de versões do GitHub junto com o instalar.bat, para quem usa o Claude
no navegador não precisar compactar nada.

Uso:  python empacotar.py [pasta-de-saída]     (padrão: dist/)
"""
import os
import sys
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(AQUI, "skills")
FORA = {"__pycache__", ".pytest_cache"}


def empacotar(saida):
    os.makedirs(saida, exist_ok=True)
    feitos = []
    for nome in sorted(os.listdir(SKILLS)):
        pasta = os.path.join(SKILLS, nome)
        if not (nome.startswith("yt-") and os.path.isfile(os.path.join(pasta, "SKILL.md"))):
            continue
        destino = os.path.join(saida, nome + ".zip")
        with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
            for raiz, dirs, arquivos in os.walk(pasta):
                dirs[:] = sorted(d for d in dirs if d not in FORA)
                for a in sorted(arquivos):
                    if a.endswith(".pyc"):
                        continue
                    caminho = os.path.join(raiz, a)
                    rel = os.path.relpath(caminho, SKILLS).replace(os.sep, "/")   # yt-roteiro/SKILL.md
                    z.write(caminho, rel)
        feitos.append(destino)
    return feitos


if __name__ == "__main__":
    saida = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "dist")
    for f in empacotar(saida):
        print(f)
