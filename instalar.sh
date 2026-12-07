#!/bin/sh
# Instala o youtube-agent-skill-br no Mac ou no Linux: yt-dlp, Pillow e o comando "yt".
set -e
cd "$(dirname "$0")"
echo "Instalando o youtube-agent-skill-br..."
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 não encontrado. Instale em https://www.python.org/downloads/ e rode de novo."
  exit 1
fi
python3 -m pip install --user --upgrade yt-dlp pillow 2>/dev/null \
  || python3 -m pip install --user --upgrade --break-system-packages yt-dlp pillow
chmod +x yt yt.py
mkdir -p "$HOME/.local/bin"
ln -sf "$(pwd)/yt" "$HOME/.local/bin/yt"
case ":$PATH:" in
  *":$HOME/.local/bin:"*) echo "Comando yt instalado." ;;
  *) echo "Comando yt instalado em ~/.local/bin. Para usar de qualquer pasta, ponha no ~/.zshrc ou ~/.bashrc:"
     echo '  export PATH="$HOME/.local/bin:$PATH"' ;;
esac
python3 verificar.py || true
