import 'dart:math';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../logic/race_sim.dart';

final _keys = {
  LogicalKeyboardKey.arrowLeft: Control.left,
  LogicalKeyboardKey.keyA: Control.left,
  LogicalKeyboardKey.arrowRight: Control.right,
  LogicalKeyboardKey.keyD: Control.right,
  LogicalKeyboardKey.arrowUp: Control.gas,
  LogicalKeyboardKey.keyW: Control.gas,
  LogicalKeyboardKey.arrowDown: Control.brake,
  LogicalKeyboardKey.keyS: Control.brake,
};

/// Volante y pedales: botones táctiles, y flechas o WASD con teclado.
class RaceControls extends StatefulWidget {
  const RaceControls(this.held, {required this.buttons, super.key});

  final Set<Control> held;

  /// Sin botones, sigue atendiendo el teclado.
  final bool buttons;

  @override
  State<RaceControls> createState() => _RaceControlsState();
}

class _RaceControlsState extends State<RaceControls> {
  @override
  void initState() {
    super.initState();
    HardwareKeyboard.instance.addHandler(_onKey);
  }

  @override
  void dispose() {
    HardwareKeyboard.instance.removeHandler(_onKey);
    super.dispose();
  }

  bool _onKey(KeyEvent event) {
    final control = _keys[event.logicalKey];
    if (control == null) return false;
    _set(control, event is! KeyUpEvent);
    return true;
  }

  void _set(Control control, bool pressed) => setState(
    () => pressed ? widget.held.add(control) : widget.held.remove(control),
  );

  Widget _button(
    Control control,
    IconData icon,
    String label,
    Color color,
    double size,
  ) => Semantics(
    button: true,
    label: label,
    // Listener y no GestureDetector: hay que poder girar y acelerar a la vez.
    child: Listener(
      behavior: HitTestBehavior.opaque,
      onPointerDown: (_) => _set(control, true),
      onPointerUp: (_) => _set(control, false),
      onPointerCancel: (_) => _set(control, false),
      child: Container(
        width: size,
        height: size,
        margin: const EdgeInsets.all(4),
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          color: color.withValues(
            alpha: widget.held.contains(control) ? 0.95 : 0.5,
          ),
          border: Border.all(color: Colors.white70, width: 2),
        ),
        child: Icon(icon, size: size / 2, color: Colors.white),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => !widget.buttons
      ? const SizedBox.shrink()
      : LayoutBuilder(
          // En teléfonos angostos los botones se achican para caber los cuatro.
          builder: (context, box) => _row(min(78, box.maxWidth / 4 - 8)),
        );

  Widget _row(double size) => Row(
    mainAxisAlignment: MainAxisAlignment.spaceBetween,
    crossAxisAlignment: CrossAxisAlignment.end,
    children: [
      _button(
        Control.left,
        Icons.arrow_back,
        'Girar a la izquierda',
        Colors.black,
        size,
      ),
      _button(
        Control.right,
        Icons.arrow_forward,
        'Girar a la derecha',
        Colors.black,
        size,
      ),
      const Spacer(),
      _button(
        Control.brake,
        Icons.remove,
        'Frenar',
        const Color(0xFFD62222),
        size,
      ),
      _button(
        Control.gas,
        Icons.keyboard_double_arrow_up,
        'Acelerar',
        const Color(0xFF159A3E),
        size,
      ),
    ],
  );
}
