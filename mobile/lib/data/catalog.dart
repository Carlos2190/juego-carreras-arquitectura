/// Catálogo ficticio. Debe coincidir con backend/migrations/0001_init.sql.
typedef Driver = ({String id, String name, String team});
typedef Track = ({String id, String name});

const drivers = <Driver>[
  (id: 'drv-01', name: 'Bruno Salvatierra', team: 'Cóndor Racing'),
  (id: 'drv-02', name: 'Mila Ferreyra', team: 'Cóndor Racing'),
  (id: 'drv-03', name: 'Teo Larrañaga', team: 'Volcán GP'),
  (id: 'drv-04', name: 'Ines Quiroga', team: 'Volcán GP'),
  (id: 'drv-05', name: 'Dario Montfort', team: 'Escudería Ámbar'),
  (id: 'drv-06', name: 'Lía Bustamante', team: 'Escudería Ámbar'),
  (id: 'drv-07', name: 'Nico Valdelomar', team: 'Marea Motorsport'),
  (id: 'drv-08', name: 'Sara Echeverri', team: 'Marea Motorsport'),
  (id: 'drv-09', name: 'Iker Zamorano', team: 'Páramo F1 Team'),
  (id: 'drv-10', name: 'Julia Arizmendi', team: 'Páramo F1 Team'),
  (id: 'drv-11', name: 'Leo Carranza', team: 'Neblina Speed'),
  (id: 'drv-12', name: 'Vera Olmedo', team: 'Neblina Speed'),
];

const tracks = <Track>[
  (id: 'trk-costa', name: 'Circuito Costa Azul'),
  (id: 'trk-sierra', name: 'Autódromo Sierra Alta'),
  (id: 'trk-ciudad', name: 'Trazado Ciudad Vieja'),
];

String driverName(String id) =>
    drivers.where((d) => d.id == id).firstOrNull?.name ?? id;
