use super::*;
use crate::business::tests::MemoryRepository;
use axum::{body::Body, http::Request};
use http_body_util::BodyExt;
use tower::ServiceExt;

fn app() -> Router {
    router(RaceService::new(MemoryRepository::default()))
}

async fn send(app: &Router, method: &str, uri: &str, body: Value) -> (u16, Value) {
    let req = Request::builder().method(method).uri(uri).header("content-type", "application/json");
    let res = app.clone().oneshot(req.body(Body::from(body.to_string())).unwrap()).await.unwrap();
    let status = res.status().as_u16();
    (status, serde_json::from_slice(&res.into_body().collect().await.unwrap().to_bytes()).unwrap())
}

fn lap(lap_ms: i64) -> Value {
    json!({ "id": Uuid::new_v4(), "driver_id": "drv-01", "track_id": "trk-costa",
            "lap_ms": lap_ms, "recorded_at": "2026-01-01T12:00:00Z" })
}

#[tokio::test]
async fn post_laps_uses_the_documented_status_codes() {
    let app = app();
    let mut l = lap(70_000);
    assert_eq!(send(&app, "POST", "/laps", l.clone()).await.0, 201);
    assert_eq!(send(&app, "POST", "/laps", l.clone()).await.0, 200);
    l["lap_ms"] = json!(70_001);
    assert_eq!(send(&app, "POST", "/laps", l).await.0, 409);
    let (status, body) = send(&app, "POST", "/laps", lap(40_000)).await;
    assert_eq!((status, &body["error"]["code"]), (422, &json!("lap_too_fast")));
    let (status, body) = send(&app, "POST", "/laps", json!({ "id": 1 })).await;
    assert_eq!((status, &body["error"]["code"]), (422, &json!("invalid_body")));
}

#[tokio::test]
async fn batch_reports_each_lap_and_keeps_the_valid_ones() {
    let app = app();
    let good = lap(70_000);
    let laps = json!([good, good, lap(10), { "id": "x" }]);
    let (status, body) = send(&app, "POST", "/sync/batch", json!({ "laps": laps })).await;
    assert_eq!(status, 200);
    let got: Vec<_> = body["results"].as_array().unwrap().iter().map(|r| (r["status"].as_str().unwrap(), r["reason"].as_str())).collect();
    assert_eq!(got, [
        ("accepted", None),
        ("duplicate", None),
        ("rejected", Some("lap_too_fast")),
        ("rejected", Some("invalid_format")),
    ]);
    assert_eq!(send(&app, "POST", "/sync/batch", json!({ "laps": [] })).await.0, 422);
}

#[tokio::test]
async fn leaderboard_has_the_documented_shape() {
    let app = app();
    send(&app, "POST", "/laps", lap(71_234)).await;
    let (status, body) = send(&app, "GET", "/leaderboard?track_id=trk-costa", json!(null)).await;
    assert_eq!((status, &body["changed"]), (200, &json!(true)));
    assert_eq!(body["entries"], json!([{ "position": 1, "driver_id": "drv-01", "best_lap_ms": 71_234, "points": 25 }]));
    let later = "/leaderboard?track_id=trk-costa&updated_after=2999-01-01T00:00:00Z";
    let (_, body) = send(&app, "GET", later, json!(null)).await;
    assert_eq!((&body["changed"], &body["entries"]), (&json!(false), &json!([])));
    assert_eq!(send(&app, "GET", "/leaderboard", json!(null)).await.0, 400);
}
