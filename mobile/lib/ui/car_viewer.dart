import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import 'package:model_viewer_plus/model_viewer_plus.dart';

import '../logic/car.dart';

/// El carro en 3D, o su imagen fija si el modelo falta o no carga.
class CarViewer extends StatefulWidget {
  const CarViewer(this.car, {super.key});

  final Car car;

  @override
  State<CarViewer> createState() => _CarViewerState();
}

class _CarViewerState extends State<CarViewer> {
  late final _model = 'assets/models/${widget.car.model}.glb';
  bool _show3d = false;

  @override
  void initState() {
    super.initState();
    _checkModel();
  }

  Future<void> _checkModel() async {
    // El visor usa un WebView, que solo existe en estas plataformas.
    if (!kIsWeb &&
        defaultTargetPlatform != TargetPlatform.android &&
        defaultTargetPlatform != TargetPlatform.iOS) {
      return;
    }
    try {
      await rootBundle.load(_model);
      if (mounted) setState(() => _show3d = true);
    } on FlutterError {
      // Falta el archivo: se queda la imagen.
    }
  }

  @override
  Widget build(BuildContext context) {
    if (!_show3d) {
      return Image.asset(
        'assets/models/${widget.car.model}.png',
        semanticLabel: widget.car.label,
      );
    }
    return ModelViewer(
      // En la web, Flutter publica los recursos dentro de otra carpeta assets/.
      src: kIsWeb ? 'assets/$_model' : _model,
      alt: '${widget.car.label} en 3D',
      autoRotate: true,
      cameraOrbit: '45deg 72deg auto',
      relatedJs:
          "document.querySelector('model-viewer')"
          ".addEventListener('error', () => ModelError.postMessage(''));",
      javascriptChannels: {
        JavascriptChannel(
          'ModelError',
          onMessageReceived: (_) {
            if (mounted) setState(() => _show3d = false);
          },
        ),
      },
    );
  }
}
