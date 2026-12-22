//! Capa de presentación: traduce entre HTTP/JSON y el negocio.
//!
//! Las reglas no están aquí; así se podría cambiar HTTP por otra entrada sin tocarlas.

#[cfg(test)]
mod tests;

use crate::business::{Lap, RaceError, RaceRepository, RaceService, Registration};
use axum::{
    Json, Router,
    extract::{
        Query, State,
        rejection::{JsonRejection, QueryRejection},
    },
    http::StatusCode,
    response::{IntoResponse, Response},
    routing::{get, post},
};
use chrono::{DateTime, Utc};
use serde::Deserialize;
use serde_json::{Value, json};
use std::sync::Arc;
use uuid::Uuid;

/// Los JSON se definen aquí y no en `Lap` para que cambiar la API no obligue a cambiar el negocio.
#[derive(Deserialize)]
struct LapRequest {
    id: Uuid,
    driver_id: String,
    track_id: String,
    lap_ms: i64,
    recorded_at: DateTime<Utc>,
}

impl From<LapRequest> for Lap {
    fn from(r: LapRequest) -> Self {
        Lap { id: r.id, driver_id: r.driver_id, track_id: r.track_id, lap_ms: r.lap_ms, recorded_at: r.recorded_at }
    }
}

#[derive(Deserialize)]
struct BatchRequest {
    // Cada vuelta se interpreta por separado: una mal formada no debe tumbar el lote.
    laps: Vec<Value>,
}

#[derive(Deserialize)]
struct LeaderboardQuery {
    track_id: String,
    updated_after: Option<DateTime<Utc>>,
}

struct ApiError(StatusCode, &'static str, String);

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        (self.0, Json(json!({ "error": { "code": self.1, "message": self.2 } }))).into_response()
    }
}

impl From<RaceError> for ApiError {
    fn from(e: RaceError) -> Self {
        let status = match &e {
            RaceError::IdConflict => StatusCode::CONFLICT,
            RaceError::Storage(detail) => {
                eprintln!("error de almacenamiento: {detail}");
                StatusCode::INTERNAL_SERVER_ERROR
            }
            _ => StatusCode::UNPROCESSABLE_ENTITY,
        };
        ApiError(status, e.code(), e.to_string())
    }
}

impl From<JsonRejection> for ApiError {
    fn from(e: JsonRejection) -> Self {
        ApiError(e.status(), "invalid_body", e.body_text())
    }
}

impl From<QueryRejection> for ApiError {
    fn from(e: QueryRejection) -> Self {
        ApiError(e.status(), "invalid_query", e.body_text())
    }
}

type Service<R> = State<Arc<RaceService<R>>>;

pub fn router<R: RaceRepository>(service: RaceService<R>) -> Router {
    Router::new()
        .route("/laps", post(create_lap::<R>))
        .route("/sync/batch", post(sync_batch::<R>))
        .route("/leaderboard", get(leaderboard::<R>))
        .fallback(|| async { ApiError(StatusCode::NOT_FOUND, "not_found", "la ruta no existe".into()) })
        .with_state(Arc::new(service))
}

async fn create_lap<R: RaceRepository>(
    State(service): Service<R>,
    body: Result<Json<LapRequest>, JsonRejection>,
) -> Result<Response, ApiError> {
    let lap: Lap = body?.0.into();
    let id = lap.id;
    let (code, status) = match service.register_lap(lap).await? {
        Registration::Accepted => (StatusCode::CREATED, "accepted"),
        Registration::Duplicate => (StatusCode::OK, "duplicate"),
    };
    Ok((code, Json(json!({ "id": id, "status": status }))).into_response())
}

async fn sync_batch<R: RaceRepository>(
    State(service): Service<R>,
    body: Result<Json<BatchRequest>, JsonRejection>,
) -> Result<Json<Value>, ApiError> {
    let raw = body?.0.laps;
    let ids: Vec<Value> = raw.iter().map(|lap| lap["id"].clone()).collect();
    let laps = raw.into_iter().map(|lap| serde_json::from_value::<LapRequest>(lap).ok().map(Lap::from)).collect();
    let results: Vec<Value> = ids
        .into_iter()
        .zip(service.register_batch(laps).await?)
        .map(|(id, result)| match result {
            Ok(Registration::Accepted) => json!({ "id": id, "status": "accepted" }),
            Ok(Registration::Duplicate) => json!({ "id": id, "status": "duplicate" }),
            Err(e) => json!({ "id": id, "status": "rejected", "reason": e.code() }),
        })
        .collect();
    Ok(Json(json!({ "results": results })))
}

async fn leaderboard<R: RaceRepository>(
    State(service): Service<R>,
    query: Result<Query<LeaderboardQuery>, QueryRejection>,
) -> Result<Json<Value>, ApiError> {
    let q = query?.0;
    let board = service.leaderboard(&q.track_id, q.updated_after).await?;
    let changed = board.entries.is_some();
    let entries: Vec<Value> = board
        .entries
        .unwrap_or_default()
        .into_iter()
        .map(|e| {
            json!({ "position": e.position, "driver_id": e.driver_id, "best_lap_ms": e.best_lap_ms, "points": e.points })
        })
        .collect();
    Ok(Json(json!({
        "track_id": q.track_id, "changed": changed, "server_time": board.server_time, "entries": entries
    })))
}
