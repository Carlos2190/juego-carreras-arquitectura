import 'package:material_ui/material_ui.dart';
import 'package:http/http.dart' as http;
import 'package:sqflite/sqflite.dart';
import 'package:sqflite_common_ffi_web/sqflite_ffi_web.dart';

import 'data/api_client.dart';
import 'data/local_store.dart';
import 'logic/race_controller.dart';
import 'logic/sync_service.dart';
import 'ui/home_page.dart';
import 'ui/landscape.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  databaseFactory = databaseFactoryFfiWebNoWebWorker;
  final store = await LocalStore.open('race.db');
  final api = ApiClient(http.Client(), Uri.base.origin);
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
