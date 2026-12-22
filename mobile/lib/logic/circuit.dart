import 'dart:math';

/// Trazado de un circuito, dividido en tramos iguales.
class Circuit {
  const Circuit(this._bends);

  /// Curvas de un sector: (centro, mitad del largo, fuerza). Negativo gira a la izquierda.
  final List<(int, int, double)> _bends;

  static const segmentLength = 200.0;
  static const _sector = 440;

  /// Cada vuelta repite el sector con otra fuerza y sentido, para que no se sienta igual.
  static const _variants = [1.0, -1.0, 1.15, -0.8];
  static const length = _sector * 4;

  /// Tramo de la línea de meta, justo delante de la parrilla.
  static const finishSegment = 18;

  double curveAt(int segment) {
    final s = segment % length;
    final i = s % _sector;
    var total = 0.0;
    for (final (center, half, strength) in _bends) {
      final d = (i - center).abs() / half;
      if (d < 1) total += strength * (1 + cos(pi * d)) / 2;
    }
    return total * _variants[s ~/ _sector];
  }
}

const circuits = {
  'trk-costa': Circuit([
    (95, 45, 4),
    (185, 40, -5),
    (270, 45, 3.5),
    (350, 38, -4),
  ]),
  'trk-sierra': Circuit([
    (85, 35, -6),
    (150, 32, 6),
    (225, 45, -4),
    (300, 35, 6),
    (362, 30, -6),
  ]),
  'trk-ciudad': Circuit([
    (100, 28, 7),
    (170, 28, 7),
    (250, 30, -7),
    (340, 32, -6),
  ]),
};
