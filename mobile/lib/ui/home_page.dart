import 'dart:math';

import 'package:material_ui/material_ui.dart';

import '../data/catalog.dart';
import '../data/models.dart';
import '../logic/car.dart';
import '../logic/race_controller.dart';
import 'car_viewer.dart';
import 'format.dart';
import 'race/race_view.dart';
import 'race/scenery.dart';

class HomePage extends StatelessWidget {
  const HomePage(this.controller, {super.key});

  final RaceController controller;

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: LayoutBuilder(
        builder: (context, box) => ListenableBuilder(
          listenable: controller,
          builder: (context, _) => PopScope(
            // En carrera, el botón Atrás abandona la vuelta en vez de cerrar la app.
            canPop: !controller.racing,
            onPopInvokedWithResult: (_, _) => controller.abandon(),
            child: _layout(context, box.biggest),
          ),
        ),
      ),
    ),
  );

  /// Vertical, como en el celular: la pista arriba y el menú abajo. En pantallas
  /// anchas van lado a lado. Al correr, la pista ocupa todo.
  Widget _layout(BuildContext context, Size box) {
    final wide = box.width > box.height && box.width >= 640;
    final menuWidth = wide ? (box.width * 0.34).clamp(352.0, 440.0) : box.width;
    final racing = controller.racing;
    return Flex(
      direction: wide ? Axis.horizontal : Axis.vertical,
      children: [
        AnimatedContainer(
          duration: const Duration(milliseconds: 350),
          curve: Curves.easeOut,
          width: wide && !racing ? box.width - menuWidth : box.width,
          height: wide || racing ? box.height : box.height * 0.52,
          child: Stack(
            fit: StackFit.expand,
            children: [
              RaceView(controller),
              if (!racing)
                Positioned(
                  top: 14,
                  right: 14,
                  child: IconButton.filled(
                    onPressed: () => _showGarage(context),
                    tooltip: 'Ver el carro en 3D',
                    icon: const Icon(Icons.view_in_ar),
                  ),
                ),
            ],
          ),
        ),
        Expanded(
          // Conserva su ancho mientras se esconde, para que nada se aplaste.
          child: ClipRect(
            child: OverflowBox(
              alignment: Alignment.topLeft,
              minWidth: menuWidth,
              maxWidth: menuWidth,
              child: _menu(context),
            ),
          ),
        ),
      ],
    );
  }

  Widget _menu(BuildContext context) => Stack(
    children: [
      ListView(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 84),
        children: [
          ..._simulation(context),
          const Divider(height: 32),
          ..._sync(context),
          const Divider(height: 32),
          ..._leaderboard(context),
          ..._localLaps(context),
        ],
      ),
      // Fijo abajo: sigue a la vista al bajar a escoger el circuito.
      if (!controller.racing)
        Positioned(
          left: 16,
          right: 16,
          bottom: 12,
          child: FilledButton.icon(
            onPressed: controller.startRace,
            style: FilledButton.styleFrom(
              minimumSize: const Size.fromHeight(56),
              textStyle: Theme.of(context).textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w900,
                fontStyle: FontStyle.italic,
              ),
            ),
            icon: const Icon(Icons.flag),
            label: const Text('Iniciar / Registrar vuelta'),
          ),
        ),
    ],
  );

  void _showGarage(BuildContext context) => showModalBottomSheet<void>(
    context: context,
    showDragHandle: true,
    isScrollControlled: true,
    // Arrastrar gira el auto; se cierra tocando fuera o desde la barra superior.
    builder: (_) => Padding(
      padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // Más bajo con el celular acostado.
          SizedBox(
            height: min(280, MediaQuery.heightOf(context) * 0.5),
            child: CarViewer(controller.car),
          ),
          Text(controller.car.credit, textAlign: TextAlign.center),
        ],
      ),
    ),
  );

  List<Widget> _simulation(BuildContext context) => [
    _Choices(
      title: 'Escoge tu carro',
      children: [
        for (final car in Car.values)
          _ChoiceCard(
            label: car.label,
            detail: driverName(car.driverId),
            image: 'assets/models/${car.model}.png',
            fit: BoxFit.contain,
            selected: car == controller.car,
            onTap: () => controller.selectCar(car),
          ),
      ],
    ),
    _Choices(
      title: 'Escoge el circuito',
      children: [
        for (final t in tracks)
          _ChoiceCard(
            label: t.name,
            image: 'assets/race/${sceneries[t.id]!.sky}.jpg',
            fit: BoxFit.cover,
            selected: t.id == controller.trackId,
            onTap: () => controller.selectTrack(t.id),
          ),
      ],
    ),
  ];

  List<Widget> _sync(BuildContext context) => [
    Text(
      'Última sincronización: '
      '${controller.lastSync == null ? 'nunca' : formatDate(controller.lastSync!)}',
    ),
    Text('Vueltas pendientes: ${controller.pending}'),
    const SizedBox(height: 8),
    OutlinedButton.icon(
      onPressed: controller.syncing
          ? null
          : () async {
              final messenger = ScaffoldMessenger.of(context);
              final message = await controller.sync();
              messenger.showSnackBar(SnackBar(content: Text(message)));
            },
      icon: const Icon(Icons.sync),
      label: Text(controller.syncing ? 'Sincronizando…' : 'Sincronizar'),
    ),
  ];

  List<Widget> _leaderboard(BuildContext context) => [
    Text('Leaderboard', style: Theme.of(context).textTheme.titleLarge),
    if (controller.board.isEmpty)
      const Padding(
        padding: EdgeInsets.symmetric(vertical: 16),
        child: Text('Todavía no hay vueltas en este circuito.'),
      ),
    for (final row in controller.board)
      ListTile(
        contentPadding: EdgeInsets.zero,
        leading: CircleAvatar(child: Text('${row.position}')),
        title: Text(_carName(row.driverId)),
        subtitle: Text(
          row.provisional
              ? '${formatLap(row.bestLapMs)} · provisional'
              : formatLap(row.bestLapMs),
        ),
        trailing: Text('${row.points} pts'),
      ),
  ];

  List<Widget> _localLaps(BuildContext context) => [
    if (controller.laps.isNotEmpty) ...[
      const Divider(height: 32),
      Text(
        'Vueltas de este teléfono',
        style: Theme.of(context).textTheme.titleLarge,
      ),
    ],
    // shortcut: muestra solo las 20 más recientes; paginar si hace falta el historial completo.
    for (final lap in controller.laps.take(20))
      ListTile(
        dense: true,
        contentPadding: EdgeInsets.zero,
        title: Text('${formatLap(lap.lapMs)} · ${_carName(lap.driverId)}'),
        subtitle: Text(switch (lap.status) {
          SyncStatus.pending => 'Pendiente',
          SyncStatus.synced => 'Sincronizada',
          SyncStatus.rejected => 'Rechazada: ${lap.rejectReason}',
        }),
      ),
  ];
}

