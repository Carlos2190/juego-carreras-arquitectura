import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';

bool get isPhone => switch (defaultTargetPlatform) {
  TargetPlatform.android || TargetPlatform.iOS => true,
  _ => false,
};

/// En el celular el juego va siempre acostado. El navegador del iPhone no deja
/// bloquear el giro, así que con el celular vertical se gira el contenido.
class Landscape extends StatelessWidget {
  const Landscape(this.child, {super.key});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final media = MediaQuery.of(context);
    final turned = isPhone && media.orientation == Orientation.portrait;
    // Los márgenes del sistema giran con el contenido.
    EdgeInsets turn(EdgeInsets e) =>
        EdgeInsets.fromLTRB(e.top, e.right, e.bottom, e.left);
    return RotatedBox(
      quarterTurns: turned ? 1 : 0,
      child: MediaQuery(
        data: turned
            ? media.copyWith(
                size: media.size.flipped,
                padding: turn(media.padding),
                viewPadding: turn(media.viewPadding),
                viewInsets: turn(media.viewInsets),
              )
            : media,
        child: child,
      ),
    );
  }
}
