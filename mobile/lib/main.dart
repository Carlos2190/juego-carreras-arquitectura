import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:http/http.dart' as http;
import 'package:sqflite/sqflite.dart';

import 'data/api_client.dart';
import 'data/local_store.dart';
import 'logic/race_controller.dart';
import 'logic/sync_service.dart';
import 'ui/home_page.dart';
import 'ui/landscape.dart';

const _apiUrl = String.fromEnvironment(
  'API_URL',
  defaultValue: 'http://10.0.2.2:8080',
);

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await SystemChrome.setPreferredOrientations([
    DeviceOrientation.landscapeLeft,
    DeviceOrientation.landscapeRight,
  ]);
  final store = await LocalStore.open('${await getDatabasesPath()}/race.db');
  final api = ApiClient(http.Client(), _apiUrl);
  final controller = RaceController(store, SyncService(store, api));
  await controller.load();
  runApp(RaceApp(controller));
}

class RaceApp extends StatelessWidget {
  const RaceApp(this.controller, {super.key});

  final RaceController controller;

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Tiempos de vuelta',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      colorScheme: ColorScheme.fromSeed(
        seedColor: const Color(0xFFFF4D00),
        brightness: Brightness.dark,
      ),
    ),
    builder: (_, child) => Landscape(child!),
    home: HomePage(controller),
  );
}
