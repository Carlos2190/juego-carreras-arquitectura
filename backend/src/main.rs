//! Punto de unión: crea cada capa y las conecta. No contiene lógica.

mod business;
mod persistence;
mod presentation;

use business::RaceService;
use persistence::PgRaceRepository;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let url = std::env::var("DATABASE_URL").map_err(|_| "falta la variable DATABASE_URL")?;
    let repo = PgRaceRepository::connect(&url).await?;
    let app = presentation::router(RaceService::new(repo));
    let listener = tokio::net::TcpListener::bind("0.0.0.0:8080").await?;
    println!("API escuchando en http://{}", listener.local_addr()?);
    axum::serve(listener, app).await?;
    Ok(())
}
