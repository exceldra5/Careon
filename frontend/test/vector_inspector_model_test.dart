import 'package:careon_web/src/models/vector_inspector.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('index summary parses readable ablation metadata', () {
    final summary = VectorIndexSummary.fromJson(<String, Object?>{
      'execution_mode': 'ablation',
      'index_id': 'FIXTURE_INDEX_ABLATION',
      'version': 'fixture-v1-ablation',
      'manifest_version': 'fixture-manifest-v1-ablation',
      'embedding_model': 'fixture-embedding-v1',
      'status': 'candidate',
      'chunk_count': 2,
      'document_count': 1,
      'dimensions': 384,
    });

    expect(summary.executionMode, 'ablation');
    expect(summary.embeddingModel, 'fixture-embedding-v1');
    expect(summary.chunkCount, 2);
    expect(summary.dimensions, 384);
  });

  test('chunk parser rejects raw vector fields', () {
    expect(
      () => VectorChunk.fromJson(<String, Object?>{
        'chunk_id': 'CHUNK_001',
        'document_id': 'DOC_001',
        'document_version': 'fixture-v1',
        'document_title': 'Fixture document',
        'locator': 'section-1',
        'source_status': 'approved',
        'clinical_domain': 'fever_infection',
        'applicable_rule_ids': <Object?>['FIXTURE_RULE_001'],
        'review_status': 'approved',
        'text_preview': 'fixture evidence',
        'character_count': 16,
        'dimensions': 384,
        'vector': <Object?>[0.1, 0.2],
      }),
      throwsA(isA<FormatException>()),
    );
  });
}
