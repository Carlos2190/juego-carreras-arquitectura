import 'dart:convert';

import 'package:http/http.dart' as http;

import 'models.dart';

/// Falla de red o respuesta inesperada, con un mensaje para mostrar.
class ApiException implements Exception {
  const ApiException(this.message);
  final String message;
}

/// Único lugar con HTTP.
class ApiClient {
  ApiClient(this._http, this._baseUrl);

  static const maxBatch = 500;
  static const _timeout = Duration(seconds: 30);

  final http.Client _http;
  final String _baseUrl;

  Future<List<LapResult>> sendBatch(List<Lap> laps) => _request(
    () => _http.post(
      Uri.parse('$_baseUrl/sync/batch'),
      headers: {'content-type': 'application/json'},
      body: jsonEncode({'laps': laps}),
    ),
    (json) => [
      for (final r in json['results'] as List)
        (
          id: r['id'] as String,
          status: switch (r['status']) {
            'accepted' || 'duplicate' => SyncStatus.synced,
            'rejected' => SyncStatus.rejected,
            final other => throw FormatException('estado desconocido: $other'),
          },
          reason: r['reason'] as String?,
        ),
    ],
  );

  Future<LeaderboardUpdate> leaderboard(String trackId, String? updatedAfter) =>
      _request(
        () => _http.get(
          Uri.parse('$_baseUrl/leaderboard').replace(
            queryParameters: {
              'track_id': trackId,
              'updated_after': ?updatedAfter,
            },
          ),
        ),
        (json) => (
          serverTime: json['server_time'] as String,
          entries: json['changed'] as bool
              ? [
                  for (final e in json['entries'] as List)
                    (
                      position: e['position'] as int,
                      driverId: e['driver_id'] as String,
                      bestLapMs: e['best_lap_ms'] as int,
                      points: e['points'] as int,
                    ),
                ]
              : null,
        ),
      );

  Future<T> _request<T>(
    Future<http.Response> Function() send,
    T Function(dynamic json) parse,
  ) async {
    final http.Response response;
    try {
      response = await send().timeout(_timeout);
    } on Exception {
      throw const ApiException('Sin conexión con el servidor.');
    }
    if (response.statusCode != 200) {
      throw ApiException('El servidor respondió ${response.statusCode}.');
    }
    try {
      return parse(jsonDecode(utf8.decode(response.bodyBytes)));
    } catch (_) {
      // Un JSON con otra forma lanza TypeError, que no es Exception.
      throw const ApiException('El servidor envió una respuesta no válida.');
    }
  }
}
