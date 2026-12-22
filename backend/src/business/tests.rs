use super::*;
use chrono::TimeDelta;
use std::sync::Mutex;

/// Piloto que simula una falla de la base de datos.
const BROKEN_DRIVER: &str = "drv-falla";

/// Repositorio en memoria: permite probar las reglas sin PostgreSQL.
#[derive(Default)]
pub struct MemoryRepository {
    laps: Mutex<Vec<(Lap, DateTime<Utc>)>>,
}

impl RaceRepository for MemoryRepository {
    async fn driver_exists(&self, id: &str) -> Result<bool, RaceError> {
        if id == BROKEN_DRIVER {
            return Err(RaceError::Storage("sin conexión".into()));
        }
        Ok((1..=12).any(|n| id == format!("drv-{n:02}")))
    }
    async fn track_exists(&self, id: &str) -> Result<bool, RaceError> {
        Ok(["trk-costa", "trk-sierra"].contains(&id))
    }
    async fn insert_if_absent(&self, lap: &Lap, received_at: DateTime<Utc>) -> Result<bool, RaceError> {
        let mut laps = self.laps.lock().unwrap();
        if laps.iter().any(|(l, _)| l.id == lap.id) {
            return Ok(false);
        }
        laps.push((lap.clone(), received_at));
        Ok(true)
    }
    async fn find_lap(&self, id: Uuid) -> Result<Option<Lap>, RaceError> {
        Ok(self.laps.lock().unwrap().iter().find(|(l, _)| l.id == id).map(|(l, _)| l.clone()))
    }
    async fn has_laps_after(&self, track_id: &str, after: DateTime<Utc>) -> Result<bool, RaceError> {
        Ok(self.laps.lock().unwrap().iter().any(|(l, r)| l.track_id == track_id && *r > after))
    }
    async fn laps_by_track(&self, track_id: &str) -> Result<Vec<Lap>, RaceError> {
        Ok(self.laps.lock().unwrap().iter().filter(|(l, _)| l.track_id == track_id).map(|(l, _)| l.clone()).collect())
    }
}

fn service() -> RaceService<MemoryRepository> {
    RaceService::new(MemoryRepository::default())
}

fn lap(driver: usize, lap_ms: i64) -> Lap {
    Lap {
        id: Uuid::new_v4(),
        driver_id: format!("drv-{driver:02}"),
        track_id: "trk-costa".into(),
        lap_ms,
        recorded_at: "2026-01-01T12:00:00Z".parse().unwrap(),
    }
}

async fn standings(s: &RaceService<MemoryRepository>) -> Vec<Standing> {
    s.leaderboard("trk-costa", None).await.unwrap().entries.unwrap()
}

#[tokio::test]
async fn lap_must_be_longer_than_the_minimum() {
    let s = service();
    assert_eq!(s.register_lap(lap(1, 40_000)).await, Err(RaceError::LapTooFast));
    assert_eq!(s.register_lap(lap(1, 40_001)).await, Ok(Registration::Accepted));
}

#[tokio::test]
async fn driver_and_track_must_exist() {
    let s = service();
    assert_eq!(s.register_lap(lap(99, 70_000)).await, Err(RaceError::UnknownDriver));
    let other_track = Lap { track_id: "trk-luna".into(), ..lap(1, 70_000) };
    assert_eq!(s.register_lap(other_track).await, Err(RaceError::UnknownTrack));
    assert_eq!(s.leaderboard("trk-luna", None).await, Err(RaceError::UnknownTrack));
}

#[tokio::test]
async fn resending_is_idempotent_but_changed_data_conflicts() {
    let s = service();
    let mut l = lap(1, 70_000);
    l.recorded_at += TimeDelta::nanoseconds(123_456_789);
    assert_eq!(s.register_lap(l.clone()).await, Ok(Registration::Accepted));
    assert_eq!(s.register_lap(l.clone()).await, Ok(Registration::Duplicate));
    l.lap_ms += 1;
    assert_eq!(s.register_lap(l).await, Err(RaceError::IdConflict));
    assert_eq!(standings(&s).await[0].best_lap_ms, 70_000);
}

