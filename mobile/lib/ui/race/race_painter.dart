import 'dart:math';
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:material_ui/material_ui.dart';

import '../../logic/car.dart';
import '../../logic/circuit.dart';
import '../../logic/race_sim.dart';
import 'scenery.dart';

typedef Sprites = Map<String, ui.Image>;

const _rivals = ['rival_red.png', 'rival_blue.png', 'rival_yellow.png'];

/// Imágenes que necesita una carrera: solo las de su circuito y su auto.
List<String> spritesFor(Scenery scenery, Car car) => [
  for (var i = 0; i < 3; i++) '${car.model}_$i.png',
  ..._rivals,
  '${stand.image}.png',
  for (final p in scenery.props) '${p.image}.png',
  'asphalt.jpg',
  '${scenery.ground}.jpg',
  '${scenery.sky}.jpg',
];

/// Junta cuadriláteros para dibujarlos todos de una vez.
class _Quads {
  final _points = <double>[], _uvs = <double>[];
  final _colors = <int>[];

  void add(List<double> points, List<Color> colors, [List<double>? uvs]) {
    // Esquinas a, b, c, d en orden: triángulos a-b-c y a-c-d.
    for (final i in const [0, 1, 2, 0, 2, 3]) {
      _points.addAll([points[i * 2], points[i * 2 + 1]]);
      _colors.add(colors[i].toARGB32());
      if (uvs != null) _uvs.addAll([uvs[i * 2], uvs[i * 2 + 1]]);
    }
  }

  void draw(Canvas canvas, [ui.Image? texture]) {
    if (_points.isEmpty) return;
    final vertices = ui.Vertices.raw(
      ui.VertexMode.triangles,
      Float32List.fromList(_points),
      colors: Int32List.fromList(_colors),
      textureCoordinates: texture == null ? null : Float32List.fromList(_uvs),
    );
    final paint = Paint();
    if (texture != null) {
      paint.shader = ui.ImageShader(
        texture,
        TileMode.repeated,
        TileMode.repeated,
        Matrix4.identity().storage,
        filterQuality: FilterQuality.medium,
      );
    }
    canvas.drawVertices(
      vertices,
      texture == null ? BlendMode.dst : BlendMode.modulate,
      paint,
    );
    vertices.dispose();
  }
}

/// Pista en perspectiva, al estilo de los juegos de carreras clásicos: la pista son
/// tramos planos con textura que se proyectan, y los objetos son imágenes a escala.
class RacePainter extends CustomPainter {
  RacePainter(this.sprites, this.scenery, this.sim, this.car, Listenable frame)
    : super(repaint: frame);

  final Sprites sprites;
  final Scenery scenery;
  final RaceSim sim;
  final Car car;

  /// Rumbo acumulado en cada tramo, para deslizar el fondo.
  late final List<double> _heading = () {
    var total = 0.0;
    return [
      for (var i = 0; i <= Circuit.length + _visible; i++)
        total += sim.circuit.curveAt(i),
    ];
  }();

  static const _segment = Circuit.segmentLength;
  static const _halfRoad = 1500.0;
  static const _camHeight = 1000.0;
  static const _depth = 0.84;
  static const _carZ = _camHeight * _depth;
  static const _near = 350.0;
  static const _visible = 150;
  static const _finish = Circuit.finishSegment;

  /// Unidades de pista que cubre una repetición de la textura del suelo.
  static const _tile = 2600.0;

  double _fog(num n) => pow(n / _visible, 1.8) * 0.92;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.clipRect(Offset.zero & size);
    final curveAt = sim.circuit.curveAt;
    final position = sim.position;
    final base = position ~/ _segment;
    final offset = position - base * _segment;
    final horizon = size.height * 0.42;
    // El límite evita que el auto se salga por abajo en pantallas anchas.
    final unit = min(
      max(size.width, size.height * 0.8) / 2,
      size.height * 0.47,
    );
    final camX = sim.x * _halfRoad * 0.88;
    final camY = scenery.heightAt((position + _carZ) / _segment) + _camHeight;

    canvas.drawColor(scenery.haze, BlendMode.src);
    _drawSky(canvas, size, horizon, base + offset / _segment);

    // Proyección de cada borde de tramo.
    const count = _visible + 1;
    final xs = Float64List(count), ys = Float64List(count);
    final zs = Float64List(count), scales = Float64List(count);
    final clips = Float64List(count)..fillRange(0, count, size.height);
    var bend = -curveAt(base) * offset / _segment;
    var shift = 0.0;
    for (var n = 0; n < count; n++) {
      final z = zs[n] = max(n * _segment - offset, _near);
      final scale = scales[n] = _depth / z * unit;
      xs[n] = size.width / 2 + (shift - camX) * scale;
      ys[n] = horizon - (scenery.heightAt(base + n) - camY) * scale;
      shift += bend;
      bend += curveAt(base + n);
    }
    _drawGround(canvas, size, base, xs, ys, zs, scales, clips);

