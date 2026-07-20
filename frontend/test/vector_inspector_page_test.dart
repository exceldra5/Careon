import 'package:careon_web/src/api/vector_inspector_api.dart';
import 'package:careon_web/src/models/vector_inspector.dart';
import 'package:careon_web/src/vector_inspector_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeVectorInspectorApi implements VectorInspectorApi {
  @override
  Future<VectorIndexSummary> fetchSummary() async => const VectorIndexSummary(
    executionMode: 'ablation',
    indexId: 'FIXTURE_INDEX_ABLATION',
    version: 'fixture-v1-ablation',
    manifestVersion: 'fixture-manifest-v1-ablation',
    embeddingModel: 'fixture-embedding-v1',
    status: 'candidate',
    chunkCount: 1,
    documentCount: 1,
    dimensions: 384,
  );

  @override
  Future<List<VectorChunk>> fetchChunks() async => const <VectorChunk>[
    VectorChunk(
      chunkId: 'CHUNK_001',
      documentId: 'DOC_001',
      documentVersion: 'fixture-v1',
      documentTitle: 'Fixture document',
      locator: 'section-1',
      sourceStatus: 'approved',
      clinicalDomain: 'fever_infection',
      applicableRuleIds: <String>['FIXTURE_RULE_001'],
      reviewStatus: 'approved',
      textPreview: 'fixture evidence preview',
      characterCount: 24,
      dimensions: 384,
    ),
  ];

  @override
  Future<VectorSearchResult> search(
    String query, {
    double minScore = 0.1,
  }) async => VectorSearchResult(
    executionMode: 'ablation',
    status: 'grounded',
    query: query,
    blockers: const <String>[],
    matches: const <VectorSearchMatch>[
      VectorSearchMatch(
        chunkId: 'CHUNK_001',
        documentId: 'DOC_001',
        documentVersion: 'fixture-v1',
        documentTitle: 'Fixture document',
        locator: 'section-1',
        clinicalDomain: 'fever_infection',
        applicableRuleIds: <String>['FIXTURE_RULE_001'],
        reviewStatus: 'approved',
        textPreview: 'fixture evidence preview',
        score: 0.932,
      ),
    ],
  );
}

void main() {
  testWidgets('renders index and chunk metadata without raw vectors', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(home: VectorInspectorPage(api: FakeVectorInspectorApi())),
    );
    await tester.pumpAndSettle();

    expect(find.textContaining('로컬 ablation'), findsOneWidget);
    expect(find.textContaining('fixture-embedding-v1'), findsOneWidget);
    expect(find.textContaining('청크 1개'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('section-1'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('section-1'), findsOneWidget);
    expect(find.text('fixture evidence preview'), findsOneWidget);
    expect(find.textContaining('[0.1'), findsNothing);
  });

  testWidgets('searches synthetic query and renders score and source', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(home: VectorInspectorPage(api: FakeVectorInspectorApi())),
    );
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField), 'fixture query');
    await tester.tap(find.text('검색'));
    await tester.pumpAndSettle();

    await tester.scrollUntilVisible(
      find.textContaining('0.932'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.textContaining('0.932'), findsOneWidget);
    expect(find.textContaining('DOC_001'), findsOneWidget);
    expect(find.textContaining('fixture evidence preview'), findsWidgets);
  });
}
