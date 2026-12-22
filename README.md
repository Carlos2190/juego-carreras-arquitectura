# Fórmula Uno: tiempos de vuelta, offline-first

**[Ver la presentación de la arquitectura](https://carlos2190.github.io/juego-carreras-arquitectura/arquitectura.html)** · **[Jugar en el navegador](https://carlos2190.github.io/gran-carrera/)** (sin servidor: guarda las vueltas en tu dispositivo, pero no las sincroniza)

API en Rust con arquitectura de 3 capas (`backend/`) y app Flutter que registra vueltas sin conexión y las sincroniza después (`mobile/`).

```text
juego-carreras-arquitectura/
├── arquitectura.html       presentación de la arquitectura
├── docker-compose.yml      API y PostgreSQL
├── backend/
│   ├── migrations/         tablas y catálogo
│   └── src/
│       ├── presentation/   HTTP y JSON
│       ├── business/       reglas y contrato del repositorio
│       └── persistence/    PostgreSQL
├── mobile/
│   ├── assets/models/      los carros en 3D (car.glb es el Camaro), con sus imágenes de respaldo
│   ├── assets/race/        autos y escenario de la carrera
│   └── lib/
│       ├── ui/             pantallas, pista y controles (ui/race)
│       ├── logic/          física de la carrera, clasificación y sincronización
│       └── data/           SQLite y HTTP
├── vista_web/              versión para navegador (cómo armarla: CONTINUAR.md)
├── modelo_3d/              scripts de Blender que crean los modelos e imágenes
└── video_4k/, video_carrera_4k/   videos en 4K y sus scripts
```

## Arrancar

```powershell
docker compose up --build
```

La API queda en `http://localhost:8080`. Si ese puerto está ocupado, usa otro:

```powershell
$env:API_PORT = "8081"; docker compose up --build
```

`docker compose down` la detiene; con `-v` también borra los datos.

## Probar

No necesitan PostgreSQL:

```powershell
cargo test
```

```powershell
cargo clippy --all-targets -- -D warnings
```

```powershell
cd mobile; flutter analyze; flutter test
```

## Usar la app

Necesita Flutter y el SDK de Android (o Xcode en una Mac). Desde `mobile/`:

```powershell
flutter run --dart-define=API_URL=http://10.0.2.2:8080
```

| Dispositivo | `API_URL` |
|---|---|
| Emulador de Android (por defecto) | `http://10.0.2.2:8080` |
| Simulador de iOS | `http://localhost:8080` |
| Teléfono físico | `http://IP-DE-TU-PC:8080`, en la misma red Wi-Fi |

Si usaste otro `API_PORT`, cambia también el puerto aquí. En Android, HTTP sin cifrar solo se permite en la versión de desarrollo; la final necesita HTTPS.

1. Elige carro y circuito con las tarjetas, y pulsa **Iniciar / Registrar vuelta**. Tras la cuenta regresiva **manejas tú**: botones en pantalla para girar, frenar y acelerar (dos dedos a la vez), o flechas / WASD con teclado. La **X** abandona sin guardar.
2. La vuelta se guarda en el teléfono y aparece como provisional, aun en modo avión.
3. Con conexión, pulsa **Sincronizar** para enviarla y descargar la clasificación oficial.

El botón del cubo abre el carro elegido en 3D. Todas las imágenes de la carrera salen de Blender: `blender -b --factory-startup --python modelo_3d/autos.py` (carros), `modelo_3d/preparar.py` (aligera los modelos descargados) y `modelo_3d/escenario.py` (cielos, suelo, árboles y edificios); `modelo_3d/monoplaza.py` modela el monoplaza.

## Endpoints

Ejemplos para Git Bash:

```bash
curl -i localhost:8080/laps -H 'content-type: application/json' -d '{"id":"7b0c1c1e-3f0a-4d52-9a55-0d6b1f2f0001","driver_id":"drv-01","track_id":"trk-costa","lap_ms":71234,"recorded_at":"2026-01-01T12:00:00Z"}'

curl localhost:8080/sync/batch -H 'content-type: application/json' -d '{"laps":[{"id":"7b0c1c1e-3f0a-4d52-9a55-0d6b1f2f0002","driver_id":"drv-02","track_id":"trk-costa","lap_ms":70500,"recorded_at":"2026-01-01T12:05:00Z"}]}'

curl 'localhost:8080/leaderboard?track_id=trk-costa'
curl 'localhost:8080/leaderboard?track_id=trk-costa&updated_after=2026-01-01T12:00:00Z'
```

Circuitos: `trk-costa`, `trk-sierra`, `trk-ciudad`. Pilotos: `drv-01` a `drv-12`.

## Arquitectura

La explicación completa, con diagramas y decisiones, está en [la presentación](https://carlos2190.github.io/juego-carreras-arquitectura/arquitectura.html) (`arquitectura.html`, también se abre con doble clic).

```text
HTTP → presentation → business ← persistence → PostgreSQL
```

| Capa | Qué hace | Qué no conoce |
|---|---|---|
| `presentation/` | Traduce JSON y códigos HTTP | Reglas y SQL |
| `business/` | Reglas, clasificación y puntos; define `RaceRepository` | HTTP y SQL |
| `persistence/` | Implementa `RaceRepository` con PostgreSQL | Reglas y HTTP |

`main.rs` solo conecta las capas. Como `business` define el contrato, las pruebas usan un repositorio en memoria.

En la app, la interfaz siempre lee de SQLite, nunca de la red:

```text
ui → logic → data (SQLite y HTTP)
```

## Decisiones no definidas en el enunciado

- El cuerpo de `/sync/batch` es `{ "laps": [...] }`. Un lote vacío o de más de 500 responde `422`.
- Una vuelta mal formada dentro de un lote se rechaza con `invalid_format`, sin afectar al resto.
- Si falla la base de datos, el lote responde `500` y el móvil lo reintenta; el `id` evita duplicados.
- Un circuito inexistente en `/leaderboard` responde `422`; si falta `track_id`, `400`.
- `recorded_at` se guarda con precisión de microsegundos, la de PostgreSQL.
- La app recalcula posiciones y puntos al mezclar vueltas locales; es provisional y manda el servidor.
- Una vuelta enviada sigue como provisional hasta descargar la clasificación que la incluye.
- La app muestra además las 20 últimas vueltas del teléfono, con el motivo si fueron rechazadas.
- El auto es un Camaro y no un monoplaza, por decisión del equipo. Ver `CREDITOS.md`.
- El selector de piloto del enunciado va unido al de carro: cada carro tiene su piloto fijo (`lib/logic/car.dart`). El catálogo de 12 pilotos sigue completo en el servidor y en la app.
- Los carros cambian de aspecto, no de manejo, para que los tiempos sean comparables.
- El enunciado deja los controles de conducción fuera de alcance; se agregaron como extra. El tiempo registrado es el que logra el jugador, con el cronómetro acelerado 2,2 veces: unos 32 s reales marcan cerca de 1:11.
