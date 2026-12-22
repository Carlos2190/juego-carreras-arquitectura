import 'dart:math';

import 'circuit.dart';

enum Control { left, right, gas, brake }

class Rival {
  Rival(this.image, this.position, this._lane, this._pace);

  final String image;
  double position;
  double speed = 0;
  final double _lane;
  final double _pace;

  /// Se mueve un poco dentro de su carril.
  double get x => _lane + 0.22 * sin(position / 15000);
}

/// La carrera en sí: física sencilla, sin nada de interfaz.
///
/// Las posiciones avanzan a lo largo de la pista. `x` es el lugar a lo ancho:
/// -1 y 1 son los bordes del asfalto. La velocidad va de 0 a 1.
class RaceSim {
  RaceSim(this.circuit);

  static const countdown = 2.4;
  static const topSpeed = 12400.0;

  /// El cronómetro va acelerado: una buena vuelta dura unos 30 s y marca algo más de un minuto.
  static const clockRate = 2.2;
  static const _finishPosition =
      (Circuit.length + Circuit.finishSegment - 4) * Circuit.segmentLength;

  static const _carLength = 480.0;
  static const _carWidth = 0.46;

  final Circuit circuit;
  final rivals = [
    Rival('rival_red', 1000, 0.5, 0.91),
    Rival('rival_blue', 1800, -0.5, 0.94),
    Rival('rival_yellow', 2500, 0.5, 0.97),
  ];

  /// Segundos desde la luz verde; negativo durante la cuenta regresiva.
  double time = -countdown;
  double position = 0;
  double speed = 0;
  double x = 0;

  /// Giro del volante, suavizado, de -1 a 1.
  double steer = 0;

  int get clockMs => (max(time, 0) * clockRate * 1000).round();
  double get progress => (position / _finishPosition).clamp(0.0, 1.0);
  bool get finished => position >= _finishPosition;
  bool get offRoad => x.abs() > 1;
  int get place => 1 + rivals.where((r) => r.position > position).length;

  void step(double dt, Set<Control> held) {
    if (finished) return;
    time += dt;
    final wanted =
        (held.contains(Control.right) ? 1.0 : 0.0) -
        (held.contains(Control.left) ? 1.0 : 0.0);
    steer += (wanted - steer) * min(dt * 9, 1);
    if (time < 0) return;

    if (held.contains(Control.brake)) {
      speed -= 0.95 * dt;
    } else if (held.contains(Control.gas)) {
      speed += 0.36 * dt;
    } else {
      speed -= 0.14 * dt;
    }
    // Fuera del asfalto se pierde velocidad hasta avanzar despacio.
    if (offRoad && speed > 0.3) speed -= 1.3 * dt;
    speed = speed.clamp(0.0, 1.0);

    final curve = circuit.curveAt(
      (position / Circuit.segmentLength).floor() + 4,
    );
    x += steer * 1.7 * min(speed * 1.6, 1) * dt;
    // En curva el auto se va hacia afuera, más cuanto más rápido.
    x = (x - curve * speed * speed * 0.3 * dt).clamp(-1.2, 1.2);

    final before = position;
    position += speed * topSpeed * dt;
    for (final r in rivals) {
      _moveRival(r, dt);
      final gap = r.position - position;
      if (gap.abs() >= _carLength || (r.x - x).abs() >= _carWidth) continue;
      if (gap > 0) {
        // Choque por detrás: el jugador frena y no lo atraviesa.
        speed = min(speed, r.speed * 0.75);
        position = max(before, min(position, r.position - _carLength));
      } else {
        r.speed = min(r.speed, speed * 0.85);
      }
    }
  }

  void _moveRival(Rival r, double dt) {
    // Se ajusta un poco a la distancia para que siempre haya con quién correr.
    final target =
        r._pace + ((position - r.position) / 40000).clamp(-0.1, 0.03);
    r.speed = min(r.speed + 0.33 * dt, target);
    r.position += r.speed * topSpeed * dt;
  }
}
