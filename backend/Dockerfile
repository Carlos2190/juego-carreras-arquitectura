FROM rust:1-slim-trixie AS build
WORKDIR /app
COPY Cargo.toml Cargo.lock ./
COPY backend backend
RUN cargo build --release --locked

FROM debian:trixie-slim
COPY --from=build /app/target/release/backend /usr/local/bin/backend
USER nobody
CMD ["backend"]
