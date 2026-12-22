import 'dart:math';
import 'dart:ui';

import '../../logic/circuit.dart';

/// Objeto que se repite a los lados de la pista.
class Prop {
  const Prop(
    this.image, {
    required this.width,
    required this.margin,
    required this.every,
    this.gap = 1.45,
    this.spread = 1.2,
    this.offset = 0,
  });

  final String image;

  /// Ancho de la imagen en unidades de pista, y parte de su alto bajo el suelo.
  final double width, margin;

  /// Cada cuántos tramos aparece, y desde cuál.
  final int every, offset;

  /// Distancia mínima al centro (1 es el borde de la pista) y cuánto varía.
  final double gap, spread;
}

const stand = Prop('stand', width: 6650, margin: 0.1, every: 24, spread: 0);

/// Aspecto de un circuito.
class Scenery {
  const Scenery({
    required this.sky,
    required this.horizon,
    required this.ground,
    required this.haze,
    required this.hills,
    required this.props,
    this.rail = false,
    this.night = false,
  });

  /// Imágenes del fondo y del suelo.
  final String sky, ground;

  /// Parte de la imagen del fondo que queda bajo el horizonte.
  final double horizon;

  /// Color del aire: lo lejano se funde con él.
  final Color haze;
  final double hills;
  final List<Prop> props;
  final bool rail, night;

  double heightAt(num segment) {
    final a = 2 * pi * segment * 4 / Circuit.length;
    return hills * (sin(3 * a) + 0.6 * sin(7 * a));
  }
}

const sceneries = {
  'trk-costa': Scenery(
    sky: 'sky_sea',
    horizon: 2.5 / 45,
    ground: 'sand',
    haze: Color(0xFFE6CDB0),
    hills: 420,
    props: [
      Prop('bush', width: 1250, margin: 0.18, every: 7, spread: 2.5),
      Prop('palm', width: 3400, margin: 0.082, every: 8, offset: 3, gap: 1.1),
      Prop('rock', width: 1440, margin: 0.2, every: 23, offset: 5, spread: 3),
    ],
  ),
  'trk-sierra': Scenery(
    sky: 'sky_mountains',
    horizon: 1 / 45,
    ground: 'grass',
    haze: Color(0xFF6F8F86),
    hills: 900,
    rail: true,
    props: [
      Prop('pine', width: 2500, margin: 0.057, every: 5, spread: 2.2),
      Prop('bush', width: 1250, margin: 0.18, every: 6, offset: 2, spread: 2),
      Prop('rock', width: 1440, margin: 0.2, every: 17, offset: 4, spread: 2),
    ],
  ),
  'trk-ciudad': Scenery(
    sky: 'sky_city',
    horizon: 1 / 45,
    ground: 'concrete',
    haze: Color(0xFF6B2F4A),
    hills: 160,
    rail: true,
    night: true,
    props: [
      Prop('tower', width: 5180, margin: 0.047, every: 22, gap: 1.7),
      Prop(
        'tower_b',
        width: 5430,
        margin: 0.047,
        every: 22,
        offset: 11,
        gap: 1.7,
      ),
      Prop('lamp', width: 1105, margin: 0.026, every: 14, gap: 1, spread: 0),
    ],
  ),
};
