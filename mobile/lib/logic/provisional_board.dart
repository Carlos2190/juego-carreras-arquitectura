import '../data/models.dart';

typedef BoardRow = ({
  int position,
  String driverId,
  int bestLapMs,
  int points,
  bool provisional,
});

const _points = [25, 18, 15, 12, 10, 8, 6, 4, 2, 1];

/// Combina la última clasificación oficial con las vueltas de este teléfono.
///
/// Los puntos se recalculan solo para mostrar algo útil sin conexión; el resultado
/// oficial siempre es el del servidor. También se cuentan las vueltas ya enviadas,
/// por si la red falló justo antes de descargar la clasificación nueva.
List<BoardRow> combine(List<Standing> official, List<Lap> local) {
  final best = <String, ({int ms, String at, String id, bool provisional})>{
    // `at` vacío: ante un empate queda primero lo que ya es oficial.
    for (final s in official)
      s.driverId: (ms: s.bestLapMs, at: '', id: '', provisional: false),
  };
  for (final lap in local) {
    if (lap.status == SyncStatus.rejected) continue;
    final entry = (
      ms: lap.lapMs,
      at: lap.recordedAt,
      id: lap.id,
      provisional: true,
    );
    final current = best[lap.driverId];
    if (current == null || _compare(entry, current) < 0) {
      best[lap.driverId] = entry;
    }
  }
  final sorted = best.entries.toList()
    ..sort((a, b) => _compare(a.value, b.value));
  return [
    for (final (i, e) in sorted.indexed)
      (
        position: i + 1,
        driverId: e.key,
        bestLapMs: e.value.ms,
        points: i < _points.length ? _points[i] : 0,
        provisional: e.value.provisional,
      ),
  ];
}

int _compare(
  ({int ms, String at, String id, bool provisional}) a,
  ({int ms, String at, String id, bool provisional}) b,
) {
  if (a.ms != b.ms) return a.ms.compareTo(b.ms);
  if (a.at != b.at) return a.at.compareTo(b.at);
  return a.id.compareTo(b.id);
}
