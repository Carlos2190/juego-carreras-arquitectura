# Continuar en otra computadora

## 1. Bajar el proyecto

```powershell
git clone https://github.com/Carlos2190/juego-carreras-arquitectura.git
```

## 2. Programas necesarios

| Programa | Para qué | Versión usada |
|---|---|---|
| Git (con Git Bash) | bajar y subir cambios | cualquiera reciente |
| Docker Desktop | API y base de datos | cualquiera reciente |
| Flutter | la app y el juego web | 3.50.3 |
| Python 3 | servir el juego web | 3.13 |
| Blender | solo para rehacer imágenes o agregar carros | 5.3.1 |
| Rust | solo para cambiar o probar el backend | 1.100.1 |
| Android SDK y Java 21 | solo para la app de Android | SDK 36, NDK 28.2 |

## 3. Abrir el juego

En Git Bash, dentro de la carpeta del proyecto:

```bash
API_PORT=8081 docker compose up -d --build
bash vista_web/armar.sh
python vista_web/servir.py
```

Después de armarlo una vez, basta con doble clic en `jugar.cmd`: enciende el juego y muestra la dirección para el celular.

- En la computadora: http://localhost:8090
- En el iPhone, con el mismo Wi-Fi: `http://IP-DE-LA-PC:8090` (la IP sale con `ipconfig`). Windows bloquea la entrada hasta que se permita el puerto 8090 en el firewall de esa computadora.

Para publicarlo con un enlace (queda público): `bash vista_web/publicar.sh <url del repositorio>`. Ahí se juega y se guardan las vueltas en cada equipo, pero no hay tabla de posiciones compartida porque la API no se publica.

La base de datos empieza vacía: las vueltas guardadas en la otra computadora no viajan con el repo.

## 4. Agregar otro carro

1. Baja el modelo en `.glb` con licencia que permita usarlo y ponlo en la carpeta del proyecto.
2. En `modelo_3d/preparar.py`, agrega su entrada en `CARS` (largo real, cuántas caras conservar, materiales) y ejecútalo:
   `blender -b --factory-startup --python modelo_3d/preparar.py -- nombre`
3. En `modelo_3d/autos.py`, agrega el nombre a `YAW` con el giro que deja el frente hacia -Y, y crea las imágenes:
   `blender -b --factory-startup --python modelo_3d/autos.py -- nombre`
4. En `mobile/lib/logic/car.dart`, agrega el carro con un piloto libre del catálogo y su crédito. Anótalo también en `CREDITOS.md`.
5. En `mobile/`: `flutter analyze` y `flutter test`.

## 5. Video 4K del Camaro

Con Blender 5.3 instalado, abre `video_4k/hacer_video.cmd` con doble clic. Usa la tarjeta gráfica si la encuentra (la línea `MOTOR` lo dice) y deja `video_4k/camaro_4k.mp4`. Si se corta, ábrelo de nuevo: retoma donde quedó.

## Video 4K de la carrera en Japón

Se rehace con doble clic en `video_carrera_4k/hacer_video.cmd` (unas 2 horas con una RTX 5070). Deja `video_carrera_4k/carrera_japon_4k.mp4` y retoma donde quedó si se corta. Necesita Windows con la fuente Yu Gothic.
