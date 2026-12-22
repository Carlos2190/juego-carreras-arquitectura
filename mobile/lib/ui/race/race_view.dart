import 'dart:math';
import 'dart:ui' as ui;

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../logic/race_controller.dart';
import '../../logic/race_sim.dart';
import '../format.dart';
import '../landscape.dart';
import 'race_controls.dart';
import 'race_painter.dart';
import 'scenery.dart';

const _shadow = [Shadow(blurRadius: 6), Shadow(blurRadius: 2)];
const _gameText = TextStyle(
  color: Colors.white,
  fontWeight: FontWeight.w900,
  fontStyle: FontStyle.italic,
  fontFeatures: [FontFeature.tabularFigures()],
  shadows: _shadow,
);

/// En una compu con pantalla ancha se maneja con el teclado: los botones estorban.
bool _touch(BuildContext context) =>
    isPhone || MediaQuery.orientationOf(context) == Orientation.portrait;

/// La carrera: pista animada y marcador encima.
class RaceView extends StatefulWidget {
  const RaceView(this.controller, {super.key});

  final RaceController controller;

  @override
  State<RaceView> createState() => _RaceViewState();
}

class _RaceViewState extends State<RaceView> {
  /// Se conservan las ya abiertas; al cambiar de auto o circuito se piden las que falten.
  final _images = <String, ui.Image>{};
  final _loading = <String>{};

  Future<void> _load(String name) async {
    if (!_loading.add(name)) return;
    final data = await rootBundle.load('assets/race/$name');
    final codec = await ui.instantiateImageCodec(data.buffer.asUint8List());
    final image = (await codec.getNextFrame()).image;
    codec.dispose();
    if (!mounted) return image.dispose();
    setState(() => _images[name] = image);
  }

  @override
  void dispose() {
    for (final image in _images.values) {
      image.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = widget.controller;
    final scenery = sceneries[c.trackId]!;
    final names = spritesFor(scenery, c.car);
    names.forEach(_load);
    return Stack(
      fit: StackFit.expand,
      children: [
        if (names.every(_images.containsKey))
          RepaintBoundary(
            child: CustomPaint(
              painter: RacePainter(_images, scenery, c.sim, c.car, c.frame),
            ),
          ),
        Padding(
          padding: const EdgeInsets.all(12),
          child: ValueListenableBuilder(
            valueListenable: c.frame,
            builder: (context, _, _) => _hud(c),
          ),
        ),
        if (c.racing)
          Align(
            alignment: Alignment.bottomCenter,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(6, 0, 6, 14),
              child: RaceControls(c.held, buttons: _touch(context)),
            ),
          ),
      ],
    );
  }

  Widget _hud(RaceController c) {
    final sim = c.sim;
    if (!c.racing) {
      final lapMs = c.lastLapMs;
      return lapMs == null
          ? const SizedBox()
          : Align(
              alignment: const Alignment(0, -0.6),
              child: _Result(lapMs, sim.place),
            );
    }
    return Stack(
      children: [
        Column(
          children: [
            Row(
              children: [
                Expanded(
                  child: FittedBox(
                    fit: BoxFit.scaleDown,
                    alignment: Alignment.centerLeft,
                    child: _Stat('TIEMPO', formatLap(sim.clockMs)),
                  ),
                ),
                IconButton.filledTonal(
                  onPressed: c.abandon,
                  tooltip: 'Abandonar sin guardar',
                  icon: const Icon(Icons.close),
                ),
                Expanded(
                  child: FittedBox(
                    fit: BoxFit.scaleDown,
                    alignment: Alignment.centerRight,
                    child: _Stat(
                      'POSICIÓN',
                      '${sim.place}/${sim.rivals.length + 1}',
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            LinearProgressIndicator(
              value: sim.progress,
              minHeight: 7,
              borderRadius: BorderRadius.circular(4),
              backgroundColor: Colors.black45,
              semanticsLabel: 'Avance de la vuelta',
            ),
          ],
        ),
        Positioned(right: 0, top: 90, child: _Speedometer(sim.speed)),
        if (sim.time < 0.8)
          Align(
            alignment: const Alignment(0, -0.5),
            child: _StartLights(sim.time),
          )
        else if (sim.offRoad)
          Align(
            alignment: const Alignment(0, -0.45),
            child: Text(
              '¡FUERA DE PISTA!',
              style: _gameText.copyWith(
                fontSize: 28,
                color: const Color(0xFFFFC53D),
              ),
            ),
          ),
      ],
    );
  }
}

class _Stat extends StatelessWidget {
  const _Stat(this.label, this.value);

  final String label, value;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
    decoration: BoxDecoration(
      color: Colors.black54,
      borderRadius: BorderRadius.circular(8),
      border: const Border(
        left: BorderSide(color: Color(0xFFFF6A00), width: 4),
      ),
    ),
    child: Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: _gameText.copyWith(
            fontSize: 11,
            color: const Color(0xFFFFB547),
          ),
        ),
        Text(value, style: _gameText.copyWith(fontSize: 24)),
      ],
    ),
  );
}

/// Semáforo: tres luces rojas en la cuenta y verdes al salir.
class _StartLights extends StatelessWidget {
  const _StartLights(this.time);

