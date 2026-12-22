/// Autos para escoger, cada uno con su piloto del catálogo.
/// Cambia el aspecto, no el manejo: así los tiempos son comparables.
enum Car {
  camaro(
    'Camaro negro',
    model: 'car',
    driverId: 'drv-01',
    credit: 'Modelo: "2017 Chevy Camaro 50th Anniversary" de Ddiaz Design, CC BY 4.0',
  ),
  f1(
    'Monoplaza F1',
    model: 'f1',
    driverId: 'drv-02',
    credit: 'Modelo propio, hecho en Blender',
  ),
  porsche(
    'Porsche 911 GT3',
    model: 'porsche',
    driverId: 'drv-03',
    credit: 'Modelo: "Porsche 911 GT3" de ChevroletSS, CC BY 4.0 (modificado)',
  ),
  asx(
    'Mitsubishi ASX',
    model: 'asx',
    driverId: 'drv-04',
    credit: 'Modelo: "Mitsubishi ASX" de mamont nikita, CC BY 4.0 (modificado)',
  );

  const Car(
    this.label, {
    required this.model,
    required this.driverId,
    required this.credit,
  });

  /// `model` nombra su .glb y .png en assets/models, y sus vistas en assets/race.
  final String label, model, driverId, credit;

  static Car? ofDriver(String id) =>
      values.where((c) => c.driverId == id).firstOrNull;
}