/// Nombre del carro, o el del piloto si nadie de esta app lo usa.
String _carName(String driverId) =>
    Car.ofDriver(driverId)?.label ?? driverName(driverId);

class _Choices extends StatelessWidget {
  const _Choices({required this.title, required this.children});

  final String title;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Padding(
        padding: const EdgeInsets.only(top: 16, bottom: 8),
        child: Text(title, style: Theme.of(context).textTheme.titleMedium),
      ),
      Wrap(spacing: 10, runSpacing: 10, children: children),
    ],
  );
}

class _ChoiceCard extends StatelessWidget {
  const _ChoiceCard({
    required this.label,
    required this.image,
    required this.fit,
    required this.selected,
    required this.onTap,
    this.detail,
  });

  final String label, image;
  final String? detail;
  final BoxFit fit;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return Semantics(
      selected: selected,
      button: true,
      child: Material(
        color: colors.surfaceContainerHigh,
        clipBehavior: Clip.antiAlias,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(14),
          side: BorderSide(
            color: selected ? colors.primary : colors.outlineVariant,
            width: selected ? 3 : 1,
          ),
        ),
        child: InkWell(
          onTap: onTap,
          child: SizedBox(
            width: 155,
            child: Column(
              children: [
                Image.asset(
                  image,
                  width: 155,
                  height: 92,
                  fit: fit,
                  cacheWidth: 504,
                  excludeFromSemantics: true,
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(8, 6, 8, 10),
                  child: Column(
                    children: [
                      Text(
                        label,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontWeight: FontWeight.w800),
                      ),
                      if (detail != null)
                        Text(
                          detail!,
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
