#!/usr/bin/env bash
# Arma la versión para navegador: la app de mobile/ más los pocos archivos que cambian en la web.
# Uso (Git Bash): bash vista_web/armar.sh && python vista_web/servir.py
set -euo pipefail
cd "$(dirname "$0")"
app=build/app
mkdir -p "$app"
rm -rf "$app/lib" "$app/assets" "$app/web"
cp -r ../mobile/lib ../mobile/assets ../mobile/pubspec.yaml ../mobile/pubspec.lock "$app/"
cd "$app"
flutter create --platforms web --project-name mobile . > /dev/null
cp -r ../../lib ../../web .
sed -i 's/"portrait-primary"/"landscape"/; s/"mobile"/"Gran Carrera"/' web/manifest.json
flutter pub add sqflite_common_ffi_web
flutter build web --no-web-resources-cdn --no-wasm-dry-run
cd build/web
# Ruta relativa: sirve igual en la raíz o dentro de una carpeta (como en un enlace público).
sed -i 's#<base href="/">#<base href="./">#' index.html
# Motores que esta versión no usa.
rm -rf canvaskit/skwasm* canvaskit/wimp* canvaskit/webparagraph
find canvaskit -name '*.symbols' -delete
