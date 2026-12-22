import 'package:sqflite/sqflite.dart';

import 'models.dart';

/// Único lugar con SQL. La app siempre lee de aquí, nunca directamente de la red.
class LocalStore {
  LocalStore._(this._db);

  final Database _db;

  static Future<LocalStore> open(String path) async => LocalStore._(
    await openDatabase(
      path,
      version: 1,
      onCreate: (db, _) async {
        await db.execute('''
          CREATE TABLE laps (
            id TEXT PRIMARY KEY,
            driver_id TEXT NOT NULL,
            track_id TEXT NOT NULL,
            lap_ms INTEGER NOT NULL,
            recorded_at TEXT NOT NULL,
            sync_status TEXT NOT NULL,
            reject_reason TEXT
          )''');
        await db.execute('''
          CREATE TABLE standings (
            track_id TEXT NOT NULL,
            position INTEGER NOT NULL,
            driver_id TEXT NOT NULL,
            best_lap_ms INTEGER NOT NULL,
            points INTEGER NOT NULL,
            PRIMARY KEY (track_id, position)
          )''');
        await db.execute('''
          CREATE TABLE sync_state (
            track_id TEXT PRIMARY KEY,
            server_time TEXT NOT NULL,
            synced_at TEXT NOT NULL
          )''');
      },
    ),
  );

  Future<void> close() => _db.close();

  Future<void> addLap(Lap lap) =>
      _db.insert('laps', {...lap.toJson(), 'sync_status': lap.status.name});

  Future<List<Lap>> lapsByTrack(String trackId) =>
      _laps('track_id = ?', [trackId], order: 'recorded_at DESC');

  Future<List<Lap>> pendingLaps(int limit) =>
      _laps('sync_status = ?', [SyncStatus.pending.name], limit: limit);

  Future<int> pendingCount() async => Sqflite.firstIntValue(
    await _db.rawQuery('SELECT COUNT(*) FROM laps WHERE sync_status = ?', [
      SyncStatus.pending.name,
    ]),
  )!;

  Future<void> applyResults(List<LapResult> results) =>
      _db.transaction((tx) async {
        for (final r in results) {
          await tx.update(
            'laps',
            {'sync_status': r.status.name, 'reject_reason': r.reason},
            where: 'id = ?',
            whereArgs: [r.id],
          );
        }
      });

  Future<List<Standing>> standings(String trackId) async => [
    for (final r in await _db.query(
      'standings',
      where: 'track_id = ?',
      whereArgs: [trackId],
      orderBy: 'position',
    ))
      (
        position: r['position'] as int,
        driverId: r['driver_id'] as String,
        bestLapMs: r['best_lap_ms'] as int,
        points: r['points'] as int,
      ),
  ];

  Future<({String serverTime, DateTime syncedAt})?> syncState(
    String trackId,
  ) async {
    final rows = await _db.query(
      'sync_state',
      where: 'track_id = ?',
      whereArgs: [trackId],
    );
    if (rows.isEmpty) return null;
    return (
      serverTime: rows.first['server_time'] as String,
      syncedAt: DateTime.parse(rows.first['synced_at'] as String),
    );
  }

  /// La clasificación y `server_time` van juntos: si solo se guardara la hora,
  /// la próxima sincronización creería que ya tiene esos cambios.
  Future<void> saveLeaderboard(String trackId, LeaderboardUpdate update) =>
      _db.transaction((tx) async {
        final entries = update.entries;
        if (entries != null) {
          await tx.delete(
            'standings',
            where: 'track_id = ?',
            whereArgs: [trackId],
          );
          for (final e in entries) {
            await tx.insert('standings', {
              'track_id': trackId,
              'position': e.position,
              'driver_id': e.driverId,
              'best_lap_ms': e.bestLapMs,
              'points': e.points,
            });
          }
        }
        await tx.insert('sync_state', {
          'track_id': trackId,
          'server_time': update.serverTime,
          'synced_at': DateTime.now().toUtc().toIso8601String(),
        }, conflictAlgorithm: ConflictAlgorithm.replace);
      });

  Future<List<Lap>> _laps(
    String where,
    List<Object?> args, {
    String order = 'recorded_at',
    int? limit,
  }) async => [
    for (final r in await _db.query(
      'laps',
      where: where,
      whereArgs: args,
      orderBy: order,
      limit: limit,
    ))
      Lap(
        id: r['id'] as String,
        driverId: r['driver_id'] as String,
        trackId: r['track_id'] as String,
        lapMs: r['lap_ms'] as int,
        recordedAt: r['recorded_at'] as String,
        status: SyncStatus.values.byName(r['sync_status'] as String),
        rejectReason: r['reject_reason'] as String?,
      ),
  ];
}
