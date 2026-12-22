import 'dart:async';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/testing.dart';
import 'package:mobile/data/api_client.dart';
import 'package:mobile/data/catalog.dart';
import 'package:mobile/data/local_store.dart';
import 'package:mobile/logic/car.dart';
import 'package:mobile/logic/race_controller.dart';
import 'package:mobile/logic/race_sim.dart';
import 'package:mobile/logic/sync_service.dart';
import 'package:mobile/main.dart';
import 'package:mobile/ui/format.dart';
import 'package:mobile/ui/race/race_view.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  test('cada carro tiene su propio piloto del catálogo', () {
    final ids = Car.values.map((c) => c.driverId).toSet();
    expect(ids, hasLength(Car.values.length));
    expect(drivers.map((d) => d.id), containsAll(ids));
  });

  test('cada carro tiene su modelo 3D y sus imágenes', () {
    for (final car in Car.values) {
      for (final file in [
        'models/${car.model}.glb',
        'models/${car.model}.png',
        for (var i = 0; i < 3; i++) 'race/${car.model}_$i.png',
      ]) {
        expect(File('assets/$file').existsSync(), isTrue, reason: file);
      }
    }
  });

  test('el tiempo se muestra como minutos, segundos y milésimas', () {
    expect(formatLap(65007), '1:05.007');
  });

  testWidgets('se puede manejar con los dedos y el teclado, y abandonar', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    final c = await _controller(tester);
    await tester.pumpWidget(RaceApp(c));
    expect(find.text('Iniciar / Registrar vuelta'), findsOneWidget);
    // Sincronizar queda más abajo que las tarjetas: hay que desplazarse.
    await tester.dragUntilVisible(
      find.text('Última sincronización: nunca'),
      find.byType(ListView),
      const Offset(0, -100),
    );
    await tester.pump();
    expect(find.text('Última sincronización: nunca'), findsOneWidget);

    c.syncing = true;
    c.selectCar(Car.camaro);
    await tester.pump();
    expect(
      tester.widget<OutlinedButton>(find.bySubtype<OutlinedButton>()).onPressed,
      isNull,
    );

    c.syncing = false;
    await tester.dragUntilVisible(
      find.text('Monoplaza F1'),
      find.byType(ListView),
      const Offset(0, 100),
    );
    await tester.pump();
    await tester.tap(find.text('Monoplaza F1'));
    await tester.pumpAndSettle();
    expect(c.car, Car.f1);

    await tester.tap(find.text('Iniciar / Registrar vuelta'));
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    expect(find.text('Iniciar / Registrar vuelta').hitTestable(), findsNothing);
    expect(find.text('POSICIÓN'), findsOneWidget);

    // Girar y acelerar a la vez, con dos dedos.
    final gas = await tester.startGesture(
      tester.getCenter(find.byIcon(Icons.keyboard_double_arrow_up)),
    );
    final left = await tester.startGesture(
      tester.getCenter(find.byIcon(Icons.arrow_back)),
      pointer: 9,
    );
    expect(c.held, {Control.gas, Control.left});
    await gas.up();
    await left.up();
    expect(c.held, isEmpty);

    await tester.sendKeyDownEvent(LogicalKeyboardKey.arrowRight);
    expect(c.held, {Control.right});
    await tester.sendKeyUpEvent(LogicalKeyboardKey.arrowRight);
    expect(c.held, isEmpty);

    await tester.tap(find.byTooltip('Abandonar sin guardar'));
    await tester.pumpAndSettle();
    expect(c.racing, isFalse);
    expect(tester.takeException(), isNull);
    // Sin WebView, como en estas pruebas, se muestra la imagen fija.
  }, variant: TargetPlatformVariant.only(TargetPlatform.windows));

  testWidgets('en una compu va a lo ancho y se maneja con el teclado', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(1366, 768);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final c = await _controller(tester);
    await tester.pumpWidget(RaceApp(c));
    // El menú va a la derecha de la pista, no debajo.
    expect(tester.getSize(find.byType(RaceView)).height, 768);
    expect(tester.getTopLeft(find.byType(ListView)).dx, greaterThan(800));

    await tester.tap(find.text('Iniciar / Registrar vuelta'));
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    expect(tester.getSize(find.byType(RaceView)), const Size(1366, 768));
    expect(find.byIcon(Icons.keyboard_double_arrow_up), findsNothing);
    await tester.sendKeyDownEvent(LogicalKeyboardKey.arrowUp);
    expect(c.held, {Control.gas});
    await tester.sendKeyUpEvent(LogicalKeyboardKey.arrowUp);

    await tester.tap(find.byTooltip('Abandonar sin guardar'));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  }, variant: TargetPlatformVariant.only(TargetPlatform.windows));

  testWidgets('con el celular acostado siguen los botones', (tester) async {
    tester.view.physicalSize = const Size(844, 390);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final c = await _controller(tester);
    await tester.pumpWidget(RaceApp(c));
    await tester.tap(find.text('Iniciar / Registrar vuelta'));
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    expect(find.byIcon(Icons.keyboard_double_arrow_up), findsOneWidget);
    await tester.tap(find.byTooltip('Abandonar sin guardar'));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  }, variant: TargetPlatformVariant.only(TargetPlatform.iOS));

  testWidgets('con el celular vertical el juego se dibuja acostado', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(390, 700);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final c = await _controller(tester);
    await tester.pumpWidget(RaceApp(c));
    await tester.tap(find.text('Iniciar / Registrar vuelta'));
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    expect(tester.getSize(find.byType(RaceView)), const Size(700, 390));
    // Lo de arriba del juego queda a la derecha del celular.
    final gas = find.byIcon(Icons.keyboard_double_arrow_up);
    expect(tester.getCenter(find.text('TIEMPO')).dx, greaterThan(300));
    expect(tester.getCenter(gas).dx, lessThan(100));
    final finger = await tester.startGesture(tester.getCenter(gas));
    expect(c.held, {Control.gas});
    await finger.up();
    await tester.tap(find.byTooltip('Abandonar sin guardar'));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  }, variant: TargetPlatformVariant.only(TargetPlatform.iOS));
}

Future<RaceController> _controller(WidgetTester tester) async {
  sqfliteFfiInit();
  databaseFactory = databaseFactoryFfiNoIsolate;
  final store = (await tester.runAsync(
    () => LocalStore.open(inMemoryDatabasePath),
  ))!;
  final api = ApiClient(
    MockClient((_) => Completer<Never>().future),
    'http://test',
  );
  return RaceController(store, SyncService(store, api));
}
