import 'dart:async';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:uuid/uuid.dart';

import '../data/api_client.dart';
import '../data/catalog.dart';
import '../data/local_store.dart';
import '../data/models.dart';
import 'car.dart';
import 'circuit.dart';
import 'provisional_board.dart';
import 'race_sim.dart';
import 'sync_service.dart';

/// Estado de la pantalla. La interfaz solo lo muestra y llama a sus métodos.
class RaceController extends ChangeNotifier {
  RaceController(this._store, this._sync);

  final LocalStore _store;
  final SyncService _sync;

  String trackId = tracks.first.id;
  Car car = Car.camaro;
  String get driverId => car.driverId;

  late RaceSim sim = RaceSim(circuits[trackId]!);

  /// Cambia en cada cuadro, para redibujar solo la pista y el marcador.
  final frame = ValueNotifier<int>(0);

  /// Controles presionados ahora, con los dedos o el teclado.
  final held = <Control>{};
  bool racing = false;
  Timer? _timer;
  Completer<void>? _race;

  /// Tiempo de la vuelta recién terminada, para mostrar el resultado.
  int? lastLapMs;
  bool syncing = false;

  List<BoardRow> board = [];
  List<Lap> laps = [];
  int pending = 0;
  DateTime? lastSync;

  Future<void> load() async {
    final track = trackId;
    final standings = await _store.standings(track);
    final trackLaps = await _store.lapsByTrack(track);
    final count = await _store.pendingCount();
    final state = await _store.syncState(track);
    // Si cambiaron de circuito mientras se leía, estos datos ya no sirven.
    if (track != trackId) return;
    laps = trackLaps;
    board = combine(standings, trackLaps);
    pending = count;
    lastSync = state?.syncedAt;
    notifyListeners();
  }

  void selectCar(Car value) {
    car = value;
    notifyListeners();
  }

  Future<void> selectTrack(String id) {
    trackId = id;
    lastLapMs = null;
    sim = RaceSim(circuits[id]!);
    return load();
  }

  /// Empieza una vuelta. Termina cuando se cruza la meta o se abandona.
  Future<void> startRace() {
    if (racing) return _race!.future;
    racing = true;
    lastLapMs = null;
    held.clear();
    sim = RaceSim(circuits[trackId]!);
    final race = _race = Completer<void>();
    notifyListeners();
    final watch = Stopwatch()..start();
    var last = 0;
    _timer = Timer.periodic(const Duration(milliseconds: 16), (_) {
      final now = watch.elapsedMicroseconds;
      // El tope evita saltos: si la app se detiene un momento, la carrera también.
      tick(min((now - last) / 1e6, 0.05));
      last = now;
    });
    return race.future;
  }

  /// Avanza la carrera [dt] segundos.
  @visibleForTesting
  void tick(double dt) {
    if (!racing || sim.finished) return;
    sim.step(dt, held);
    frame.value++;
    if (sim.finished) _finish();
  }

  /// Sale de la carrera sin guardar la vuelta.
  void abandon() {
    if (!racing || sim.finished) return;
    sim = RaceSim(circuits[trackId]!);
    _stop();
    notifyListeners();
    _race!.complete();
  }

  /// Guarda la vuelta en el teléfono, haya o no conexión.
  Future<void> _finish() async {
    _timer?.cancel();
    final lapMs = sim.clockMs;
    try {
      await _store.addLap(
        Lap(
          id: const Uuid().v4(),
          driverId: driverId,
          trackId: trackId,
          lapMs: lapMs,
          recordedAt: DateTime.now().toUtc().toIso8601String(),
        ),
      );
      lastLapMs = lapMs;
      _stop();
      await load();
      _race!.complete();
    } catch (e, stack) {
      _stop();
      notifyListeners();
      _race!.completeError(e, stack);
    }
  }

  void _stop() {
    _timer?.cancel();
    held.clear();
    racing = false;
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  /// Devuelve el mensaje que se debe mostrar.
  Future<String> sync() async {
    syncing = true;
    notifyListeners();
    try {
      await _sync.sync();
      return 'Sincronización completa.';
    } on ApiException catch (e) {
      return '${e.message} Tus vueltas siguen guardadas; inténtalo de nuevo.';
    } finally {
      syncing = false;
      await load();
    }
  }
}