    // De lejos a cerca, para que lo cercano tape a lo lejano.
    for (var n = _visible - 1; n >= 1; n--) {
      final segment = (base + n) % Circuit.length;
      _drawProps(canvas, size, segment, n, xs[n], ys[n], scales[n], clips[n]);
      if (segment == _finish) _drawGantry(canvas, xs[n], ys[n], scales[n]);
    }
    if (scenery.rail) _drawRails(canvas, base, xs, ys, scales, clips);
    for (var n = _visible - 1; n >= 1; n--) {
      for (final r in sim.rivals) {
        final z = _carZ + r.position - position + offset;
        if (z ~/ _segment != n || z < _carZ + offset) continue;
        final t = z / _segment - n;
        final scale = _depth / (z - offset) * unit;
        final x = ui.lerpDouble(xs[n], xs[n + 1], t)!;
        final y = ui.lerpDouble(ys[n], ys[n + 1], t)!;
        _drawCar(
          canvas,
          '${r.image}.png',
          x + r.x * _halfRoad * scale,
          y,
          scale,
          clip: clips[n],
          fog: _fog(n),
        );
      }
    }

    _drawPlayer(canvas, size, horizon, unit, camX);
    // Rivales ya rebasados que aún se ven al costado.
    for (final r in sim.rivals) {
      final z = _carZ + r.position - position;
      if (z >= _carZ || z < _near) continue;
      final scale = _depth / z * unit;
      final x = size.width / 2 + (r.x * _halfRoad - camX) * scale;
      _drawCar(
        canvas,
        '${r.image}.png',
        x,
        horizon + _camHeight * scale,
        scale,
      );
    }
    _drawSpeedLines(canvas, size, horizon);
    // Esquinas algo más oscuras, como en una cámara.
    canvas.drawRect(
      Offset.zero & size,
      Paint()
        ..shader = ui.Gradient.radial(
          size.center(Offset.zero),
          size.longestSide * 0.62,
          const [Color(0x00000000), Color(0x00000000), Color(0x66000000)],
          const [0, 0.6, 1],
        ),
    );
  }

  void _drawSky(Canvas canvas, Size size, double horizon, double at) {
    final image = sprites['${scenery.sky}.jpg']!;
    final height = horizon / (1 - scenery.horizon);
    final k = height / image.height;
    // El fondo se desliza al tomar las curvas. El espejo evita que se acabe.
    final i = at.floor();
    final slide =
        ui.lerpDouble(_heading[i], _heading[i + 1], at - i)! * height / 260;
    final matrix = Matrix4.translationValues(
      size.width / 2 - image.width * k / 2 - slide,
      0,
      0,
    )..scaleByDouble(k, k, 1, 1);
    canvas.drawRect(
      Rect.fromLTWH(0, 0, size.width, height),
      Paint()
        ..shader = ui.ImageShader(
          image,
          TileMode.mirror,
          TileMode.clamp,
          matrix.storage,
          filterQuality: FilterQuality.medium,
        ),
    );
  }

  void _drawGround(
    Canvas canvas,
    Size size,
    int base,
    List<double> xs,
    List<double> ys,
    List<double> zs,
    List<double> scales,
    List<double> clips,
  ) {
    final ground = _Quads(), road = _Quads(), marks = _Quads(), fog = _Quads();
    final groundSize = sprites['${scenery.ground}.jpg']!.width / _tile;
    final roadSize = sprites['asphalt.jpg']!.width / (2 * _halfRoad);
    // Se quitan vueltas enteras de textura para no perder precisión.
    final groundStart = sim.position % _tile;
    final roadStart = sim.position % (2 * _halfRoad);
    var clip = size.height;
    for (var n = 0; n < _visible; n++) {
      clips[n] = clip;
      var y1 = ys[n], x1 = xs[n], z1 = zs[n], s1 = scales[n];
      final y2 = ys[n + 1], x2 = xs[n + 1], z2 = zs[n + 1], s2 = scales[n + 1];
      if (y2 >= y1 || y2 >= clip) continue;
      if (y1 > clip) {
        // Una loma tapa la parte de abajo del tramo.
        final t = (y1 - clip) / (y1 - y2);
        x1 += (x2 - x1) * t;
        s1 += (s2 - s1) * t;
        z1 = z1 * z2 / (z2 + (z1 - z2) * t);
        y1 = clip;
      }
      clip = y2;
      final segment = (base + n) % Circuit.length;
      final stripe = segment ~/ 3 % 2 == 0;
      // Las subidas reciben más luz que las bajadas.
      final slope =
          (scenery.heightAt(base + n + 1) - scenery.heightAt(base + n)) /
          _segment;
      final light = (0.93 + slope * 0.35 + (stripe ? 0.025 : 0)).clamp(
        0.6,
        1.0,
      );
      final tone = Color.from(alpha: 1, red: light, green: light, blue: light);
      final tones = [tone, tone, tone, tone];

      const columns = 6;
      // Más columnas en pantallas anchas, para que la textura no se deforme.
      final wide = max(columns, (size.width / 90).ceil());
      for (var i = 0; i < wide; i++) {
        final a = size.width * i / wide, b = size.width * (i + 1) / wide;
        final v1 = (groundStart + z1) * groundSize;
        final v2 = (groundStart + z2) * groundSize;
        ground.add(
          [a, y1, a, y2, b, y2, b, y1],
          tones,
          [
            (a - x1) / s1 * groundSize, v1, (a - x2) / s2 * groundSize, v2, //
            (b - x2) / s2 * groundSize, v2, (b - x1) / s1 * groundSize, v1,
          ],
        );
      }
      final w1 = _halfRoad * s1, w2 = _halfRoad * s2;
      List<double> strip(double a, double b) => [
        x1 + w1 * a, y1, x2 + w2 * a, y2, x2 + w2 * b, y2, x1 + w1 * b, y1, //
      ];
      for (var i = 0; i < columns; i++) {
        final a = -1 + 2 * i / columns, b = -1 + 2 * (i + 1) / columns;
        final ua = (a + 1) * _halfRoad * roadSize;
        final ub = (b + 1) * _halfRoad * roadSize;
        final v1 = (roadStart + z1) * roadSize;
        final v2 = (roadStart + z2) * roadSize;
        road.add(strip(a, b), tones, [ua, v1, ua, v2, ub, v2, ub, v1]);
      }

      void mark(double a, double b, Color outer, [Color? inner]) {
        final c = [outer, outer, inner ?? outer, inner ?? outer];
        marks.add(strip(a, b), [
          for (final x in c)
            x.withValues(
              red: x.r * light,
              green: x.g * light,
              blue: x.b * light,
            ),
        ]);
      }

      const clear = Color(0x00000000), dirt = Color(0x73000000);
      mark(-1.3, -1.13, clear, dirt);
      mark(1.13, 1.3, dirt, clear);
      // Pianos con volumen: el lado de afuera queda en sombra.
      final (high, low) = stripe
          ? (const Color(0xFFD8231F), const Color(0xFF8E1211))
          : (const Color(0xFFF4F1EA), const Color(0xFFA9A6A0));
      mark(-1.14, -1, low, high);
      mark(1, 1.14, high, low);
      if (segment == _finish || segment == _finish + 1) {
        for (var i = 0; i < 12; i++) {
          mark(
            -1 + i / 6,
            -1 + (i + 1) / 6,
            (i + segment).isEven
                ? const Color(0xFFF2F2F2)
                : const Color(0xFF141414),
          );
        }
      } else {
        const line = Color(0xD9F5F3EA);
        mark(-0.965, -0.935, line);
        mark(0.935, 0.965, line);
        if (stripe) {
          mark(-0.345, -0.322, line);
          mark(0.322, 0.345, line);
        }
      }
      final f1 = scenery.haze.withValues(alpha: _fog(n));
      final f2 = scenery.haze.withValues(alpha: _fog(n + 1));
      fog.add([0, y1, 0, y2, size.width, y2, size.width, y1], [f1, f2, f2, f1]);
    }
    ground.draw(canvas, sprites['${scenery.ground}.jpg']);
    road.draw(canvas, sprites['asphalt.jpg']);
    marks.draw(canvas);
    fog.draw(canvas);
  }

  void _drawRails(
    Canvas canvas,
    int base,
    List<double> xs,
    List<double> ys,
    List<double> scales,
    List<double> clips,
  ) {
    final rails = _Quads();
    for (var n = _visible - 1; n >= 0; n--) {
      final segment = (base + n) % Circuit.length;
      final clip = clips[n];
      Color shade(int c) => Color.lerp(
        scenery.night
            ? Color.lerp(Color(c), const Color(0xFF1A1C3A), 0.5)
            : Color(c),
        scenery.haze,
        _fog(n),
      )!;
      for (final side in [-1, 1]) {
        final a = xs[n] + side * 1.32 * _halfRoad * scales[n];
        final b = xs[n + 1] + side * 1.32 * _halfRoad * scales[n + 1];
        void band(double low, double high, Color bottom, Color top) {
          rails.add(
            [
              a, min(ys[n] - low * scales[n], clip), //
              b, min(ys[n + 1] - low * scales[n + 1], clip),
              b, min(ys[n + 1] - high * scales[n + 1], clip),
              a, min(ys[n] - high * scales[n], clip),
            ],
            [bottom, bottom, top, top],
          );
        }

        if (segment % 4 == 0) {
          final w = 28 * scales[n], post = shade(0xFF5C6068);
          rails.add(
            [
              a - w, min(ys[n], clip), a + w, min(ys[n], clip), //
              a + w, min(ys[n] - 290 * scales[n], clip),
              a - w, min(ys[n] - 290 * scales[n], clip),
            ],
            [post, post, post, post],
          );
        }
        band(140, 205, shade(0xFF6E737C), shade(0xFFC9CED6));
        band(205, 235, shade(0xFF565A62), shade(0xFF7B8089));
        band(235, 300, shade(0xFF8D929B), shade(0xFFECEFF4));
      }
    }
    rails.draw(canvas);
  }

  void _drawProps(
    Canvas canvas,
    Size size,
    int segment,
    int n,
    double x,
    double y,
    double scale,
    double clip,
  ) {
    // Recta de meta con tribunas; el resto, según el circuito.
    final start = segment < 60 || segment > Circuit.length - 50;
    for (final prop in start ? const [stand] : scenery.props) {
      if ((segment + prop.offset) % prop.every != 0) continue;
      for (final side in [-1, 1]) {
        // Mezcla fija por tramo: parece al azar, pero no cambia entre cuadros.
        final mix = (segment * 7919 + side * 104729 + prop.offset * 31) % 97;
        final size1 = prop.spread == 0 ? 1.0 : 0.8 + mix % 13 / 30;
        final width = prop.width * size1 * scale;
        final center =
            x +
            side *
                (_halfRoad * (prop.gap + mix / 97 * prop.spread) * scale +
                    width / 2);
        if (center + width / 2 < 0 || center - width / 2 > size.width) continue;
        _drawImage(
          canvas,
          '${prop.image}.png',
          center,
          y,
          width,
          clip,
          margin: prop.margin,
          flip: prop.spread > 0 && prop.spread != 1.2 ? mix.isEven : side > 0,
          fog: _fog(n),
          // Los objetos de la ciudad ya se crearon de noche.
          night: start && scenery.night,
        );
      }
    }
  }

  void _drawImage(
    Canvas canvas,
    String name,
    double x,
    double ground,
    double width,
    double clip, {
    double margin = 0,
    bool flip = false,
    double fog = 0,
    bool night = false,
  }) {
    final image = sprites[name]!;
    final height = width * image.height / image.width;
    final bottom = ground + height * margin;
    if (width < 2 || bottom - height > clip) return;
    final paint = Paint()..filterQuality = FilterQuality.medium;
    final air = scenery.haze.withValues(alpha: fog);
    final tint = night ? Color.alphaBlend(air, const Color(0x75080A24)) : air;
    if (tint.a > 0.01) {
      paint.colorFilter = ColorFilter.mode(tint, BlendMode.srcATop);
    }
    canvas.save();
    // Una loma más cercana tapa la parte de abajo.
    if (bottom > clip && ground > clip) {
      canvas.clipRect(Rect.fromLTRB(-1e5, -1e5, 1e5, clip));
    }
    canvas.translate(x, bottom);
    if (flip) canvas.scale(-1, 1);
    canvas.drawImageRect(
      image,
      Offset.zero & Size(image.width.toDouble(), image.height.toDouble()),
      Rect.fromLTWH(-width / 2, -height, width, height),
      paint,
    );
    canvas.restore();
  }

  /// La imagen trae su propia sombra y deja margen alrededor del auto.
  void _drawCar(
    Canvas canvas,
    String name,
    double x,
    double y,
    double scale, {
    bool flip = false,
    double bounce = 0,
    double clip = double.infinity,
    double fog = 0,
  }) => _drawImage(
    canvas,
    name,
    x,
    y + bounce * scale,
    1138 * scale,
    clip,
    margin: 0.117,
    flip: flip,
    fog: fog,
    night: scenery.night,
  );

  void _drawPlayer(
    Canvas canvas,
    Size size,
    double horizon,
    double unit,
    double camX,
  ) {
    const scaleAtCar = _depth / _carZ;
    final scale = scaleAtCar * unit;
    final x = size.width / 2 + (sim.x * _halfRoad - camX) * scale;
    final y = horizon + _camHeight * scale;
    if (scenery.night) {
      // Faros sobre el asfalto.
      final beam = Rect.fromCenter(
        center: Offset(x, y - 420 * scale),
        width: 1500 * scale,
        height: 620 * scale,
      );
      canvas.drawOval(
        beam,
        Paint()
          ..blendMode = BlendMode.plus
          ..shader = const RadialGradient(
            colors: [Color(0x66FFE2AE), Color(0x00FFE2AE)],
          ).createShader(beam),
      );
    }
    final turn = sim.steer.abs();
    _drawCar(
      canvas,
      '${car.model}_${turn > 0.7
          ? 2
          : turn > 0.25
          ? 1
          : 0}.png',
      x,
      y,
      scale,
      flip: sim.steer > 0,
      // El auto vibra con la velocidad, y mucho más fuera de la pista.
      bounce: sin(sim.time * 70) * sim.speed * (sim.offRoad ? 40 : 4),
    );
    if (sim.offRoad && sim.speed > 0.08) _drawDust(canvas, x, y, scale);
  }

  void _drawDust(Canvas canvas, double x, double y, double scale) {
    for (var i = 0; i < 14; i++) {
      // Cada nube nace en una rueda, sube y se desvanece.
      final age = (sim.time * 1.8 + i / 14) % 1;
      final side = i.isEven ? -1 : 1;
      canvas.drawCircle(
        Offset(
          x + side * (270 + 230 * age + i * 9) * scale,
          y - (30 + 260 * age) * scale,
        ),
        (50 + 170 * age) * scale,
        Paint()
          ..color = Color.lerp(
            scenery.haze,
            const Color(0xFF8A7350),
            0.55,
          )!.withValues(alpha: 0.42 * (1 - age))
          ..maskFilter = MaskFilter.blur(BlurStyle.normal, 34 * scale),
      );
    }
  }

  void _drawGantry(Canvas canvas, double x, double y, double scale) {
    final half = _halfRoad * 1.22 * scale;
    final post = 90 * scale;
    final top = y - 2300 * scale;
    final banner = Rect.fromLTRB(
      x - half - post,
      top,
      x + half + post,
      top + 560 * scale,
    );
    final dark = Paint()
      ..shader = ui.Gradient.linear(
        banner.topCenter,
        banner.bottomCenter,
        const [Color(0xFF3A3D48), Color(0xFF101116)],
        null,
        TileMode.mirror,
      );
    canvas
      ..drawRect(Rect.fromLTRB(x - half - post, top, x - half, y), dark)
      ..drawRect(Rect.fromLTRB(x + half, top, x + half + post, y), dark)
      ..drawRect(banner, dark);
    if (banner.height < 6) return;
    final cell = banner.height / 5;
    for (var i = 0; i * cell < banner.width; i++) {
      canvas.drawRect(
        Rect.fromLTWH(
          banner.left + i * cell,
          banner.bottom - cell,
          min(cell, banner.width - i * cell),
          cell,
        ),
        Paint()..color = i.isEven ? Colors.white : Colors.black,
      );
    }
    final text = TextPainter(
      text: TextSpan(
        text: 'GRAN CARRERA',
        style: TextStyle(
          fontSize: banner.height * 0.5,
          fontWeight: FontWeight.w900,
          color: Colors.white,
          letterSpacing: banner.height * 0.06,
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();
    text.paint(
      canvas,
      Offset(
        banner.center.dx - text.width / 2,
        banner.top + banner.height * 0.12,
      ),
    );
    text.dispose();
  }

  void _drawSpeedLines(Canvas canvas, Size size, double horizon) {
    final speed = sim.speed;
    if (speed < 0.7 || sim.finished) return;
    final center = Offset(size.width / 2, horizon);
    final random = Random((sim.time * 30).floor());
    final line = Paint()
      ..color = Colors.white.withValues(alpha: 0.22 * speed)
      ..strokeWidth = 2;
    for (var i = 0; i < 12; i++) {
      final direction = Offset.fromDirection(random.nextDouble() * 2 * pi);
      final from = size.longestSide * (0.42 + random.nextDouble() * 0.15);
      canvas.drawLine(
        center + direction * from,
        center + direction * (from + 90),
        line,
      );
    }
  }

  @override
  bool shouldRepaint(RacePainter old) =>
      old.sprites != sprites || old.sim != sim || old.car != car;
}
