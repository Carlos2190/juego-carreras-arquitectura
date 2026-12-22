import '../data/api_client.dart';
import '../data/catalog.dart';
import '../data/local_store.dart';

class SyncService {
  SyncService(this._store, this._api);

  final LocalStore _store;
  final ApiClient _api;

  /// Lanza [ApiException] si algo falla. Lo que no se confirmó sigue pendiente, y
  /// reenviarlo es seguro porque el servidor reconoce el `id` de cada vuelta.
  Future<void> sync() async {
    while (true) {
      final batch = await _store.pendingLaps(ApiClient.maxBatch);
      if (batch.isEmpty) break;
      final results = await _api.sendBatch(batch);
      final answered = {for (final r in results) r.id};
      if (!batch.every((lap) => answered.contains(lap.id))) {
        // Sin esto, una vuelta sin respuesta se reenviaría sin fin.
        throw const ApiException(
          'El servidor no respondió por todas las vueltas.',
        );
      }
      await _store.applyResults(results);
    }
    for (final track in tracks) {
      final state = await _store.syncState(track.id);
      await _store.saveLeaderboard(
        track.id,
        await _api.leaderboard(track.id, state?.serverTime),
      );
    }
  }
}
