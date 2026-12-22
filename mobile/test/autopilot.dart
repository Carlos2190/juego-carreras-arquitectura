import 'package:mobile/logic/race_controller.dart';
import 'package:mobile/logic/race_sim.dart';

/// Maneja como un jugador: vuelve al centro, esquiva y frena si se sale.
Set<Control> autopilot(RaceSim sim) {
  var target = 0.0;
  for (final r in sim.rivals) {
    final gap = r.position - sim.position;
    if (gap > -500 && gap < 2500) target = r.x > 0 ? -0.35 : 0.35;
  }
  return {
    if (sim.x.abs() < 0.8 || sim.speed < 0.6) Control.gas else Control.brake,
    if (sim.x < target - 0.05) Control.right,
    if (sim.x > target + 0.05) Control.left,
  };
}

/// Corre una vuelta completa sin esperar el tiempo real.
Future<void> drive(RaceController c) async {
  final race = c.startRace();
  while (!c.sim.finished) {
    c.held
      ..clear()
      ..addAll(autopilot(c.sim));
    c.tick(1 / 60);
  }
  await race;
}
