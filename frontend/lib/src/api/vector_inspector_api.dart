import 'dart:convert';

import 'package:careon_web/src/api/careon_api.dart';
import 'package:careon_web/src/models/vector_inspector.dart';
import 'package:http/http.dart' as http;

abstract interface class VectorInspectorApi {
  Future<VectorIndexSummary> fetchSummary();

  Future<List<VectorChunk>> fetchChunks();

  Future<VectorSearchResult> search(String query, {double minScore = 0.1});
}

class HttpVectorInspectorApi implements VectorInspectorApi {
  HttpVectorInspectorApi({required this.baseUri, http.Client? client})
    : _client = client ?? http.Client();

  final Uri baseUri;
  final http.Client _client;

  @override
  Future<VectorIndexSummary> fetchSummary() async =>
      VectorIndexSummary.fromJson(
        _decodeObject(
          await _client.get(baseUri.resolve('/api/v1/ablation/vector-db')),
        ),
      );

  @override
  Future<List<VectorChunk>> fetchChunks() async {
    final body = _decodeObject(
      await _client.get(baseUri.resolve('/api/v1/ablation/vector-db/chunks')),
    );
    final chunks = body['chunks'];
    if (chunks is! List<Object?>) {
      throw const FormatException('chunks must be a list');
    }
    return chunks
        .map((item) {
          if (item is! Map<String, Object?>) {
            throw const FormatException('chunk must be a JSON object');
          }
          return VectorChunk.fromJson(item);
        })
        .toList(growable: false);
  }

  @override
  Future<VectorSearchResult> search(
    String query, {
    double minScore = 0.1,
  }) async {
    final response = await _client.post(
      baseUri.resolve('/api/v1/ablation/vector-db/search'),
      headers: const {'Content-Type': 'application/json'},
      body: jsonEncode(<String, Object?>{
        'synthetic': true,
        'query': query,
        'top_k': 5,
        'min_score': minScore,
      }),
    );
    return VectorSearchResult.fromJson(_decodeObject(response));
  }

  Map<String, Object?> _decodeObject(http.Response response) {
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw CareonApiException('http_${response.statusCode}');
    }
    final decoded = jsonDecode(response.body);
    if (decoded is! Map<String, Object?>) {
      throw const FormatException('Response must be a JSON object');
    }
    return decoded;
  }
}
