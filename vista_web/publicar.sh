#!/usr/bin/env bash
# Sube el juego ya armado a un repositorio de GitHub Pages. Lo que se sube queda PÚBLICO.
# Uso (Git Bash): bash vista_web/armar.sh && bash vista_web/publicar.sh <url del repositorio>
set -euo pipefail
destino=${1:?Falta la url del repositorio}
cd "$(dirname "$0")/build/app/build/web"
test -f main.dart.js
cp ../../../../../CREDITOS.md .
touch .nojekyll
# Historial nuevo cada vez: el repositorio solo guarda la última versión.
rm -rf .git
git init -q -b main
git config core.autocrlf false
# Correo anónimo: el historial de un repositorio público lo puede leer cualquiera.
git config user.name Carlos2190
git config user.email 147666667+Carlos2190@users.noreply.github.com
git add -A
git commit -q -m "Gran Carrera"
git push -q --force "$destino" main
rm -rf .git
