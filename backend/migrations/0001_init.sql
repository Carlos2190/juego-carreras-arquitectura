CREATE TABLE drivers (
    id   TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    team TEXT NOT NULL
);

CREATE TABLE tracks (
    id   TEXT PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE laps (
    id          UUID PRIMARY KEY,
    driver_id   TEXT        NOT NULL REFERENCES drivers (id),
    track_id    TEXT        NOT NULL REFERENCES tracks (id),
    lap_ms      BIGINT      NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL,
    received_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX laps_track_received ON laps (track_id, received_at);

-- Catálogo ficticio. Debe coincidir con mobile/lib/data/catalog.dart.
INSERT INTO tracks (id, name) VALUES
    ('trk-costa',  'Circuito Costa Azul'),
    ('trk-sierra', 'Autódromo Sierra Alta'),
    ('trk-ciudad', 'Trazado Ciudad Vieja');

INSERT INTO drivers (id, name, team) VALUES
    ('drv-01', 'Bruno Salvatierra', 'Cóndor Racing'),
    ('drv-02', 'Mila Ferreyra',     'Cóndor Racing'),
    ('drv-03', 'Teo Larrañaga',     'Volcán GP'),
    ('drv-04', 'Ines Quiroga',      'Volcán GP'),
    ('drv-05', 'Dario Montfort',    'Escudería Ámbar'),
    ('drv-06', 'Lía Bustamante',    'Escudería Ámbar'),
    ('drv-07', 'Nico Valdelomar',   'Marea Motorsport'),
    ('drv-08', 'Sara Echeverri',    'Marea Motorsport'),
    ('drv-09', 'Iker Zamorano',     'Páramo F1 Team'),
    ('drv-10', 'Julia Arizmendi',   'Páramo F1 Team'),
    ('drv-11', 'Leo Carranza',      'Neblina Speed'),
    ('drv-12', 'Vera Olmedo',       'Neblina Speed');
