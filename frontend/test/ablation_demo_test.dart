import 'package:careon_web/src/api/ablation_demo_api.dart';
import 'package:careon_web/src/app.dart';
import 'package:careon_web/src/models/ablation_demo.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeAblationDemoApi implements AblationDemoApi {
  FakeAblationDemoApi({this.fail = false});

  final bool fail;

  @override
  Future<String> createSyntheticSession() async =>
      '00000000-0000-0000-0000-000000000001';

  @override
  Future<AblationDemoResponse> sendSyntheticMessage({
    required String sessionId,
    required String message,
  }) async {
    if (fail) throw const AblationDemoApiException('network_unavailable');
    return AblationDemoResponse.fromJson(<String, Object?>{
      'execution_mode': 'ablation',
      'synthetic': true,
      'trace_id': '00000000-0000-0000-0000-000000000002',
      'status': 'urgent_evaluation',
      'extraction': <String, Object?>{
        'reported_temperature_celsius': 39.0,
        'fever_present': true,
        'neutropenia_from_cancer_therapy': true,
        'outpatient_febrile_neutropenia_treatment': null,
        'no_defervescence_after_2_to_3_days': null,
        'fever_recurrence_after_defervescence': null,
        'new_infection_signs_present': null,
        'induction_therapy_for_acute_leukemia': null,
        'outpatient_management_planned': null,
      },
      'missing_fields': <Object?>[],
      'rule_hits': <Object?>[
        <String, Object?>{
          'rule_id': 'FN_FEVER_NEUTROPENIA_EVALUATION',
          'rule_version': '0.1-ablation',
        },
      ],
      'retrieval_status': 'grounded',
      'matches': <Object?>[
        <String, Object?>{
          'chunk_id': 'CHUNK_FIXTURE_001',
          'document_id': 'ASCO-IDSA-FN-2018',
          'document_version': 'JOP-14-4-2018',
          'document_title': 'Fixture evidence',
          'locator': 'ASCO-IDSA-FN-2018#REC-1.1',
          'text_preview': 'fixture evidence preview',
          'score': 0.91,
        },
      ],
      'abstention_reason': null,
      'versions': <String, Object?>{
        'extraction': 'fever-infection-extraction-v0.1-ablation',
        'rules': 'fever-infection-v0.1-ablation',
        'llm': 'qwen3.5:4b',
        'embedding': 'ollama/qwen3-embedding:0.6b:384',
      },
      'notice': 'Synthetic ablation result only',
    });
  }
}

void main() {
  testWidgets('renders structured Ollama, rule, and RAG ablation trace', (
    tester,
  ) async {
    await tester.pumpWidget(CareonApp(demoApi: FakeAblationDemoApi()));

    await tester.enterText(find.byType(TextField), '항암치료 중이고 열이 39도예요');
    await tester.tap(find.text('보내기'));
    await tester.pumpAndSettle();

    expect(find.textContaining('Ablation 기술 판정'), findsOneWidget);
    expect(find.textContaining('urgent_evaluation'), findsOneWidget);
    expect(find.textContaining('39.0°C'), findsOneWidget);

    await tester.drag(find.byType(ListView), const Offset(0, -500));
    await tester.pumpAndSettle();
    expect(
      find.textContaining('FN_FEVER_NEUTROPENIA_EVALUATION'),
      findsOneWidget,
    );

    await tester.drag(find.byType(ListView), const Offset(0, -500));
    await tester.pumpAndSettle();
    expect(find.textContaining('ASCO-IDSA-FN-2018#REC-1.1'), findsOneWidget);

    await tester.drag(find.byType(ListView), const Offset(0, -500));
    await tester.pumpAndSettle();
    expect(find.textContaining('qwen3.5:4b'), findsOneWidget);
    expect(find.textContaining('행동 지침'), findsNothing);
  });

  testWidgets('network failure is visible instead of leaving an empty result', (
    tester,
  ) async {
    await tester.pumpWidget(
      CareonApp(demoApi: FakeAblationDemoApi(fail: true)),
    );

    await tester.enterText(find.byType(TextField), '합성 입력');
    await tester.tap(find.text('보내기'));
    await tester.pumpAndSettle();

    expect(find.textContaining('network_unavailable'), findsOneWidget);
  });
}
