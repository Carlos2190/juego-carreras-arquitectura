//! Capa de persistencia: cumple con PostgreSQL el contrato que define `business`.
//!
//! Aquí no se decide nada sobre la carrera; solo se guarda y se lee.

use crate::business::{Lap, RaceError, RaceRepository};
use chrono::{DateTime, Utc};
use sqlx::{PgPool, Row, postgres::PgRow};
use uuid::Uuid;

pub struct PgRaceRepository {
    pool: PgPool,
}

impl PgRaceRepository {
    /// Conecta y aplica las migraciones pendientes.
    pub async fn connect(url: &str) -> Result<Self, sqlx::Error> {
        let pool = PgPool::connect(url).await?;
        sqlx::migrate!("./migrations").run(&pool).await?;
        Ok(Self { pool })
    }
}

/// El negocio no conoce `sqlx`, así que sus errores se traducen antes de salir de esta capa.
fn storage(e: sqlx::Error) -> RaceError {
    RaceError::Storage(e.to_string())
}

fn to_lap(row: PgRow) -> Result<Lap, sqlx::Error> {
    Ok(Lap {
        id: row.try_get("id")?,
        driver_id: row.try_get("driver_id")?,
        track_id: row.try_get("track_id")?,
        lap_ms: row.try_get("lap_ms")?,
        recorded_at: row.try_get("recorded_at")?,
    })
}

impl RaceRepository for PgRaceRepository {
    async fn driver_exists(&self, id: &str) -> Result<bool, RaceError> {
        sqlx::query_scalar("SELECT EXISTS (SELECT 1 FROM drivers WHERE id = $1)")
            .bind(id)
            .fetch_one(&self.pool)
            .await
            .map_err(storage)
    }

    async fn track_exists(&self, id: &str) -> Result<bool, RaceError> {
        sqlx::query_scalar("SELECT EXISTS (SELECT 1 FROM tracks WHERE id = $1)")
            .bind(id)
            .fetch_one(&self.pool)
            .await
            .map_err(storage)
    }

    async fn insert_if_absent(&self, lap: &Lap, received_at: DateTime<Utc>) -> Result<bool, RaceError> {
        // La clave primaria decide quién gana si llegan dos envíos iguales a la vez.
        let done = sqlx::query(
            "INSERT INTO laps (id, driver_id, track_id, lap_ms, recorded_at, received_at)
             VALUES ($1, $2, $3, $4, $5, $6) ON CONFLICT DO NOTHING",
        )
        .bind(lap.id)
        .bind(&lap.driver_id)
        .bind(&lap.track_id)
        .bind(lap.lap_ms)
        .bind(lap.recorded_at)
        .bind(received_at)
        .execute(&self.pool)
        .await
        .map_err(storage)?;
        Ok(done.rows_affected() == 1)
    }

    async fn find_lap(&self, id: Uuid) -> Result<Option<Lap>, RaceError> {
        sqlx::query("SELECT id, driver_id, track_id, lap_ms, recorded_at FROM laps WHERE id = $1")
            .bind(id)
            .try_map(to_lap)
            .fetch_optional(&self.pool)
            .await
            .map_err(storage)
    }

    async fn has_laps_after(&self, track_id: &str, after: DateTime<Utc>) -> Result<bool, RaceError> {
        sqlx::query_scalar("SELECT EXISTS (SELECT 1 FROM laps WHERE track_id = $1 AND received_at > $2)")
            .bind(track_id)
            .bind(after)
            .fetch_one(&self.pool)
            .await
            .map_err(storage)
    }

    async fn laps_by_track(&self, track_id: &str) -> Result<Vec<Lap>, RaceError> {
        sqlx::query("SELECT id, driver_id, track_id, lap_ms, recorded_at FROM laps WHERE track_id = $1")
            .bind(track_id)
            .try_map(to_lap)
            .fetch_all(&self.pool)
            .await
            .map_err(storage)
    }
}
