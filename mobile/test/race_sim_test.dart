import 'package:flutter_test/flutter_test.dart';
import 'package:mobile/logic/circuit.dart';
import 'package:mobile/logic/race_sim.dart';

import 'autopilot.dart';

void main() {
  RaceSim started([String track = 'trk-costa']) =>
      RaceSim(circuits[track]!)..time = 0;
  void run(RaceSim sim, double seconds, Set<Control> held) {
    for (var t = 0.0; t < seconds; t += 1 / 60) {
      sim.step(1 / 60, held);
    }
  }

  test('durante la cuenta regresiva el auto no se mueve', () {
    final sim = RaceSim(circuits['trk-costa']!);
    run(sim, 2, {Control.gas});
    expect((sim.position, sim.clockMs), (0, 0));
  });

  test('acelera, frena y gira solo si el jugador lo pide', () {
    final sim = started();
    run(sim, 1, {});
    expect((sim.position, sim.x), (0, 0));
    run(sim, 1, {Control.gas});
    final fast = sim.speed;
    expect(fast, greaterThan(0.3));
    run(sim, 0.2, {Control.brake});
    expect(sim.speed, lessThan(fast));
    run(sim, 0.2, {Control.left});
    expect(sim.x, lessThan(0));
  });

  test('sin girar, una curva saca al auto de la pista y lo frena', () {
    final sim = started();
    while (!sim.offRoad) {
      sim.step(1 / 60, {Control.gas});
      expect(sim.time, lessThan(30));
    }
    run(sim, 1, {Control.gas});
    expect(sim.speed, lessThan(0.6));
  });

  test('no se puede atravesar a un rival', () {
    final sim = started()..x = 0.5;
    final red = sim.rivals.first;
    for (var i = 0; i < 300; i++) {
      sim
        ..x = red.x
        ..speed = 1
        ..step(1 / 60, {Control.gas});
      expect(sim.position, lessThan(red.position));
    }
  });

  for (final track in circuits.keys) {
    test(
      '$track: una vuelta bien manejada se completa con un tiempo válido',
      () {
        final sim = started(track);
        while (!sim.finished) {
          sim.step(1 / 60, autopilot(sim));
          expect(sim.time, lessThan(90));
        }
        // Ni la vuelta perfecta baja del mínimo de 40 s que acepta el servidor.
        expect(sim.clockMs, inInclusiveRange(60000, 95000));
      },
    );
  }
}