#[tokio::test]
async fn batch_size_is_limited() {
    let s = service();
    for (size, ok) in [(0, false), (1, true), (500, true), (501, false)] {
        assert_eq!(s.register_batch(vec![None; size]).await.is_ok(), ok, "{size}");
    }
}

#[tokio::test]
async fn batch_answers_in_order_and_keeps_the_valid_laps() {
    let s = service();
    let good = lap(1, 70_000);
    let batch = vec![Some(good.clone()), None, Some(lap(2, 10)), Some(good)];
    assert_eq!(s.register_batch(batch).await.unwrap(), [
        Ok(Registration::Accepted),
        Err(RaceError::InvalidFormat),
        Err(RaceError::LapTooFast),
        Ok(Registration::Duplicate),
    ]);
}

#[tokio::test]
async fn a_storage_failure_stops_the_batch_so_it_can_be_resent() {
    let s = service();
    let broken = Lap { driver_id: BROKEN_DRIVER.into(), ..lap(1, 70_000) };
    let result = s.register_batch(vec![Some(lap(1, 70_000)), Some(broken)]).await;
    assert!(matches!(result, Err(RaceError::Storage(_))));
}

#[tokio::test]
async fn only_the_best_lap_of_each_driver_counts() {
    let s = service();
    for l in [lap(1, 80_000), lap(2, 75_000), lap(1, 70_000), lap(1, 90_000)] {
        s.register_lap(l).await.unwrap();
    }
    let got: Vec<_> = standings(&s).await.into_iter().map(|e| (e.position, e.driver_id, e.best_lap_ms)).collect();
    assert_eq!(got, [(1, "drv-01".to_string(), 70_000), (2, "drv-02".to_string(), 75_000)]);
}

#[tokio::test]
async fn ties_go_to_the_oldest_lap_and_then_to_the_lowest_id() {
    let s = service();
    let late = Lap { recorded_at: lap(1, 0).recorded_at + TimeDelta::seconds(1), id: Uuid::from_u128(1), ..lap(1, 70_000) };
    let high_id = Lap { id: Uuid::from_u128(9), ..lap(2, 70_000) };
    let low_id = Lap { id: Uuid::from_u128(5), ..lap(3, 70_000) };
    for l in [late, high_id, low_id] {
        s.register_lap(l).await.unwrap();
    }
    let order: Vec<_> = standings(&s).await.into_iter().map(|e| e.driver_id).collect();
    assert_eq!(order, ["drv-03", "drv-02", "drv-01"]);
}

#[tokio::test]
async fn points_follow_the_table_and_the_eleventh_gets_zero() {
    let s = service();
    for n in 1..=12 {
        s.register_lap(lap(n, 70_000 + n as i64)).await.unwrap();
    }
    let points: Vec<_> = standings(&s).await.into_iter().map(|e| e.points).collect();
    assert_eq!(points, [25, 18, 15, 12, 10, 8, 6, 4, 2, 1, 0, 0]);
}

#[tokio::test]
async fn leaderboard_is_empty_only_when_nothing_is_new() {
    let s = service();
    let before = Utc::now() - TimeDelta::seconds(1);
    s.register_lap(lap(1, 70_000)).await.unwrap();
    let now = Utc::now();
    let changed = s.leaderboard("trk-costa", Some(before)).await.unwrap();
    assert_eq!(changed.entries.unwrap().len(), 1);
    assert!(changed.server_time <= now - TimeDelta::seconds(4));
    assert_eq!(s.leaderboard("trk-costa", Some(now + TimeDelta::seconds(1))).await.unwrap().entries, None);
    // Las vueltas de un circuito no cuentan como novedad en otro.
    assert_eq!(s.leaderboard("trk-sierra", Some(before)).await.unwrap().entries, None);
}
