use super::{Lap, Leaderboard, RaceError, RaceRepository, Registration, Standing};
use chrono::{DateTime, SubsecRound, TimeDelta, Utc};
use std::collections::HashSet;

/// Una vuelta debe durar más que esto; un tiempo menor o igual no es creíble.
pub const MIN_LAP_MS: i64 = 40_000;
pub const MAX_BATCH: usize = 500;
const POINTS: [u32; 10] = [25, 18, 15, 12, 10, 8, 6, 4, 2, 1];
/// Cubre las vueltas que ya tienen `received_at` pero aún no son visibles al consultar.
const SYNC_MARGIN: TimeDelta = TimeDelta::seconds(5);

pub struct RaceService<R> {
    repo: R,
}

impl<R: RaceRepository> RaceService<R> {
    pub fn new(repo: R) -> Self {
        Self { repo }
    }

    pub async fn register_lap(&self, mut lap: Lap) -> Result<Registration, RaceError> {
        // PostgreSQL guarda microsegundos: sin igualar la precisión, un reenvío idéntico
        // con nanosegundos parecería una vuelta distinta.
        lap.recorded_at = lap.recorded_at.trunc_subsecs(6);

        if lap.lap_ms <= MIN_LAP_MS {
            return Err(RaceError::LapTooFast);
        }
        if !self.repo.driver_exists(&lap.driver_id).await? {
            return Err(RaceError::UnknownDriver);
        }
        if !self.repo.track_exists(&lap.track_id).await? {
            return Err(RaceError::UnknownTrack);
        }
        // Se inserta primero y se compara después: comprobar antes dejaría un hueco
        // entre la consulta y la inserción para dos envíos simultáneos.
        if self.repo.insert_if_absent(&lap, Utc::now()).await? {
            return Ok(Registration::Accepted);
        }
        match self.repo.find_lap(lap.id).await? {
            Some(saved) if saved == lap => Ok(Registration::Duplicate),
            _ => Err(RaceError::IdConflict),
        }
    }

    /// Registra un lote y devuelve un resultado por vuelta, en el mismo orden.
    /// `None` es una vuelta que no se pudo interpretar: se rechaza sin afectar al resto.
    pub async fn register_batch(
        &self,
        laps: Vec<Option<Lap>>,
    ) -> Result<Vec<Result<Registration, RaceError>>, RaceError> {
        if !(1..=MAX_BATCH).contains(&laps.len()) {
            return Err(RaceError::InvalidBatchSize);
        }
        let mut results = Vec::with_capacity(laps.len());
        for lap in laps {
            let result = match lap {
                Some(lap) => self.register_lap(lap).await,
                None => Err(RaceError::InvalidFormat),
            };
            // Una falla técnica no es culpa de la vuelta: se corta el lote para que el móvil
            // la deje pendiente. Reenviar es seguro porque el id evita duplicados.
            if let Err(e @ RaceError::Storage(_)) = result {
                return Err(e);
            }
            results.push(result);
        }
        Ok(results)
    }

    pub async fn leaderboard(
        &self,
        track_id: &str,
        updated_after: Option<DateTime<Utc>>,
    ) -> Result<Leaderboard, RaceError> {
        // La hora se toma antes de consultar para no saltarse vueltas que lleguen mientras tanto.
        let server_time = Utc::now() - SYNC_MARGIN;
        if !self.repo.track_exists(track_id).await? {
            return Err(RaceError::UnknownTrack);
        }
        if let Some(after) = updated_after
            && !self.repo.has_laps_after(track_id, after).await?
        {
            return Ok(Leaderboard { server_time, entries: None });
        }
        // shortcut: lee todas las vueltas del circuito para que la regla viva aquí y no en SQL;
        // con cientos de miles de vueltas, guardar la mejor de cada piloto.
        let laps = self.repo.laps_by_track(track_id).await?;
        Ok(Leaderboard { server_time, entries: Some(rank(laps)) })
    }
}

fn rank(mut laps: Vec<Lap>) -> Vec<Standing> {
    laps.sort_by_key(|l| (l.lap_ms, l.recorded_at, l.id));
    let mut seen = HashSet::new();
    // Ya ordenadas, la primera vuelta de cada piloto es la mejor.
    laps.retain(|l| seen.insert(l.driver_id.clone()));
    laps.into_iter()
        .enumerate()
        .map(|(i, l)| Standing {
            position: i + 1,
            driver_id: l.driver_id,
            best_lap_ms: l.lap_ms,
            points: POINTS.get(i).copied().unwrap_or(0),
        })
        .collect()
}
