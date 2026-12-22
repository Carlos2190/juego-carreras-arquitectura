import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mobile/data/api_client.dart';
import 'package:mobile/data/local_store.dart';
import 'package:mobile/data/models.dart';
import 'package:mobile/logic/provisional_board.dart';
import 'package:mobile/logic/car.dart';
import 'package:mobile/logic/race_controller.dart';
import 'package:mobile/logic/sync_service.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import 'autopilot.dart';

const serverTime = '2026-01-01T12:00:00.123456789Z';

Lap lap(
  String id, {
  int ms = 70000,
  String driver = 'drv-01',
  SyncStatus status = SyncStatus.pending,
}) => Lap(
  id: id,
  driverId: driver,
  trackId: 'trk-costa',
  lapMs: ms,
  recordedAt: '2026-01-01T12:00:00.000Z',
  status: status,
);

void main() {
  late Directory dir;
  late LocalStore store;

  setUpAll(() {
    sqfliteFfiInit();
    databaseFactory = databaseFactoryFfi;
  });
  setUp(() async {
    dir = await Directory.systemTemp.createTemp('carrera');
    store = await LocalStore.open('${dir.path}/race.db');
  });
  tearDown(() async {
    await store.close();
    await dir.delete(recursive: true);
  });

  RaceController controller(
    Future<http.Response> Function(http.Request) server,
  ) => RaceController(
    store,
    SyncService(store, ApiClient(MockClient(server), 'http://test')),
  );

  http.Response json(Object body) => http.Response(jsonEncode(body), 200);
  http.Response board({bool changed = true}) => json({
    'changed': changed,
    'server_time': serverTime,
    'entries': [
      if (changed)
        {
          'position': 1,
          'driver_id': 'drv-09',
          'best_lap_ms': 65000,
          'points': 25,
        },
    ],
  });

  Future<Map<String, Lap>> saved() async => {
    for (final l in await store.lapsByTrack('trk-costa')) l.id: l,
  };

  test(
    'sin conexión, 3 vueltas siguen en el leaderboard al reabrir la app',
    () async {
      final c = controller((_) => throw const SocketException('modo avión'));
      for (final car in [Car.camaro, Car.f1, Car.camaro]) {
        c.selectCar(car);
        await drive(c);
      }
      await store.close();
      store = await LocalStore.open('${dir.path}/race.db');
      final reopened = controller(
        (_) => throw const SocketException('modo avión'),
      );
      await reopened.load();
      expect(reopened.pending, 3);
      expect(reopened.board.map((r) => r.driverId).toSet(), {
        Car.camaro.driverId,
        Car.f1.driverId,
      });
      expect(reopened.board.every((r) => r.provisional), isTrue);
      expect(
        reopened.laps.every((l) => l.lapMs >= 60000 && l.lapMs <= 95000),
        isTrue,
      );
    },
  );

  test('abandonar la carrera no guarda la vuelta', () async {
    final c = controller((_) => throw const SocketException('sin red'));
    final race = c.startRace();
    c
      ..tick(5)
      ..abandon();
    await race;
    await c.load();
    expect((c.racing, c.pending), (false, 0));
  });

  test(
    'éxito: marca las vueltas, guarda la clasificación y reutiliza server_time',
    () async {
      await store.addLap(lap('a'));
      await store.addLap(lap('b'));
      final sentAfter = <String?>[];
      var changed = true;
      final c = controller((req) async {
        if (req.method == 'POST') {
          return json({
            'results': [
              {'id': 'a', 'status': 'accepted'},
              {'id': 'b', 'status': 'duplicate'},
            ],
          });
        }
        sentAfter.add(req.url.queryParameters['updated_after']);
        return board(changed: changed);
      });
      expect(await c.sync(), 'Sincronización completa.');
      expect(
        (await saved()).values.map((l) => l.status),
        everyElement(SyncStatus.synced),
      );
      expect(c.pending, 0);
      expect(c.lastSync, isNotNull);
      expect(c.board.first.driverId, 'drv-09');

      changed = false;
      await c.sync();
      expect(sentAfter, [null, null, null, serverTime, serverTime, serverTime]);
      expect(
        await store.standings('trk-costa'),
        hasLength(1),
        reason: 'sin cambios no se borra lo descargado',
      );
    },
  );

  test(
    'rechazo parcial: guarda el motivo y no cuenta la vuelta rechazada',
    () async {
      await store.addLap(lap('a'));
      await store.addLap(lap('b', ms: 30000, driver: 'drv-02'));
      final c = controller(
        (req) async => req.method == 'GET'
            ? board()
            : json({
                'results': [
                  {'id': 'a', 'status': 'accepted'},
                  {'id': 'b', 'status': 'rejected', 'reason': 'lap_too_fast'},
                ],
              }),
      );
      await c.sync();
      final laps = await saved();
      expect(laps['a']!.status, SyncStatus.synced);
      expect(
        (laps['b']!.status, laps['b']!.rejectReason),
        (SyncStatus.rejected, 'lap_too_fast'),
      );
      expect(c.board.map((r) => r.driverId), isNot(contains('drv-02')));
    },
  );

  for (final (name, server)
      in <(String, Future<http.Response> Function(http.Request))>[
        ('fallo de red', (_) => throw const SocketException('sin red')),
        ('error 500', (_) async => http.Response('{}', 500)),
        ('respuesta no válida', (_) async => json(['x'])),
        ('respuesta incompleta', (_) async => json({'results': <Object>[]})),
      ]) {
    test('$name: la vuelta sigue pendiente y se puede reintentar', () async {
      await store.addLap(lap('a'));
      final c = controller(server);
      expect(await c.sync(), contains('inténtalo de nuevo'));
      expect((await saved())['a']!.status, SyncStatus.pending);
      expect(c.syncing, isFalse);
    });
  }

  test('envía en grupos de hasta 500', () async {
    for (var i = 0; i < 501; i++) {
      await store.addLap(lap('$i'));
    }
    final sizes = <int>[];
    await controller((req) async {
      if (req.method == 'GET') return board();
      final laps = (jsonDecode(req.body) as Map)['laps'] as List;
      sizes.add(laps.length);
      return json({
        'results': [
          for (final l in laps) {'id': l['id'], 'status': 'accepted'},
        ],
      });
    }).sync();
    expect(sizes, [500, 1]);
  });

  test('la clasificación combinada usa la mejor vuelta y recalcula puntos', () {
    const official = [
      (position: 1, driverId: 'drv-01', bestLapMs: 70000, points: 25),
      (position: 2, driverId: 'drv-02', bestLapMs: 71000, points: 18),
    ];
    final rows = combine(official, [
      lap('lenta', ms: 90000),
      lap('mejor', ms: 69000, driver: 'drv-02'),
      lap('empate', ms: 70000, driver: 'drv-03'),
    ]);
    expect(rows.map((r) => (r.driverId, r.points, r.provisional)), [
      ('drv-02', 25, true),
      ('drv-01', 18, false),
      ('drv-03', 15, true),
    ]);
  });
}
