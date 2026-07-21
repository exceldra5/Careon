import 'package:careon_web/src/api/ablation_demo_api.dart';
import 'package:careon_web/src/app.dart';
import 'package:careon_web/src/demo_scenarios.dart';
import 'package:careon_web/src/local_cache.dart';
import 'package:careon_web/src/models/ablation_demo.dart';
import 'package:careon_web/src/models/message_response.dart';
import 'package:careon_web/src/pipeline_page.dart';
import 'package:careon_web/src/records_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeCareonApi implements AblationDemoApi {
  int createCount = 0;
  int sendCount = 0;

  @override
  Future<DemoScenarioSuite> listSyntheticScenarios() async =>
      throw const AblationDemoApiException('not_used');

  @override
  Future<String> createSyntheticSession({
    Map<String, Object?> profile = const <String, Object?>{},
  }) async {
    createCount += 1;
    return '00000000-0000-0000-0000-000000000001';
  }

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
  testWidgets('start page introduces CareON before opening the conversation', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      CareonApp(
        demoApi: FakeCareonApi(),
        enableDeveloperTools: false,
        showStartPage: true,
      ),
    );

    expect(find.byKey(const ValueKey('careon-start-page')), findsOneWidget);
    expect(find.text('퇴원 후 건강 변화, 혼자 정리하지 마세요'), findsOneWidget);
    expect(find.text('내원 기록을 참고해요'), findsOneWidget);
    expect(find.text('건강 변화를 대화로 남겨요'), findsOneWidget);
    expect(find.text('필요한 다음 단계를 확인해요'), findsOneWidget);
    expect(find.text('CareON 시작하기'), findsOneWidget);
    for (final forbidden in <String>[
      'ablation',
      '합성',
      '테스트',
      '데모',
      'Vector DB',
    ]) {
      expect(find.textContaining(forbidden), findsNothing);
    }

    await tester.tap(find.text('CareON 시작하기'));
    await tester.pumpAndSettle();

    expect(find.byKey(const ValueKey('careon-start-page')), findsNothing);
    expect(find.byKey(const ValueKey('careon-desktop-shell')), findsOneWidget);
    expect(find.text('안녕하세요. 어떤 증상이나 변화가 있었는지 편하게 말씀해 주세요.'), findsOneWidget);
  });

  testWidgets('compact start page supports 200 percent text scaling', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(390, 844));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      MaterialApp(
        builder: (context, child) => MediaQuery(
          data: MediaQuery.of(
            context,
          ).copyWith(textScaler: const TextScaler.linear(2)),
          child: child!,
        ),
        home: CareonApp(
          demoApi: FakeCareonApi(),
          enableDeveloperTools: false,
          showStartPage: true,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.byKey(const ValueKey('careon-start-page')), findsOneWidget);
    expect(find.text('CareON 시작하기'), findsOneWidget);
  });

  testWidgets('submission mode exposes only patient-facing navigation', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      CareonApp(demoApi: FakeCareonApi(), enableDeveloperTools: false),
    );

    for (final label in <String>[
      '대화',
      '내 기록',
      '이전 대화',
      '의료진 전달',
      'CareON 작동 방식',
    ]) {
      expect(find.text(label), findsOneWidget);
    }
    for (final forbidden in <String>[
      'ablation',
      '합성',
      '테스트',
      '데모',
      '개발자 모드',
      'Vector DB',
    ]) {
      expect(find.textContaining(forbidden), findsNothing);
    }
    expect(find.text('CareON은 의료진의 진단이나 치료를 대신하지 않습니다.'), findsOneWidget);
    expect(find.text('체온이 평소보다 높아요'), findsOneWidget);
  });

  testWidgets('developer tools require an explicit app configuration', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      CareonApp(demoApi: FakeCareonApi(), enableDeveloperTools: true),
    );

    expect(find.text('테스트 시나리오'), findsOneWidget);
    expect(find.text('개발자 모드'), findsOneWidget);
  });

  testWidgets('compact submission shell keeps all product destinations', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(390, 844));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      CareonApp(demoApi: FakeCareonApi(), enableDeveloperTools: false),
    );
    await tester.tap(find.byTooltip('메뉴 열기'));
    await tester.pumpAndSettle();

    expect(find.text('대화'), findsOneWidget);
    expect(find.text('내 기록'), findsOneWidget);
    expect(find.text('이전 대화'), findsOneWidget);
    expect(find.text('의료진 전달'), findsOneWidget);
    expect(find.text('CareON 작동 방식'), findsOneWidget);
    expect(find.text('개발자 모드'), findsNothing);
  });

  testWidgets('submission navigation opens pipeline and handoff pages', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      CareonApp(demoApi: FakeCareonApi(), enableDeveloperTools: false),
    );

    await tester.tap(find.text('CareON 작동 방식'));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('careon-pipeline-page')), findsOneWidget);

    await tester.pageBack();
    await tester.pumpAndSettle();
    await tester.tap(find.text('의료진 전달'));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('careon-handoff-page')), findsOneWidget);
    expect(find.text('아직 생성된 의료진 전달용 요약이 없습니다.'), findsOneWidget);
  });

  testWidgets('pipeline page explains all safety-controlled stages', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      const MaterialApp(home: CareonPipelinePage(latestResponse: null)),
    );

    expect(find.byKey(const ValueKey('careon-pipeline-page')), findsOneWidget);
    for (final stage in <String>[
      '1. 입력 안전 확인',
      '2. 건강 정보 정리',
      '3. 안전 규칙 확인',
      '4. 검토된 근거 검색',
      '5. 이해하기 쉬운 설명',
      '6. 대화·판정 이력 저장',
    ]) {
      expect(find.text(stage), findsOneWidget);
    }
    expect(find.text('추가 질문'), findsOneWidget);
    expect(find.text('승인된 고정 안내'), findsOneWidget);
    expect(find.text('답변 보류 또는 의료진 연결'), findsOneWidget);
    expect(find.text('AI가 임의로 위험도를 결정하지 않습니다.'), findsOneWidget);
  });

  testWidgets(
    'pipeline progress never marks free explanation for urgent flow',
    (tester) async {
      final progress = CareonPipelineProgress.fromDecision(
        status: DecisionStatus.urgentEvaluation,
        retrievalStatus: 'grounded',
        hasReport: true,
      );

      expect(progress.activeBranch, CareonPipelineBranch.fixedGuidance);
      expect(progress.completedStages, contains(CareonPipelineStage.ruleCheck));
      expect(
        progress.completedStages,
        isNot(contains(CareonPipelineStage.explanation)),
      );
      expect(progress.reportReady, isTrue);
    },
  );

  testWidgets('compact pipeline supports 200 percent text scaling', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(390, 844));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      MaterialApp(
        builder: (context, child) => MediaQuery(
          data: MediaQuery.of(
            context,
          ).copyWith(textScaler: const TextScaler.linear(2)),
          child: child!,
        ),
        home: const CareonPipelinePage(latestResponse: null),
      ),
    );
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.text('1. 입력 안전 확인'), findsOneWidget);
    expect(find.text('3. 안전 규칙 확인'), findsOneWidget);
  });

  testWidgets(
    'records use patient-facing labels without changing stored data',
    (tester) async {
      final record = SyntheticVisitRecord(
        id: 'VISIT_TEST',
        title: 'AML 퇴원 후 합성 내원 기록',
        department: '혈액종양내과',
        occurredAt: DateTime.utc(2026, 7, 21),
        profile: const <String, Object?>{'fixture_id': 'VISIT_TEST'},
      );

      await tester.pumpWidget(
        MaterialApp(
          home: CareonRecordsPage(
            conversations: const <CachedConversationSummary>[],
            visitRecords: <SyntheticVisitRecord>[record],
            selectedVisitRecordId: record.id,
          ),
        ),
      );

      expect(record.title, contains('합성'));
      expect(find.text('AML 퇴원 후 내원 기록'), findsOneWidget);
      expect(find.text('기록 추가'), findsOneWidget);
      expect(find.textContaining('합성'), findsNothing);
      expect(find.textContaining('데모'), findsNothing);
      expect(find.text('개인 식별정보는 입력하지 마세요.'), findsOneWidget);
    },
  );

  testWidgets('conversation history shows a readable final status', (
    tester,
  ) async {
    final summary = CachedConversationSummary(
      sessionId: '00000000-0000-0000-0000-000000000001',
      title: '지난 발열 상담',
      createdAt: DateTime.utc(2026, 7, 21, 9),
      updatedAt: DateTime.utc(2026, 7, 21, 9, 1),
      visitRecordId: null,
      finalStatus: 'urgent_evaluation',
    );

    await tester.pumpWidget(
      MaterialApp(
        home: CareonRecordsPage(
          conversations: <CachedConversationSummary>[summary],
          visitRecords: const <SyntheticVisitRecord>[],
          selectedVisitRecordId: null,
          initialTab: 1,
        ),
      ),
    );

    expect(find.text('지난 발열 상담'), findsOneWidget);
    expect(find.textContaining('의료진 확인 필요'), findsOneWidget);
    expect(find.textContaining('urgent_evaluation'), findsNothing);
  });

  testWidgets('empty conversation history offers a new conversation action', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: CareonRecordsPage(
          conversations: <CachedConversationSummary>[],
          visitRecords: <SyntheticVisitRecord>[],
          selectedVisitRecordId: null,
          initialTab: 1,
        ),
      ),
    );

    expect(find.text('아직 저장된 대화가 없습니다.'), findsOneWidget);
    expect(find.text('새 대화 시작'), findsOneWidget);
  });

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
    'technical abstention invites another symptom in the same conversation',
    (tester) async {
      await tester.binding.setSurfaceSize(const Size(1440, 900));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      final api = FakeCareonApi();
      await tester.pumpWidget(
        CareonApp(demoApi: api, enableDeveloperTools: true),
      );

      expect(find.text('CareON'), findsOneWidget);
      expect(find.byType(TextField), findsOneWidget);

      await tester.enterText(
        find.byKey(const ValueKey('message-input')),
        'fixture-only input',
      );
      await tester.tap(find.byTooltip('메시지 보내기'));
      await tester.pumpAndSettle();

      expect(api.sendCount, 1);
      expect(api.createCount, 1);
      expect(find.text('현재 입력을 안전하게 처리하지 못했습니다.'), findsOneWidget);
      expect(find.text('현재 내용 확인 완료'), findsOneWidget);
      expect(find.text('문진 종료'), findsNothing);
      expect(find.text('새 증상 입력'), findsNothing);
      expect(find.text('다른 증상이나 변화가 있다면 같은 대화에서 계속 알려 주세요.'), findsOneWidget);
      expect(
        find.text(
          '아직 확인하지 않은 변화 예: 평소보다 높은 체온 또는 측정한 체온, '
          '숨이 참, 코피·잇몸 출혈·혈뇨·혈변, 반복되는 구토, 가슴 두근거림',
        ),
        findsOneWidget,
      );
      expect(find.textContaining('model_unavailable'), findsNothing);

      await tester.enterText(
        find.byKey(const ValueKey('message-input')),
        '설사도 있어요',
      );
      await tester.tap(find.byTooltip('메시지 보내기'));
      await tester.pumpAndSettle();

      expect(api.sendCount, 2);
      expect(api.createCount, 1);

      await tester.tap(find.byTooltip('개발자 모드'));
      await tester.pumpAndSettle();
      expect(find.textContaining('model_unavailable'), findsNWidgets(2));
      expect(find.textContaining('자가관리'), findsNothing);
      expect(find.textContaining('행동 지침'), findsNothing);
    },
  );
}
