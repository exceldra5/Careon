import 'dart:async';
import 'dart:convert';

import 'package:careon_web/src/demo_scenarios.dart';
import 'package:careon_web/src/models/ablation_demo.dart';
import 'package:careon_web/src/api/ablation_session_recovery.dart';
import 'package:http/http.dart' as http;

abstract interface class AblationDemoApi {
  Future<DemoScenarioSuite> listSyntheticScenarios();

  Future<String> createSyntheticSession({
    Map<String, Object?> profile = const <String, Object?>{},
  });

  Future<AblationDemoResponse> sendSyntheticMessage({
    required String sessionId,
    required String message,
  });
}

class AblationDemoApiException implements Exception {
  const AblationDemoApiException(this.code);

  final String code;

  @override
  String toString() => 'AblationDemoApiException($code)';
}

class HttpAblationDemoApi
    implements AblationDemoApi, AblationSessionRecoveryApi {
  HttpAblationDemoApi({
    required this.baseUri,
    http.Client? client,
    this.requestTimeout = const Duration(seconds: 45),
  }) : _client = client ?? http.Client();

  final Uri baseUri;
  final Duration requestTimeout;
  final http.Client _client;

  @override
  Future<DemoScenarioSuite> listSyntheticScenarios() async =>
      DemoScenarioSuite.fromJson(await _get('/api/v1/ablation/scenarios'));

  @override
  Future<String> createSyntheticSession({
    Map<String, Object?> profile = const <String, Object?>{},
  }) async {
    final response = await _post('/api/v1/ablation/sessions', <String, Object?>{
      'synthetic': true,
      'profile': profile,
    });
    final sessionId = response['session_id'];
    if (sessionId is! String || sessionId.isEmpty) {
      throw const AblationDemoApiException('invalid_session_response');
    }
    return sessionId;
  }

  @override
  Future<AblationDemoResponse> sendSyntheticMessage({
    required String sessionId,
    required String message,
  }) async => AblationDemoResponse.fromJson(
    await _post(
      '/api/v1/ablation/sessions/$sessionId/messages',
      <String, Object?>{'synthetic': true, 'message': message},
    ),
  );

  @override
  Future<AblationSessionSnapshot> readSyntheticSession(
    String sessionId,
  ) async => AblationSessionSnapshot.fromJson(
    await _get('/api/v1/ablation/sessions/$sessionId'),
  );

  Future<Map<String, Object?>> _post(
    String path,
    Map<String, Object?> body,
  ) async {
    try {
      final response = await _client
          .post(
            baseUri.resolve(path),
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode(body),
          )
          .timeout(requestTimeout);
      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw AblationDemoApiException('http_${response.statusCode}');
      }
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, Object?>) {
        throw const AblationDemoApiException('invalid_json_response');
      }
      return decoded;
    } on TimeoutException {
      throw const AblationDemoApiException('request_timeout');
    } on http.ClientException {
      throw const AblationDemoApiException('network_unavailable');
    }
  }

  Future<Map<String, Object?>> _get(String path) async {
    try {
      final response = await _client
          .get(baseUri.resolve(path))
          .timeout(requestTimeout);
      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw AblationDemoApiException('http_${response.statusCode}');
      }
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, Object?>) {
        throw const AblationDemoApiException('invalid_json_response');
      }
      return decoded;
    } on TimeoutException {
      throw const AblationDemoApiException('request_timeout');
    } on http.ClientException {
      throw const AblationDemoApiException('network_unavailable');
    }
  }
}
