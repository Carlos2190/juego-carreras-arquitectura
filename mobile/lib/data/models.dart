enum SyncStatus { pending, synced, rejected }

class Lap {
  const Lap({
    required this.id,
    required this.driverId,
    required this.trackId,
    required this.lapMs,
    required this.recordedAt,
    this.status = SyncStatus.pending,
    this.rejectReason,
  });

  final String id;
  final String driverId;
  final String trackId;
  final int lapMs;

  /// Texto RFC 3339 en UTC. Se guarda tal cual para reenviar siempre el mismo valor.
  final String recordedAt;
  final SyncStatus status;
  final String? rejectReason;

  Map<String, Object?> toJson() => {
    'id': id,
    'driver_id': driverId,
    'track_id': trackId,
    'lap_ms': lapMs,
    'recorded_at': recordedAt,
  };
}

/// Fila de la clasificación oficial descargada del servidor.
typedef Standing = ({int position, String driverId, int bestLapMs, int points});

/// Respuesta de `GET /leaderboard`. `entries` es null si no hubo cambios.
typedef LeaderboardUpdate = ({String serverTime, List<Standing>? entries});

/// Respuesta de `POST /sync/batch` para una vuelta.
typedef LapResult = ({String id, SyncStatus status, String? reason});