  /// Segundos desde la luz verde; negativo en la cuenta.
  final double time;

  @override
  Widget build(BuildContext context) {
    final go = time >= 0;
    final count = max((-time / RaceSim.countdown * 3).ceil(), 1);
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          padding: const EdgeInsets.all(8),
          decoration: BoxDecoration(
            color: Colors.black87,
            borderRadius: BorderRadius.circular(12),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              for (var i = 3; i >= 1; i--)
                Container(
                  margin: const EdgeInsets.all(4),
                  width: 30,
                  height: 30,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: go
                        ? const Color(0xFF2BE05A)
                        : i >= count
                        ? const Color(0xFFFF2A1F)
                        : Colors.white12,
                  ),
                ),
            ],
          ),
        ),
        Text(
          go ? '¡YA!' : '$count',
          style: _gameText.copyWith(
            fontSize: 84,
            color: go ? const Color(0xFF2BE05A) : Colors.white,
          ),
        ),
        Text(
          _touch(context)
              ? 'Usa los botones o las flechas del teclado'
              : 'Usa las flechas del teclado',
          style: _gameText.copyWith(fontSize: 14),
        ),
      ],
    );
  }
}

class _Result extends StatelessWidget {
  const _Result(this.lapMs, this.place);

  final int lapMs, place;

  @override
  Widget build(BuildContext context) => Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      Text(
        '¡META!',
        style: _gameText.copyWith(fontSize: 48, color: const Color(0xFFFFC53D)),
      ),
      Text(formatLap(lapMs), style: _gameText.copyWith(fontSize: 40)),
      Text(
        'Llegaste en el lugar $place · Vuelta guardada',
        style: _gameText.copyWith(fontSize: 15),
      ),
    ],
  );
}

class _Speedometer extends StatelessWidget {
  const _Speedometer(this.speed);

  final double speed;

  @override
  Widget build(BuildContext context) => SizedBox.square(
    dimension: 116,
    child: CustomPaint(
      painter: _GaugePainter(speed),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Text(
            '${(speed * 290).round()}',
            style: _gameText.copyWith(fontSize: 32),
          ),
          Text(
            'km/h',
            style: _gameText.copyWith(
              fontSize: 12,
              color: const Color(0xFFFFB547),
            ),
          ),
        ],
      ),
    ),
  );
}

class _GaugePainter extends CustomPainter {
  _GaugePainter(this.speed);

  final double speed;

  @override
  void paint(Canvas canvas, Size size) {
    final rect = (Offset.zero & size).deflate(8);
    canvas.drawCircle(
      rect.center,
      size.width / 2,
      Paint()..color = Colors.black54,
    );
    final arc = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 9
      ..strokeCap = StrokeCap.round;
    canvas
      ..drawArc(rect, pi * 0.75, pi * 1.5, false, arc..color = Colors.white24)
      ..drawArc(
        rect,
        pi * 0.75,
        pi * 1.5 * speed,
        false,
        arc
          ..color = Color.lerp(
            const Color(0xFFFFC53D),
            const Color(0xFFFF2A1F),
            speed,
          )!,
      );
  }

  @override
  bool shouldRepaint(_GaugePainter old) => old.speed != speed;
}
