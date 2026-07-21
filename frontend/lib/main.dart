import 'package:careon_web/src/api/ablation_demo_api.dart';
import 'package:careon_web/src/api/ablation_session_recovery.dart';
import 'package:careon_web/src/api/vector_inspector_api.dart';
import 'package:careon_web/src/app.dart';
import 'package:careon_web/src/local_cache.dart';
import 'package:flutter/material.dart';

void main() {
  const enableDeveloperTools = bool.fromEnvironment('CAREON_ENABLE_DEV_TOOLS');
  const apiBaseUrl = String.fromEnvironment(
    'CAREON_API_BASE_URL',
    defaultValue: 'http://127.0.0.1:8000',
  );
  final baseUri = Uri.parse(apiBaseUrl);
  final demoApi = HttpAblationDemoApi(baseUri: baseUri);
  const localStore = SharedPreferencesCareonLocalDataStore();
  runApp(
    CareonApp(
      demoApi: demoApi,
      recoveryApi: demoApi,
      checkpointStore: const SharedPreferencesAblationSessionCheckpointStore(),
      localDataStore: localStore,
      vectorInspectorApi: enableDeveloperTools
          ? HttpVectorInspectorApi(baseUri: baseUri)
          : null,
      showStartPage: true,
      enableDeveloperTools: enableDeveloperTools,
    ),
  );
}
