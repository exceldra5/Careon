import 'package:careon_web/src/api/ablation_demo_api.dart';
import 'package:careon_web/src/app.dart';
import 'package:careon_web/src/demo_scenarios.dart';
import 'package:careon_web/src/models/ablation_demo.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeCareonApi implements AblationDemoApi {
  int sendCount = 0;

  @override
  Future<DemoScenarioSuite> listSyntheticScenarios() async =>
      throw const AblationDemoApiException('not_used');

  @override
  Future<String> createSyntheticSession({
    Map<String, Object?> profile = const <String, Object?>{},
  }) async => '00000000-0000-0000-0000-000000000001';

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
      'candidate_rule_ids': <Object?>[],
      'excluded_rule_ids': <Object?>[],
      'timeline_entry': <String, Object?>{
        'observed_at': '2026-07-20T09:00:00Z',
        'original_text': message,
        'structured_pghd': <String, Object?>{},
        'symptom_onset_text': null,
        'symptom_duration_text': null,
        'explicit_measurements': <Object?>[],
        'certainty': 'uncertain',
        'rule_hits': <Object?>[],
        'status': 'abstain',
        'versions': <String, Object?>{'llm': 'qwen3.5:4b'},
      },
      'action': null,
      'patient_information': <Object?>[],
      'handoff_report': null,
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
  testWidgets('desktop layout keeps chat primary with a calm context rail', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(CareonApp(demoApi: FakeCareonApi()));

    expect(find.byKey(const ValueKey('careon-desktop-shell')), findsOneWidget);
    expect(find.text('건강 변화 상담'), findsOneWidget);
    expect(find.text('대화'), findsOneWidget);
    expect(find.text('CareON이 확인하는 방식'), findsOneWidget);
    expect(find.byKey(const ValueKey('message-input')), findsOneWidget);
  });

  testWidgets('compact layout preserves the chat composer', (tester) async {
    await tester.binding.setSurfaceSize(const Size(390, 844));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(CareonApp(demoApi: FakeCareonApi()));

    expect(find.byKey(const ValueKey('careon-compact-shell')), findsOneWidget);
    expect(find.text('건강 변화 상담'), findsOneWidget);
    expect(find.byKey(const ValueKey('message-input')), findsOneWidget);
  });

  testWidgets(
    'technical abstention ends the chat without exposing developer details',
    (tester) async {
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
      expect(find.text('현재 입력을 안전하게 처리하지 못했습니다.'), findsOneWidget);
      expect(find.text('문진 종료'), findsOneWidget);
      expect(find.text('새 증상 입력'), findsOneWidget);
      expect(find.textContaining('model_unavailable'), findsNothing);

      await tester.tap(find.byTooltip('개발자 모드'));
      await tester.pumpAndSettle();
      expect(find.textContaining('model_unavailable'), findsOneWidget);
      expect(find.textContaining('자가관리'), findsNothing);
      expect(find.textContaining('행동 지침'), findsNothing);
    },
  );
}
