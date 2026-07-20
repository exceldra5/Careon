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
      'assistant_message': '현재 입력을 안전하게 처리하지 못했습니다.',
      'follow_up_question': null,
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

    await tester.enterText(
      find.byKey(const ValueKey('message-input')),
      'fixture-only input',
    );
    await tester.tap(find.byTooltip('메시지 보내기'));
    await tester.pumpAndSettle();

    expect(api.sendCount, 1);
    expect(find.textContaining('현재 입력을 안전하게 처리하지 못했습니다'), findsOneWidget);
    await tester.ensureVisible(find.text('개발자 상세'));
    await tester.tap(find.text('개발자 상세'));
    await tester.pumpAndSettle();
    expect(find.textContaining('model_unavailable'), findsOneWidget);
    expect(find.textContaining('자가관리'), findsNothing);
    expect(find.textContaining('행동 지침'), findsNothing);
  });
}
