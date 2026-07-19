import 'dart:convert';

import 'package:careon_web/src/models/message_response.dart';
import 'package:http/http.dart' as http;

abstract interface class CareonApi {
  Future<String> createSyntheticSession();

  Future<MessageResponse> sendSyntheticMessage({
    required String sessionId,
    required String message,
  });
}

class CareonApiException implements Exception {
  const CareonApiException(this.code);

  final String code;

  @override
  String toString() => 'CareonApiException($code)';
}

class HttpCareonApi implements CareonApi {
  HttpCareonApi({required this.baseUri, http.Client? client})
    : _client = client ?? http.Client();

  final Uri baseUri;
  final http.Client _client;

  @override
  Future<String> createSyntheticSession() async {
    final response = await _client.post(
      baseUri.resolve('/api/v1/sessions'),
      headers: const {'Content-Type': 'application/json'},
      body: jsonEncode(<String, Object?>{
        'synthetic': true,
        'profile': <String, Object?>{},
      }),
    );
    final body = _decodeObject(response);
    final sessionId = body['session_id'];
    if (sessionId is! String || sessionId.isEmpty) {
      throw const CareonApiException('invalid_session_response');
    }
    return sessionId;
  }

  @override
  Future<MessageResponse> sendSyntheticMessage({
    required String sessionId,
    required String message,
  }) async {
    final response = await _client.post(
      baseUri.resolve('/api/v1/sessions/$sessionId/messages'),
      headers: const {'Content-Type': 'application/json'},
      body: jsonEncode(<String, Object?>{
        'synthetic': true,
        'message': message,
        'pghd': <String, Object?>{},
      }),
    );
    return MessageResponse.fromJson(_decodeObject(response));
  }

  Map<String, Object?> _decodeObject(http.Response response) {
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw CareonApiException('http_${response.statusCode}');
    }
    final decoded = jsonDecode(response.body);
    if (decoded is! Map<String, Object?>) {
      throw const CareonApiException('invalid_json_response');
    }
    return decoded;
  }
}
