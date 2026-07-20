class VectorIndexSummary {
  const VectorIndexSummary({
    required this.executionMode,
    required this.indexId,
    required this.version,
    required this.manifestVersion,
    required this.embeddingModel,
    required this.status,
    required this.chunkCount,
    required this.documentCount,
    required this.dimensions,
  });

  factory VectorIndexSummary.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'execution_mode',
      'index_id',
      'version',
      'manifest_version',
      'embedding_model',
      'status',
      'chunk_count',
      'document_count',
      'dimensions',
    });
    final executionMode = _requiredString(json, 'execution_mode');
    final status = _requiredString(json, 'status');
    if (executionMode != 'ablation' || status != 'candidate') {
      throw const FormatException(
        'Only candidate ablation indexes are supported',
      );
    }
    return VectorIndexSummary(
      executionMode: executionMode,
      indexId: _requiredString(json, 'index_id'),
      version: _requiredString(json, 'version'),
      manifestVersion: _requiredString(json, 'manifest_version'),
      embeddingModel: _requiredString(json, 'embedding_model'),
      status: status,
      chunkCount: _requiredInt(json, 'chunk_count', minimum: 0),
      documentCount: _requiredInt(json, 'document_count', minimum: 0),
      dimensions: _requiredInt(json, 'dimensions', minimum: 1),
    );
  }

  final String executionMode;
  final String indexId;
  final String version;
  final String manifestVersion;
  final String embeddingModel;
  final String status;
  final int chunkCount;
  final int documentCount;
  final int dimensions;
}

class VectorChunk {
  const VectorChunk({
    required this.chunkId,
    required this.documentId,
    required this.documentVersion,
    required this.documentTitle,
    required this.locator,
    required this.sourceStatus,
    required this.clinicalDomain,
    required this.applicableRuleIds,
    required this.reviewStatus,
    required this.textPreview,
    required this.characterCount,
    required this.dimensions,
  });

  factory VectorChunk.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'chunk_id',
      'document_id',
      'document_version',
      'document_title',
      'locator',
      'source_status',
      'clinical_domain',
      'applicable_rule_ids',
      'review_status',
      'text_preview',
      'character_count',
      'dimensions',
    });
    return VectorChunk(
      chunkId: _requiredString(json, 'chunk_id'),
      documentId: _requiredString(json, 'document_id'),
      documentVersion: _requiredString(json, 'document_version'),
      documentTitle: _requiredString(json, 'document_title'),
      locator: _requiredString(json, 'locator'),
      sourceStatus: _requiredString(json, 'source_status'),
      clinicalDomain: _requiredString(json, 'clinical_domain'),
      applicableRuleIds: _stringList(json, 'applicable_rule_ids'),
      reviewStatus: _requiredString(json, 'review_status'),
      textPreview: _requiredString(json, 'text_preview'),
      characterCount: _requiredInt(json, 'character_count', minimum: 0),
      dimensions: _requiredInt(json, 'dimensions', minimum: 1),
    );
  }

  final String chunkId;
  final String documentId;
  final String documentVersion;
  final String documentTitle;
  final String locator;
  final String sourceStatus;
  final String clinicalDomain;
  final List<String> applicableRuleIds;
  final String reviewStatus;
  final String textPreview;
  final int characterCount;
  final int dimensions;
}

class VectorSearchMatch {
  const VectorSearchMatch({
    required this.chunkId,
    required this.documentId,
    required this.documentVersion,
    required this.documentTitle,
    required this.locator,
    required this.clinicalDomain,
    required this.applicableRuleIds,
    required this.reviewStatus,
    required this.textPreview,
    required this.score,
  });

  factory VectorSearchMatch.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'chunk_id',
      'document_id',
      'document_version',
      'document_title',
      'locator',
      'clinical_domain',
      'applicable_rule_ids',
      'review_status',
      'text_preview',
      'score',
    });
    return VectorSearchMatch(
      chunkId: _requiredString(json, 'chunk_id'),
      documentId: _requiredString(json, 'document_id'),
      documentVersion: _requiredString(json, 'document_version'),
      documentTitle: _requiredString(json, 'document_title'),
      locator: _requiredString(json, 'locator'),
      clinicalDomain: _requiredString(json, 'clinical_domain'),
      applicableRuleIds: _stringList(json, 'applicable_rule_ids'),
      reviewStatus: _requiredString(json, 'review_status'),
      textPreview: _requiredString(json, 'text_preview'),
      score: _requiredDouble(json, 'score'),
    );
  }

  final String chunkId;
  final String documentId;
  final String documentVersion;
  final String documentTitle;
  final String locator;
  final String clinicalDomain;
  final List<String> applicableRuleIds;
  final String reviewStatus;
  final String textPreview;
  final double score;
}

class VectorSearchResult {
  const VectorSearchResult({
    required this.executionMode,
    required this.status,
    required this.query,
    required this.matches,
    required this.blockers,
  });

  factory VectorSearchResult.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'execution_mode',
      'status',
      'query',
      'matches',
      'blockers',
    });
    final rawMatches = json['matches'];
    final rawBlockers = json['blockers'];
    if (rawMatches is! List<Object?> || rawBlockers is! List<Object?>) {
      throw const FormatException('Search matches and blockers must be lists');
    }
    if (rawBlockers.any((item) => item is! String)) {
      throw const FormatException('Search blockers must be strings');
    }
    return VectorSearchResult(
      executionMode: _requiredString(json, 'execution_mode'),
      status: _requiredString(json, 'status'),
      query: _requiredString(json, 'query'),
      matches: rawMatches
          .map((item) => VectorSearchMatch.fromJson(_objectMap(item)))
          .toList(growable: false),
      blockers: rawBlockers.cast<String>().toList(growable: false),
    );
  }

  final String executionMode;
  final String status;
  final String query;
  final List<VectorSearchMatch> matches;
  final List<String> blockers;
}

String _requiredString(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! String || value.isEmpty) {
    throw FormatException('$key must be a non-empty string');
  }
  return value;
}

int _requiredInt(
  Map<String, Object?> json,
  String key, {
  required int minimum,
}) {
  final value = json[key];
  if (value is! int || value < minimum) {
    throw FormatException('$key must be at least $minimum');
  }
  return value;
}

double _requiredDouble(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! num || !value.isFinite) {
    throw FormatException('$key must be a finite number');
  }
  return value.toDouble();
}

List<String> _stringList(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! List<Object?> || value.any((item) => item is! String)) {
    throw FormatException('$key must be a string list');
  }
  return value.cast<String>().toList(growable: false);
}

Map<String, Object?> _objectMap(Object? value) {
  if (value is! Map<String, Object?>) {
    throw const FormatException('Expected a JSON object');
  }
  return value;
}

void _rejectUnexpected(Map<String, Object?> json, Set<String> allowed) {
  final unexpected = json.keys.where((key) => !allowed.contains(key));
  if (unexpected.isNotEmpty) {
    throw FormatException('Unexpected fields: ${unexpected.join(', ')}');
  }
}
