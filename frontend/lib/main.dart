import 'package:careon_web/src/api/ablation_demo_api.dart';
import 'package:careon_web/src/api/ablation_session_recovery.dart';
import 'package:careon_web/src/api/vector_inspector_api.dart';
import 'package:careon_web/src/app.dart';
import 'package:flutter/material.dart';

void main() {
  const apiBaseUrl = String.fromEnvironment(
    'CAREON_API_BASE_URL',
    defaultValue: 'http://127.0.0.1:8000',
  );
  final baseUri = Uri.parse(apiBaseUrl);
  final demoApi = HttpAblationDemoApi(baseUri: baseUri);
  runApp(
    CareonApp(
      demoApi: demoApi,
      recoveryApi: demoApi,
      checkpointStore: const SharedPreferencesAblationSessionCheckpointStore(),
      vectorInspectorApi: HttpVectorInspectorApi(baseUri: baseUri),
    ),
  );
}
