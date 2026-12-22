//! Capa de negocio: las reglas de la carrera.
//!
//! No conoce HTTP ni SQL. Declara en `RaceRepository` lo que necesita guardar y leer,
//! y es `persistence` quien se adapta: por eso la dependencia apunta hacia aquí.

mod service;
#[cfg(test)]
pub mod tests;

pub use service::RaceService;

use chrono::{DateTime, Utc};
use std::fmt;
use uuid::Uuid;

#[derive(Debug, Clone, PartialEq)]
pub struct Lap {
    pub id: Uuid,
    pub driver_id: String,
    pub track_id: String,
    pub lap_ms: i64,
    pub recorded_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Registration {
    Accepted,
    Duplicate,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Standing {
    pub position: usize,
    pub driver_id: String,
    pub best_lap_ms: i64,
    pub points: u32,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Leaderboard {
    pub server_time: DateTime<Utc>,
    /// `None` cuando no hay vueltas nuevas desde la última consulta del cliente.
    pub entries: Option<Vec<Standing>>,
}

#[derive(Debug, Clone, PartialEq)]
pub enum RaceError {
    LapTooFast,
    UnknownDriver,
    UnknownTrack,
    IdConflict,
    InvalidBatchSize,
    /// Vuelta de un lote que no se pudo interpretar.
    InvalidFormat,
    /// Falla técnica del almacenamiento. El detalle es para el log, no para el cliente.
    Storage(String),
}

impl RaceError {
    /// Identificador estable: el móvil lo guarda como motivo de rechazo.
    pub fn code(&self) -> &'static str {
        match self {
            Self::LapTooFast => "lap_too_fast",
            Self::UnknownDriver => "unknown_driver",
            Self::UnknownTrack => "unknown_track",
            Self::IdConflict => "id_conflict",
            Self::InvalidBatchSize => "invalid_batch_size",
            Self::InvalidFormat => "invalid_format",
            Self::Storage(_) => "internal_error",
        }
    }
}

impl fmt::Display for RaceError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::LapTooFast => write!(f, "la vuelta debe durar más de {} ms", service::MIN_LAP_MS),
            Self::UnknownDriver => write!(f, "el piloto no existe"),
            Self::UnknownTrack => write!(f, "el circuito no existe"),
            Self::IdConflict => write!(f, "ya existe una vuelta con ese id y otros datos"),
            Self::InvalidBatchSize => write!(f, "el lote debe tener entre 1 y {} vueltas", service::MAX_BATCH),
            Self::InvalidFormat => write!(f, "la vuelta no tiene el formato esperado"),
            Self::Storage(_) => write!(f, "error interno"),
        }
    }
}

/// Lo que el negocio necesita del almacenamiento, sin decir cómo se hace.
pub trait RaceRepository: Send + Sync + 'static {
    fn driver_exists(&self, id: &str) -> impl Future<Output = Result<bool, RaceError>> + Send;
    fn track_exists(&self, id: &str) -> impl Future<Output = Result<bool, RaceError>> + Send;
    /// Devuelve `false` si el id ya existía. Debe ser atómica: dos envíos simultáneos
    /// del mismo id no pueden devolver `true` los dos.
    fn insert_if_absent(
        &self,
        lap: &Lap,
        received_at: DateTime<Utc>,
    ) -> impl Future<Output = Result<bool, RaceError>> + Send;
    fn find_lap(&self, id: Uuid) -> impl Future<Output = Result<Option<Lap>, RaceError>> + Send;
    fn has_laps_after(
        &self,
        track_id: &str,
        after: DateTime<Utc>,
    ) -> impl Future<Output = Result<bool, RaceError>> + Send;
    fn laps_by_track(&self, track_id: &str) -> impl Future<Output = Result<Vec<Lap>, RaceError>> + Send;
}
