import 'package:careon_web/src/api/ablation_demo_api.dart';
import 'package:careon_web/src/app.dart';
import 'package:careon_web/src/models/ablation_demo.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeCareonApi implements AblationDemoApi {
  int sendCount = 0;

  @override
  Future<String> createSyntheticSession() async =>
      '00000000-0000-0000-0000-000000000001';

  @override
  Future<AblationDemoResponse> sendSyntheticMessage({
    required String sessionId,
    required String message,
  }) async {
    sendCount += 1;
    return AblationDemoResponse.fromJson(<String, Object?>{
      'execution_mode': 'ablation',
      'synthetic': true,
      'trace_id': '00000000-0000-0000-0000-000000000002',
      'status': 'abstain',
      'extraction': null,
      'missing_fields': <Object?>[],
      'rule_hits': <Object?>[],
      'retrieval_status': 'not_run',
      'matches': <Object?>[],
      'abstention_reason': 'model_unavailable',
      'versions': <String, Object?>{'llm': 'qwen3.5:4b'},
      'notice': 'Synthetic ablation result only',
    });
  }
}

void main() {
  testWidgets('configuration blocked state never renders clinical output', (
    tester,
  ) async {
    final api = FakeCareonApi();
    await tester.pumpWidget(CareonApp(demoApi: api));

    expect(find.text('CareON'), findsOneWidget);
    expect(find.byType(TextField), findsOneWidget);

    await tester.enterText(find.byType(TextField), 'fixture-only input');
    await tester.tap(find.text('보내기'));
    await tester.pumpAndSettle();

    expect(api.sendCount, 1);
    expect(find.textContaining('Ablation 기술 판정 · abstain'), findsOneWidget);
    expect(find.textContaining('model_unavailable'), findsOneWidget);
    expect(find.textContaining('자가관리'), findsNothing);
    expect(find.textContaining('행동 지침'), findsNothing);
  });
}
