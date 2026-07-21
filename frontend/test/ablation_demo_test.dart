import 'package:careon_web/src/api/ablation_demo_api.dart';
import 'package:careon_web/src/api/ablation_session_recovery.dart';
import 'package:careon_web/src/app.dart';
import 'package:careon_web/src/demo_scenarios.dart';
import 'package:careon_web/src/local_cache.dart';
import 'package:careon_web/src/models/ablation_demo.dart';
import 'package:careon_web/src/models/message_response.dart';
import 'package:careon_web/src/submission_presentation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeConversationApi implements AblationDemoApi {
  FakeConversationApi({
    this.fail = false,
    this.respectVisitNeutropenia = false,
  });

  final bool fail;
  final bool respectVisitNeutropenia;
  final sentMessages = <String>[];
  final sessionIds = <String>[];
  final createdProfiles = <Map<String, Object?>>[];
  var scenarioRequests = 0;

  @override
  Future<DemoScenarioSuite> listSyntheticScenarios() async {
    scenarioRequests += 1;
    return _scenarioSuite();
  }

  @override
  Future<String> createSyntheticSession({
    Map<String, Object?> profile = const <String, Object?>{},
  }) async {
    createdProfiles.add(profile);
    return '00000000-0000-0000-0000-000000000001';
  }

  @override
  Future<AblationDemoResponse> sendSyntheticMessage({
    required String sessionId,
    required String message,
  }) async {
    if (fail) throw const AblationDemoApiException('network_unavailable');
    sentMessages.add(message);
    sessionIds.add(sessionId);
    if (respectVisitNeutropenia &&
        createdProfiles.last['neutropenia_from_cancer_therapy'] == true) {
      return AblationDemoResponse.fromJson(<String, Object?>{
        ..._ruleHitJson(),
        'profile_context': <String, Object?>{
          'fixture_id': createdProfiles.last['fixture_id'],
          'referenced_fields': <Object?>['neutropenia_from_cancer_therapy'],
          'applied_fields': <Object?>['neutropenia_from_cancer_therapy'],
          'notice': '합성 병원 내원 기록의 명시적 호중구 감소 상태를 이번 판정에 적용했습니다.',
        },
      });
    }
    return AblationDemoResponse.fromJson(
      sentMessages.length == 1 ? _needsInfoJson() : _ruleHitJson(),
    );
  }
}

class FakeCheckpointStore implements AblationSessionCheckpointStore {
  FakeCheckpointStore(this.sessionId);

  String? sessionId;

  @override
  Future<void> clear() async => sessionId = null;

  @override
  Future<String?> read() async => sessionId;

  @override
  Future<void> write(String value) async => sessionId = value;
}

class FakeCareonLocalDataStore implements CareonLocalDataStore {
  FakeCareonLocalDataStore({
    this.conversations = const <CachedConversationSummary>[],
    this.visitRecords = const <SyntheticVisitRecord>[],
    this.selectedVisitRecordId,
  });

  List<CachedConversationSummary> conversations;
  List<SyntheticVisitRecord> visitRecords;
  String? selectedVisitRecordId;

  @override
  Future<List<CachedConversationSummary>> readConversationSummaries() async =>
      conversations;

  @override
  Future<String?> readSelectedVisitRecordId() async => selectedVisitRecordId;

  @override
  Future<List<SyntheticVisitRecord>> readVisitRecords() async => visitRecords;

  @override
  Future<void> upsertConversationSummary(
    CachedConversationSummary summary,
  ) async {
    conversations = <CachedConversationSummary>[
      summary,
      ...conversations.where((item) => item.sessionId != summary.sessionId),
    ];
  }

  @override
  Future<void> writeSelectedVisitRecordId(String visitRecordId) async {
    selectedVisitRecordId = visitRecordId;
  }

  @override
  Future<void> writeVisitRecords(List<SyntheticVisitRecord> records) async {
    visitRecords = records;
  }
}

class FakeRecoveryApi implements AblationSessionRecoveryApi {
  @override
  Future<AblationSessionSnapshot> readSyntheticSession(
    String sessionId,
  ) async => AblationSessionSnapshot.fromJson(<String, Object?>{
    'session_id': sessionId,
    'synthetic': true,
    'profile': <String, Object?>{},
    'created_at': '2026-07-20T09:00:00Z',
    'turns': <Object?>[
      <String, Object?>{
        'message_id': '00000000-0000-0000-0000-000000000010',
        'trace_id': '00000000-0000-0000-0000-000000000002',
        'request': <String, Object?>{'synthetic': true, 'message': '열이 39도예요'},
        'response': _needsInfoJson(),
        'created_at': '2026-07-20T09:00:00Z',
      },
      <String, Object?>{
        'message_id': '00000000-0000-0000-0000-000000000011',
        'trace_id': '00000000-0000-0000-0000-000000000003',
        'request': <String, Object?>{'synthetic': true, 'message': '네'},
        'response': _ruleHitJson(),
        'created_at': '2026-07-20T09:01:00Z',
      },
    ],
  });
}

class CaptureOnlyConversationApi implements AblationDemoApi {
  @override
  Future<DemoScenarioSuite> listSyntheticScenarios() async => _scenarioSuite();

  @override
  Future<String> createSyntheticSession({
    Map<String, Object?> profile = const <String, Object?>{},
  }) async => '00000000-0000-0000-0000-000000000011';

  @override
  Future<AblationDemoResponse> sendSyntheticMessage({
    required String sessionId,
    required String message,
  }) async => AblationDemoResponse.fromJson(<String, Object?>{
    ..._baseJson(
      traceId: '00000000-0000-0000-0000-000000000012',
      status: 'abstain',
      assistantMessage: '호흡기 증상을 기록했지만 이 영역의 검토된 안전 규칙과 근거 검색은 아직 구성되지 않았습니다.',
      followUpQuestion: null,
      ruleHits: <Object?>[],
      action: null,
    ),
    'extraction': <String, Object?>{
      ..._emptyExtractionJson(),
      'dyspnea_present': true,
      'cough_present': true,
    },
    'abstention_reason': 'clinical_domain_not_configured',
  });
}

class TimeoutConversationApi implements AblationDemoApi {
  @override
  Future<DemoScenarioSuite> listSyntheticScenarios() async => _scenarioSuite();

  @override
  Future<String> createSyntheticSession({
    Map<String, Object?> profile = const <String, Object?>{},
  }) async => '00000000-0000-0000-0000-000000000031';

  @override
  Future<AblationDemoResponse> sendSyntheticMessage({
    required String sessionId,
    required String message,
  }) async => throw const AblationDemoApiException('request_timeout');
}

class SelfCareConversationApi implements AblationDemoApi {
  @override
  Future<DemoScenarioSuite> listSyntheticScenarios() async => _scenarioSuite();

  @override
  Future<String> createSyntheticSession({
    Map<String, Object?> profile = const <String, Object?>{},
  }) async => '00000000-0000-0000-0000-000000000021';

  @override
  Future<AblationDemoResponse> sendSyntheticMessage({
    required String sessionId,
    required String message,
  }) async {
    const ruleHits = <Object?>[
      <String, Object?>{
        'rule_id': 'FIXTURE_FATIGUE_SELF_CARE',
        'rule_version': 'fixture-v1-ablation',
      },
    ];
    return AblationDemoResponse.fromJson(<String, Object?>{
      ..._baseJson(
        traceId: '00000000-0000-0000-0000-000000000022',
        status: 'self_care',
        assistantMessage: '근거에 따라 증상을 관찰해 주세요',
        followUpQuestion: null,
        ruleHits: ruleHits,
        action: <String, Object?>{
          'message_id': 'FIXTURE_FATIGUE_SELF_CARE_ACTION',
          'urgency': 'routine',
          'title': '근거에 따라 증상을 관찰해 주세요',
          'steps': <Object?>['증상 변화를 기록해 주세요.'],
          'source_refs': <Object?>[
            'GRANROTH-AML-SURVIVORSHIP-2022#LATE-EFFECTS-FATIGUE',
          ],
        },
      ),
      'extraction': <String, Object?>{
        ..._emptyExtractionJson(),
        'fatigue_score': 3,
      },
      'timeline_entry': _timelineEntryJson(
        status: 'self_care',
        ruleHits: ruleHits,
        originalText: message,
      ),
      'patient_information': <Object?>[
        <String, Object?>{
          'information_id': 'FIXTURE_FATIGUE_INFORMATION',
          'title': '피로 변화를 살펴보는 이유',
          'body': '검토된 합성 근거에 연결된 환자 안내입니다.',
          'source_ref': 'GRANROTH-AML-SURVIVORSHIP-2022#LATE-EFFECTS-FATIGUE',
          'document_title': 'Synthetic reviewed fatigue evidence',
          'locator': 'GRANROTH-AML-SURVIVORSHIP-2022#LATE-EFFECTS-FATIGUE',
        },
      ],
      'retrieval_status': 'grounded',
      'abstention_reason': null,
    });
  }
}

class OutOfScopeConversationApi implements AblationDemoApi {
  var sessionCounter = 0;
  final sessionIds = <String>[];
  final sentMessages = <String>[];

  @override
  Future<DemoScenarioSuite> listSyntheticScenarios() async => _scenarioSuite();

  @override
  Future<String> createSyntheticSession({
    Map<String, Object?> profile = const <String, Object?>{},
  }) async {
    sessionCounter += 1;
    return '00000000-0000-0000-0000-${sessionCounter.toString().padLeft(12, '0')}';
  }

  @override
  Future<AblationDemoResponse> sendSyntheticMessage({
    required String sessionId,
    required String message,
  }) async {
    sessionIds.add(sessionId);
    sentMessages.add(message);
    if (sentMessages.length > 1) {
      return AblationDemoResponse.fromJson(_needsInfoJson());
    }
    return AblationDemoResponse.fromJson(<String, Object?>{
      ..._baseJson(
        traceId: '00000000-0000-0000-0000-000000000099',
        status: 'abstain',
        assistantMessage:
            '말씀하신 내용만으로는 AML 퇴원 후 CareON이 확인하는 증상 범위와 관련이 있는지 판단하기 어렵습니다. 다른 증상이나 변화를 입력해 주세요.',
        followUpQuestion: null,
        ruleHits: <Object?>[],
        action: null,
      ),
      'extraction': _emptyExtractionJson(),
      'abstention_reason': 'out_of_scope',
      'candidate_rule_ids': <Object?>[],
      'excluded_rule_ids': <Object?>[],
    });
  }
}

Map<String, Object?> _emptyExtractionJson() => <String, Object?>{
  'symptom_onset_text': null,
  'symptom_duration_text': null,
  'reported_temperature_celsius': null,
  'fever_present': null,
  'neutropenia_from_cancer_therapy': null,
  'outpatient_febrile_neutropenia_treatment': null,
  'no_defervescence_after_2_to_3_days': null,
  'fever_recurrence_after_defervescence': null,
  'new_infection_signs_present': null,
  'induction_therapy_for_acute_leukemia': null,
  'outpatient_management_planned': null,
  'dyspnea_present': null,
  'cough_present': null,
  'epistaxis_present': null,
  'gingival_bleeding_present': null,
  'increased_bruising_present': null,
  'hematuria_present': null,
  'hematochezia_present': null,
  'petechiae_present': null,
  'diarrhea_present': null,
  'vomiting_present': null,
  'nausea_present': null,
  'palpitations_present': null,
  'fatigue_score': null,
  'stem_cell_transplant_recipient': null,
  'oral_pain_present': null,
  'oral_ulcer_present': null,
  'dry_mouth_present': null,
  'rash_present': null,
  'pruritus_present': null,
};

DemoScenarioSuite _scenarioSuite() =>
    DemoScenarioSuite.fromJson(<String, Object?>{
      'suite_version': 'multi-pghd-v0.2-ablation',
      'snapshot_hash':
          'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
      'synthetic_profile': <String, Object?>{
        'fixture_id': 'PROFILE_MULTI_PGHD_001',
        'age_years': 54,
        'eln_risk_group': 'adverse',
        'mrd_status': 'positive',
        'stem_cell_transplant_received': false,
        'central_venous_catheter_present': true,
        'neutropenia_from_cancer_therapy': true,
        'latest_blood_test_date': '2026-07-18',
        'anc': <String, Object?>{'value': 0.3, 'unit': '10^9/L'},
        'platelet': <String, Object?>{'value': 42.0, 'unit': '10^9/L'},
        'discharge_date': '2026-07-17',
        'next_outpatient_date': '2026-07-22',
      },
      'scenarios': <Object?>[
        <String, Object?>{
          'scenario_id': 'fever-neutropenia-two-turn',
          'scenario_group': 'fever_infection_regression',
          'title': '발열과 호중구 감소 · 2턴',
          'category': '추가 문진',
          'description': '발열 입력 뒤 호중구 감소 여부를 답하는 기본 대화입니다.',
          'pghd_domains': <Object?>['fever_infection'],
          'support_level': 'rule_rag',
          'synthetic': true,
          'messages': <Object?>['열이 39도예요', '네'],
          'expected_status': 'urgent_evaluation',
          'expected_rule_ids': <Object?>['FN_FEVER_NEUTROPENIA_EVALUATION'],
          'expected_source_refs': <Object?>['ASCO-IDSA-FN-2018#REC-1.1'],
          'expected_missing_fields': <Object?>[],
          'expected_retrieval_status': 'grounded',
          'expected_report': true,
          'expected_flow': '추가 문진 → 즉시 평가 고정 안내',
          'clinical_review_status': 'technical_only',
          'expected_extraction': <String, Object?>{
            'reported_temperature_celsius': 39.0,
            'fever_present': true,
            'neutropenia_from_cancer_therapy': true,
          },
        },
      ],
    });

Map<String, Object?> _baseJson({
  required String traceId,
  required String status,
  required String assistantMessage,
  required Object? followUpQuestion,
  required List<Object?> ruleHits,
  required Object? action,
}) => <String, Object?>{
  'execution_mode': 'ablation',
  'synthetic': true,
  'trace_id': traceId,
  'status': status,
  'extraction': <String, Object?>{
    'reported_temperature_celsius': 39.0,
    'fever_present': true,
    'neutropenia_from_cancer_therapy': status == 'urgent_evaluation'
        ? true
        : null,
    'outpatient_febrile_neutropenia_treatment': null,
    'no_defervescence_after_2_to_3_days': null,
    'fever_recurrence_after_defervescence': null,
    'new_infection_signs_present': null,
    'induction_therapy_for_acute_leukemia': null,
    'outpatient_management_planned': null,
  },
  'missing_fields': status == 'needs_info'
      ? <Object?>['neutropenia_from_cancer_therapy']
      : <Object?>[],
  'candidate_rule_ids': status == 'needs_info'
      ? <Object?>[
          'FN_FEVER_NEUTROPENIA_EVALUATION',
          'FN_ACUTE_LEUKEMIA_INDUCTION_OUTPATIENT_REVIEW',
        ]
      : <Object?>['FN_FEVER_NEUTROPENIA_EVALUATION'],
  'excluded_rule_ids': status == 'needs_info'
      ? <Object?>[
          'FN_OUTPATIENT_PERSISTENT_FEVER',
          'FN_OUTPATIENT_FEVER_RECURRENCE',
          'FN_OUTPATIENT_NEW_INFECTION_SIGNS',
        ]
      : <Object?>[],
  'rule_hits': ruleHits,
  'timeline_entry': _timelineEntryJson(
    status: status,
    ruleHits: ruleHits,
    originalText: status == 'needs_info' ? '열이 39도예요' : '네',
  ),
  'action': action,
  'patient_information': status == 'urgent_evaluation'
      ? <Object?>[
          <String, Object?>{
            'information_id': 'FN_FEVER_NEUTROPENIA_WHY_ABLATION',
            'title': '왜 빠른 평가가 필요한가요?',
            'body': '항암치료 관련 호중구 감소 상태의 발열은 감염 평가가 필요한 신호입니다.',
            'source_ref': 'ASCO-IDSA-FN-2018#REC-1.1',
            'document_title': 'ASCO-IDSA Fever and Neutropenia Guideline',
            'locator': 'ASCO-IDSA-FN-2018#REC-1.1',
          },
        ]
      : <Object?>[],
  'handoff_report': status == 'urgent_evaluation'
      ? <String, Object?>{
          'report_id': traceId,
          'status': 'urgent_evaluation',
          'title': '의료진 전달용 합성 요약',
          'confirmed_facts': <Object?>[
            '체온 39.0°C',
            '발열이 있다고 입력함',
            '항암치료 관련 호중구 감소가 있다고 응답함',
          ],
          'conversation': <Object?>['열이 39도예요', '네'],
          'patient_profile': <String, Object?>{},
          'timeline': <Object?>[
            _timelineEntryJson(
              status: 'needs_info',
              ruleHits: <Object?>[],
              originalText: '열이 39도예요',
            ),
            _timelineEntryJson(
              status: 'urgent_evaluation',
              ruleHits: ruleHits,
              originalText: '네',
            ),
          ],
          'risk_history': <Object?>[
            <String, Object?>{
              'observed_at': '2026-07-20T09:00:00Z',
              'status': 'needs_info',
              'rule_hits': <Object?>[],
            },
            <String, Object?>{
              'observed_at': '2026-07-20T09:01:00Z',
              'status': 'urgent_evaluation',
              'rule_hits': ruleHits,
            },
          ],
          'applied_rules': ruleHits,
          'next_steps': <Object?>['담당 혈액종양내과 또는 항암치료팀에 지금 연락하세요.'],
          'retrieval_status': 'grounded',
          'evidence': <Object?>[
            <String, Object?>{
              'document_title': 'ASCO-IDSA Fever and Neutropenia Guideline',
              'locator': 'ASCO-IDSA-FN-2018#REC-1.1',
            },
          ],
          'versions': <String, Object?>{
            'extraction': 'fever-infection-extraction-v0.1-ablation',
            'rules': 'fever-infection-v0.1-ablation',
            'llm': 'qwen3.5:4b',
            'embedding': 'ollama/qwen3-embedding:0.6b:384',
          },
          'markdown': '# 의료진 전달용 합성 요약\n\n## 확인된 내용\n- 체온 39.0°C',
          'notice': '합성 ablation 보고서이며 진단을 대신하지 않습니다.',
        }
      : null,
  'retrieval_status': status == 'urgent_evaluation' ? 'grounded' : 'not_run',
  'matches': status == 'urgent_evaluation'
      ? <Object?>[
          <String, Object?>{
            'chunk_id': 'CHUNK_FIXTURE_001',
            'document_id': 'ASCO-IDSA-FN-2018',
            'document_version': 'JOP-14-4-2018',
            'document_title': 'Fixture evidence',
            'locator': 'ASCO-IDSA-FN-2018#REC-1.1',
            'clinical_domain': 'fever_infection',
            'applicable_rule_ids': <Object?>['FN_FEVER_NEUTROPENIA_EVALUATION'],
            'review_status': 'approved',
            'text_preview': 'fixture evidence preview',
            'score': 0.91,
          },
        ]
      : <Object?>[],
  'abstention_reason': null,
  'versions': <String, Object?>{
    'conversation_policy': 'finite-rule-pruning-v0.1',
    'extraction': 'fever-infection-extraction-v0.1-ablation',
    'rules': 'fever-infection-v0.1-ablation',
    'llm': 'qwen3.5:4b',
    'embedding': 'ollama/qwen3-embedding:0.6b:384',
  },
  'assistant_message': assistantMessage,
  'follow_up_question': followUpQuestion,
  'notice': 'Synthetic ablation result only',
};

Map<String, Object?> _timelineEntryJson({
  required String status,
  required List<Object?> ruleHits,
  required String originalText,
}) => <String, Object?>{
  'observed_at': status == 'needs_info'
      ? '2026-07-20T09:00:00Z'
      : '2026-07-20T09:01:00Z',
  'original_text': originalText,
  'structured_pghd': <String, Object?>{
    'reported_temperature_celsius': 39.0,
    'fever_present': true,
  },
  'symptom_onset_text': null,
  'symptom_duration_text': null,
  'explicit_measurements': <Object?>[
    <String, Object?>{
      'name': 'reported_temperature',
      'value': 39.0,
      'unit': '°C',
    },
  ],
  'certainty': 'confirmed',
  'rule_hits': ruleHits,
  'status': status,
  'versions': <String, Object?>{
    'extraction': 'fever-infection-extraction-v0.1-ablation',
    'rules': 'fever-infection-v0.1-ablation',
    'llm': 'qwen3.5:4b',
    'embedding': 'ollama/qwen3-embedding:0.6b:384',
  },
};

Map<String, Object?> _needsInfoJson() => _baseJson(
  traceId: '00000000-0000-0000-0000-000000000002',
  status: 'needs_info',
  assistantMessage: '입력 내용을 확인했습니다. 아래 질문에 답해 주세요.',
  followUpQuestion: <String, Object?>{
    'field': 'neutropenia_from_cancer_therapy',
    'text': '항암치료와 관련된 호중구 감소가 있다고 들으셨나요?',
    'answer_type': 'yes_no',
  },
  ruleHits: <Object?>[],
  action: null,
);

Map<String, Object?> _ruleHitJson() => _baseJson(
  traceId: '00000000-0000-0000-0000-000000000003',
  status: 'urgent_evaluation',
  assistantMessage: '입력된 합성 정보가 사전에 정의된 안전 규칙과 일치했습니다.',
  followUpQuestion: null,
  ruleHits: <Object?>[
    <String, Object?>{
      'rule_id': 'FN_FEVER_NEUTROPENIA_EVALUATION',
      'rule_version': '0.1-ablation',
    },
  ],
  action: <String, Object?>{
    'message_id': 'FN_URGENT_EVALUATION_ABLATION',
    'urgency': 'immediate',
    'title': '지금 의료진의 평가를 받으세요',
    'steps': <Object?>[
      '담당 혈액종양내과 또는 항암치료팀에 지금 연락하세요.',
      '치료기관의 안내에 따라 진료실·응급실·병원 부서에서 평가를 받으세요.',
    ],
    'source_refs': <Object?>[
      'ASCO-IDSA-FN-2018#REC-1.1',
      'ASCO-IDSA-FN-2018#REC-4.1',
    ],
  },
);

void main() {
  test(
    'additional symptom examples exclude recorded symptoms and follow safety priority',
    () {
      final extraction = AblationExtraction.fromJson(<String, Object?>{
        ..._emptyExtractionJson(),
        'diarrhea_present': true,
        'nausea_present': true,
        'fatigue_score': 7,
      });

      expect(additionalSymptomExamples(extraction), <String>[
        '평소보다 높은 체온 또는 측정한 체온',
        '숨이 참',
        '코피·잇몸 출혈·혈뇨·혈변',
        '반복되는 구토',
        '가슴 두근거림',
      ]);
    },
  );

  test(
    'additional symptom examples also exclude symptoms answered as absent',
    () {
      final extraction = AblationExtraction.fromJson(<String, Object?>{
        ..._emptyExtractionJson(),
        'fever_present': false,
        'dyspnea_present': false,
        'epistaxis_present': false,
        'vomiting_present': false,
        'palpitations_present': false,
      });

      expect(additionalSymptomExamples(extraction), <String>[
        '입안 통증이나 구강 궤양',
        '새로 생긴 발진',
        '심한 피로',
        '설사',
        '구역감',
      ]);
    },
  );

  test('parses a zero-to-ten follow-up question', () {
    final question = FollowUpQuestion.fromJson(<String, Object?>{
      'field': 'fatigue_score',
      'text': '현재 피로 정도를 0~10점으로 알려 주세요.',
      'answer_type': 'scale_0_10',
    });

    expect(question.field, 'fatigue_score');
    expect(question.answerType, 'scale_0_10');
  });

  test('parses a persisted synthetic session snapshot', () async {
    final snapshot = await FakeRecoveryApi().readSyntheticSession(
      '00000000-0000-0000-0000-000000000001',
    );

    expect(snapshot.turns, hasLength(2));
    expect(snapshot.turns.last.response.handoffReport, isNotNull);
  });

  test('parses the hospital visit context referenced by the backend', () {
    final response = AblationDemoResponse.fromJson(<String, Object?>{
      ..._needsInfoJson(),
      'profile_context': <String, Object?>{
        'fixture_id': 'VISIT_AML_20260718',
        'referenced_fields': <Object?>['latest_blood_test_date', 'anc'],
        'applied_fields': <Object?>['neutropenia_from_cancer_therapy'],
        'notice': '합성 병원 내원 기록을 대화 문맥으로 참고했습니다.',
      },
    });

    expect(response.profileContext?.fixtureId, 'VISIT_AML_20260718');
    expect(response.profileContext?.referencedFields, contains('anc'));
    expect(response.profileContext?.appliedFields, <String>[
      'neutropenia_from_cancer_therapy',
    ]);
  });

  test('parses the versioned shared scenario API contract', () {
    final suite = _scenarioSuite();

    expect(suite.suiteVersion, 'multi-pghd-v0.2-ablation');
    expect(suite.syntheticProfile['fixture_id'], 'PROFILE_MULTI_PGHD_001');
    expect(suite.syntheticProfile['age_years'], 54);
    expect(suite.scenarios.single.pghdDomains, <String>['fever_infection']);
    expect(
      suite.scenarios.single.expectedStatus,
      DecisionStatus.urgentEvaluation,
    );
    expect(suite.scenarios.single.expectedReport, isTrue);
  });

  testWidgets(
    'shows captured non-fever PGHD as record-only without fever advice',
    (tester) async {
      await tester.pumpWidget(CareonApp(demoApi: CaptureOnlyConversationApi()));

      await tester.enterText(
        find.byKey(const ValueKey('message-input')),
        '숨이 차고 기침이 나요',
      );
      await tester.tap(find.byTooltip('메시지 보내기'));
      await tester.pumpAndSettle();

      expect(find.text('호흡곤란이 있다고 입력함'), findsOneWidget);
      expect(find.text('기침이 있다고 입력함'), findsOneWidget);
      expect(find.text('기록 완료 · 안전 규칙 검토 대기'), findsOneWidget);
      expect(find.text('현재 내용 확인 완료'), findsOneWidget);
      expect(find.text('다른 증상이나 변화가 있다면 같은 대화에서 계속 알려 주세요.'), findsOneWidget);
      expect(
        find.text(
          '아직 확인하지 않은 변화 예: 평소보다 높은 체온 또는 측정한 체온, '
          '코피·잇몸 출혈·혈뇨·혈변, 반복되는 구토, 가슴 두근거림, '
          '입안 통증이나 구강 궤양',
        ),
        findsOneWidget,
      );
      expect(find.text('새 증상 입력'), findsNothing);
      expect(find.textContaining('호중구 감소'), findsNothing);
      expect(find.textContaining('근거에서 확인한 정보'), findsNothing);
    },
  );

  testWidgets(
    'shows calm grounded self-care information and keeps the same conversation open',
    (tester) async {
      await tester.pumpWidget(CareonApp(demoApi: SelfCareConversationApi()));

      await tester.enterText(
        find.byKey(const ValueKey('message-input')),
        '피로도는 3점이에요',
      );
      await tester.tap(find.byTooltip('메시지 보내기'));
      await tester.pumpAndSettle();

      expect(find.text('근거에 따른 대처 방법'), findsOneWidget);
      expect(find.text('근거에 따라 증상을 관찰해 주세요'), findsOneWidget);
      expect(find.text('근거에서 확인한 정보'), findsOneWidget);
      expect(find.text('피로 변화를 살펴보는 이유'), findsOneWidget);
      expect(find.text('다른 증상이나 변화가 있다면 같은 대화에서 계속 알려 주세요.'), findsOneWidget);
      expect(find.text('지금 해야 할 일'), findsNothing);
      expect(find.text('의료진 전달용 요약'), findsNothing);
    },
  );

  testWidgets(
    'out-of-scope input invites another symptom in the same session',
    (tester) async {
      final api = OutOfScopeConversationApi();
      await tester.pumpWidget(CareonApp(demoApi: api));

      await tester.enterText(
        find.byKey(const ValueKey('message-input')),
        '두통이 있어',
      );
      await tester.tap(find.byTooltip('메시지 보내기'));
      await tester.pumpAndSettle();

      expect(find.text('추가 증상 확인'), findsOneWidget);
      expect(find.textContaining('판단하기 어렵습니다'), findsOneWidget);
      expect(find.textContaining('다른 증상이나 변화'), findsOneWidget);
      expect(find.text('문진 종료'), findsNothing);
      expect(find.text('새 증상 입력'), findsNothing);

      await tester.enterText(
        find.byKey(const ValueKey('message-input')),
        '열이 39도예요',
      );
      await tester.tap(find.byTooltip('메시지 보내기'));
      await tester.pumpAndSettle();

      expect(find.text('항암치료와 관련된 호중구 감소가 있다고 들으셨나요?'), findsOneWidget);
      expect(api.sessionIds, hasLength(2));
      expect(api.sessionIds.toSet(), hasLength(1));
    },
  );

  testWidgets('keeps a multi-turn patient-like conversation', (tester) async {
    final api = FakeConversationApi();
    await tester.pumpWidget(CareonApp(demoApi: api));

    expect(find.textContaining('어떤 증상이나 변화가 있었는지'), findsOneWidget);
    expect(find.text('CareON은 의료진의 진단이나 치료를 대신하지 않습니다.'), findsOneWidget);

    await tester.enterText(
      find.byKey(const ValueKey('message-input')),
      '열이 39도예요',
    );
    await tester.tap(find.byTooltip('메시지 보내기'));
    await tester.pumpAndSettle();

    expect(find.text('열이 39도예요'), findsOneWidget);
    expect(find.text('추가로 확인할 내용이 있어요.'), findsOneWidget);
    expect(find.text('항암치료와 관련된 호중구 감소가 있다고 들으셨나요?'), findsOneWidget);
    expect(find.text('neutropenia_from_cancer_therapy'), findsNothing);
    expect(find.textContaining('qwen3.5:4b'), findsNothing);
    expect(
      tester
          .widget<TextField>(find.byKey(const ValueKey('message-input')))
          .controller
          ?.text,
      isEmpty,
    );

    await tester.enterText(find.byKey(const ValueKey('message-input')), '네');
    await tester.tap(find.byTooltip('메시지 보내기'));
    await tester.pumpAndSettle();

    expect(api.sentMessages, <String>['열이 39도예요', '네']);
    expect(api.sessionIds.toSet(), hasLength(1));
    expect(find.text('지금 해야 할 일'), findsOneWidget);
    expect(find.text('지금 의료진의 평가를 받으세요'), findsOneWidget);
    expect(find.text('담당 혈액종양내과 또는 항암치료팀에 지금 연락하세요.'), findsOneWidget);
    expect(find.text('치료기관의 안내에 따라 진료실·응급실·병원 부서에서 평가를 받으세요.'), findsOneWidget);
    expect(find.text('왜 빠른 평가가 필요한가요?'), findsOneWidget);
    expect(find.textContaining('감염 평가가 필요한 신호'), findsOneWidget);
    expect(find.text('의료진 전달용 요약'), findsOneWidget);
    expect(find.text('자동 생성됨'), findsOneWidget);

    await tester.drag(find.byType(ListView), const Offset(0, 1000));
    await tester.pumpAndSettle();
    expect(find.text('열이 39도예요'), findsOneWidget);
  });

  testWidgets(
    'loads shared scenarios from the API and advances scripted messages',
    (tester) async {
      await tester.binding.setSurfaceSize(const Size(1440, 900));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      final api = FakeConversationApi();
      await tester.pumpWidget(
        CareonApp(demoApi: api, enableDeveloperTools: true),
      );

      await tester.tap(find.byTooltip('테스트 시나리오'));
      await tester.pumpAndSettle();
      expect(api.scenarioRequests, 1);
      expect(find.text('채팅 테스트 시나리오'), findsOneWidget);
      await tester.scrollUntilVisible(
        find.text('발열과 호중구 감소 · 2턴'),
        300,
        scrollable: find.byType(Scrollable).last,
      );
      expect(find.text('발열과 호중구 감소 · 2턴'), findsOneWidget);

      await tester.tap(find.text('발열과 호중구 감소 · 2턴'));
      await tester.pumpAndSettle();

      final first = tester.widget<TextField>(
        find.byKey(const ValueKey('message-input')),
      );
      expect(first.controller?.text, '열이 39도예요');
      expect(find.textContaining('1 / 2'), findsOneWidget);

      await tester.tap(find.byTooltip('메시지 보내기'));
      await tester.pumpAndSettle();

      expect(
        api.createdProfiles.single['fixture_id'],
        'PROFILE_MULTI_PGHD_001',
      );
      expect(api.createdProfiles.single['age_years'], 54);

      final second = tester.widget<TextField>(
        find.byKey(const ValueKey('message-input')),
      );
      expect(second.controller?.text, '네');
      expect(find.textContaining('2 / 2'), findsOneWidget);
    },
  );

  testWidgets('opens the automatically generated handoff report', (
    tester,
  ) async {
    await tester.pumpWidget(CareonApp(demoApi: FakeConversationApi()));

    await tester.enterText(
      find.byKey(const ValueKey('message-input')),
      '열이 39도예요',
    );
    await tester.tap(find.byTooltip('메시지 보내기'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const ValueKey('message-input')), '네');
    await tester.tap(find.byTooltip('메시지 보내기'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('요약 보기'));
    await tester.pumpAndSettle();

    expect(find.text('의료진 전달용 요약'), findsOneWidget);
    expect(find.text('확인한 내용'), findsOneWidget);
    expect(find.text('지금 해야 할 일'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('요약 저장'),
      300,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.text('요약 저장'), findsOneWidget);
    expect(find.text('인쇄'), findsOneWidget);
    expect(find.text('복사'), findsOneWidget);
    expect(find.textContaining('합성'), findsNothing);
  });

  testWidgets('restores persisted conversation and report after refresh', (
    tester,
  ) async {
    final checkpoint = FakeCheckpointStore(
      '00000000-0000-0000-0000-000000000001',
    );
    await tester.pumpWidget(
      CareonApp(
        demoApi: FakeConversationApi(),
        recoveryApi: FakeRecoveryApi(),
        checkpointStore: checkpoint,
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('의료진 전달용 요약'), findsOneWidget);
    await tester.drag(find.byType(ListView), const Offset(0, 1000));
    await tester.pumpAndSettle();
    expect(find.text('열이 39도예요'), findsOneWidget);
    expect(find.text('네'), findsOneWidget);

    await tester.tap(find.byTooltip('새 대화 시작'));
    await tester.pumpAndSettle();

    expect(checkpoint.sessionId, isNull);
    expect(find.text('열이 39도예요'), findsNothing);
  });

  testWidgets(
    'uses a cached hospital visit record when creating a chat session',
    (tester) async {
      final api = FakeConversationApi();
      final visit = SyntheticVisitRecord(
        id: 'VISIT_AML_20260718',
        title: 'AML 퇴원 후 합성 내원 기록',
        department: '혈액종양내과',
        occurredAt: DateTime.utc(2026, 7, 18),
        profile: const <String, Object?>{
          'fixture_id': 'VISIT_AML_20260718',
          'age_years': 54,
          'latest_blood_test_date': '2026-07-18',
          'anc': <String, Object?>{'value': 0.3, 'unit': '10^9/L'},
        },
      );
      final localStore = FakeCareonLocalDataStore(
        visitRecords: <SyntheticVisitRecord>[visit],
        selectedVisitRecordId: visit.id,
      );

      await tester.pumpWidget(
        CareonApp(demoApi: api, localDataStore: localStore),
      );
      await tester.pumpAndSettle();

      expect(find.text('AML 퇴원 후 내원 기록 참고 중'), findsOneWidget);
      await tester.enterText(
        find.byKey(const ValueKey('message-input')),
        '열이 39도예요',
      );
      await tester.tap(find.byTooltip('메시지 보내기'));
      await tester.pumpAndSettle();

      expect(api.createdProfiles.single['fixture_id'], 'VISIT_AML_20260718');
      expect(localStore.conversations.single.title, '열이 39도예요');
      expect(localStore.conversations.single.visitRecordId, visit.id);
    },
  );

  testWidgets(
    'shows when explicit visit neutropenia status changes the first chat result',
    (tester) async {
      final api = FakeConversationApi(respectVisitNeutropenia: true);
      final visit = SyntheticVisitRecord(
        id: 'VISIT_NEUTROPENIA_TRUE',
        title: '호중구 감소 합성 내원 기록',
        department: '혈액종양내과',
        occurredAt: DateTime.utc(2026, 7, 21),
        profile: const <String, Object?>{
          'fixture_id': 'VISIT_NEUTROPENIA_TRUE',
          'neutropenia_from_cancer_therapy': true,
        },
      );
      final localStore = FakeCareonLocalDataStore(
        visitRecords: <SyntheticVisitRecord>[visit],
        selectedVisitRecordId: visit.id,
      );

      await tester.pumpWidget(
        CareonApp(demoApi: api, localDataStore: localStore),
      );
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byKey(const ValueKey('message-input')),
        '열이 39도예요',
      );
      await tester.tap(find.byTooltip('메시지 보내기'));
      await tester.pumpAndSettle();

      expect(find.text('내원 기록의 호중구 감소 상태를 이번 판정에 적용했어요.'), findsOneWidget);
      expect(find.text('내원 기록에서 항암치료 관련 호중구 감소 상태가 확인됨'), findsOneWidget);
      expect(find.text('추가로 확인할 내용이 있어요.'), findsNothing);
      expect(find.text('지금 의료진의 평가를 받으세요'), findsOneWidget);
    },
  );

  testWidgets(
    'seeds the default synthetic hospital visit record on first use',
    (tester) async {
      final api = FakeConversationApi();
      final localStore = FakeCareonLocalDataStore();

      await tester.pumpWidget(
        CareonApp(demoApi: api, localDataStore: localStore),
      );
      await tester.pumpAndSettle();

      expect(localStore.visitRecords, hasLength(1));
      expect(localStore.visitRecords.single.id, 'PROFILE_MULTI_PGHD_001');
      expect(
        localStore
            .visitRecords
            .single
            .profile['neutropenia_from_cancer_therapy'],
        isTrue,
      );
      expect(localStore.selectedVisitRecordId, 'PROFILE_MULTI_PGHD_001');
      expect(find.text('AML 퇴원 후 내원 기록 참고 중'), findsOneWidget);

      await tester.enterText(
        find.byKey(const ValueKey('message-input')),
        '열이 39도예요',
      );
      await tester.tap(find.byTooltip('메시지 보내기'));
      await tester.pumpAndSettle();

      expect(
        api.createdProfiles.single['fixture_id'],
        'PROFILE_MULTI_PGHD_001',
      );
    },
  );

  testWidgets(
    'backfills explicit neutropenia status into the cached default AML record',
    (tester) async {
      final cached = SyntheticVisitRecord(
        id: 'PROFILE_MULTI_PGHD_001',
        title: 'AML 퇴원 후 합성 내원 기록',
        department: '혈액종양내과',
        occurredAt: DateTime.utc(2026, 7, 18),
        profile: const <String, Object?>{
          'fixture_id': 'PROFILE_MULTI_PGHD_001',
          'latest_blood_test_date': '2026-07-18',
          'anc': <String, Object?>{'value': 0.3, 'unit': '10^9/L'},
        },
      );
      final localStore = FakeCareonLocalDataStore(
        visitRecords: <SyntheticVisitRecord>[cached],
        selectedVisitRecordId: cached.id,
      );

      await tester.pumpWidget(
        CareonApp(demoApi: FakeConversationApi(), localDataStore: localStore),
      );
      await tester.pumpAndSettle();

      expect(
        localStore
            .visitRecords
            .single
            .profile['neutropenia_from_cancer_therapy'],
        isTrue,
      );
      expect(localStore.visitRecords.single.profile['anc'], isNotNull);
    },
  );

  testWidgets(
    'opens cached chat history and restores a selected conversation',
    (tester) async {
      final localStore = FakeCareonLocalDataStore(
        conversations: <CachedConversationSummary>[
          CachedConversationSummary(
            sessionId: '00000000-0000-0000-0000-000000000001',
            title: '지난 발열 상담',
            createdAt: DateTime.utc(2026, 7, 20, 9),
            updatedAt: DateTime.utc(2026, 7, 20, 9, 1),
            visitRecordId: null,
          ),
        ],
      );
      await tester.pumpWidget(
        CareonApp(
          demoApi: FakeConversationApi(),
          recoveryApi: FakeRecoveryApi(),
          localDataStore: localStore,
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.byTooltip('메뉴 열기'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('이전 대화'));
      await tester.pumpAndSettle();
      expect(find.text('지난 발열 상담'), findsOneWidget);

      await tester.tap(find.text('지난 발열 상담'));
      await tester.pumpAndSettle();

      expect(find.text('의료진 전달용 요약'), findsOneWidget);
      await tester.drag(find.byType(ListView), const Offset(0, 1000));
      await tester.pumpAndSettle();
      expect(find.text('열이 39도예요'), findsOneWidget);
      expect(find.text('네'), findsOneWidget);
    },
  );

  testWidgets('selects which cached visit record a new chat references', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1000, 1000));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    SyntheticVisitRecord record(String id, String title, int day) =>
        SyntheticVisitRecord(
          id: id,
          title: title,
          department: '혈액종양내과',
          occurredAt: DateTime.utc(2026, 7, day),
          profile: <String, Object?>{
            'fixture_id': id,
            'latest_blood_test_date':
                '2026-07-${day.toString().padLeft(2, '0')}',
          },
        );

    final first = record('VISIT_FIRST', '첫 번째 합성 내원 기록', 18);
    final second = record('VISIT_SECOND', '두 번째 합성 내원 기록', 20);
    final localStore = FakeCareonLocalDataStore(
      visitRecords: <SyntheticVisitRecord>[first, second],
      selectedVisitRecordId: first.id,
    );
    final api = FakeConversationApi();
    await tester.pumpWidget(
      CareonApp(demoApi: api, localDataStore: localStore),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.byTooltip('메뉴 열기'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('내 기록'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('두 번째 내원 기록'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('이 기록을 새 채팅에서 참고'));
    await tester.pumpAndSettle();

    expect(find.text('두 번째 내원 기록 참고 중'), findsOneWidget);
    await tester.pump(const Duration(seconds: 5));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.byKey(const ValueKey('message-input')),
      '열이 39도예요',
    );
    await tester.tap(find.byTooltip('메시지 보내기'));
    await tester.pumpAndSettle();

    expect(api.createdProfiles.single['fixture_id'], 'VISIT_SECOND');
    expect(localStore.selectedVisitRecordId, 'VISIT_SECOND');
  });

  testWidgets(
    'adds and edits a synthetic hospital record before using it in chat',
    (tester) async {
      await tester.binding.setSurfaceSize(const Size(1000, 1200));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      final existing = SyntheticVisitRecord(
        id: 'VISIT_EXISTING',
        title: '기존 합성 내원 기록',
        department: '혈액종양내과',
        occurredAt: DateTime.utc(2026, 7, 18),
        profile: const <String, Object?>{
          'fixture_id': 'VISIT_EXISTING',
          'latest_blood_test_date': '2026-07-18',
        },
      );
      final localStore = FakeCareonLocalDataStore(
        visitRecords: <SyntheticVisitRecord>[existing],
        selectedVisitRecordId: existing.id,
      );
      final api = FakeConversationApi();

      await tester.pumpWidget(
        CareonApp(demoApi: api, localDataStore: localStore),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.byTooltip('메뉴 열기'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('내 기록'));
      await tester.pumpAndSettle();
      expect(find.text('내원 기록'), findsOneWidget);
      expect(find.text('이전 대화'), findsOneWidget);

      await tester.tap(find.text('기록 추가'));
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byKey(const ValueKey('visit-title-input')),
        '7월 21일 합성 외래 기록',
      );
      await tester.enterText(
        find.byKey(const ValueKey('visit-department-input')),
        '혈액종양내과',
      );
      await tester.enterText(
        find.byKey(const ValueKey('visit-age-input')),
        '54',
      );
      await tester.scrollUntilVisible(
        find.byKey(const ValueKey('visit-neutropenia-status-input')),
        300,
        scrollable: find.byType(Scrollable).last,
      );
      await tester.tap(
        find.byKey(const ValueKey('visit-neutropenia-status-input')),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('예').last);
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byKey(const ValueKey('visit-anc-value-input')),
        '0.4',
      );
      await tester.enterText(
        find.byKey(const ValueKey('visit-anc-unit-input')),
        '10^9/L',
      );
      await tester.tap(find.byKey(const ValueKey('save-visit-record')));
      await tester.pumpAndSettle();

      expect(localStore.visitRecords, hasLength(2));
      final added = localStore.visitRecords.first;
      expect(added.title, '7월 21일 합성 외래 기록');
      expect(added.profile['age_years'], 54);
      expect(added.profile['neutropenia_from_cancer_therapy'], isTrue);
      expect(added.profile['anc'], <String, Object?>{
        'value': 0.4,
        'unit': '10^9/L',
      });
      expect(localStore.selectedVisitRecordId, added.id);
      expect(find.text('7월 21일 외래 기록 참고 중'), findsOneWidget);

      await tester.tap(find.byTooltip('메뉴 열기'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('내 기록'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('7월 21일 외래 기록'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('수정'));
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byKey(const ValueKey('visit-title-input')),
        '수정된 합성 외래 기록',
      );
      await tester.tap(find.byKey(const ValueKey('save-visit-record')));
      await tester.pumpAndSettle();

      expect(localStore.visitRecords, hasLength(2));
      expect(localStore.visitRecords.first.id, added.id);
      expect(localStore.visitRecords.first.title, '수정된 합성 외래 기록');

      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pumpAndSettle();
      await tester.pumpWidget(
        CareonApp(demoApi: api, localDataStore: localStore),
      );
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byKey(const ValueKey('message-input')),
        '열이 39도예요',
      );
      await tester.tap(find.byTooltip('메시지 보내기'));
      await tester.pumpAndSettle();
      expect(api.createdProfiles.single['fixture_id'], added.id);
      expect(api.createdProfiles.single['age_years'], 54);
    },
  );

  testWidgets('keeps all technical evidence out of the user conversation', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(
      CareonApp(demoApi: FakeConversationApi(), enableDeveloperTools: true),
    );

    await tester.enterText(
      find.byKey(const ValueKey('message-input')),
      '열이 39도예요',
    );
    await tester.tap(find.byTooltip('메시지 보내기'));
    await tester.pumpAndSettle();

    await tester.enterText(find.byKey(const ValueKey('message-input')), '네');
    await tester.tap(find.byTooltip('메시지 보내기'));
    await tester.pumpAndSettle();

    expect(find.text('확인된 내용'), findsOneWidget);
    expect(find.text('체온 39.0°C'), findsOneWidget);
    expect(find.text('발열이 있다고 입력함'), findsOneWidget);
    expect(find.text('항암치료 관련 호중구 감소가 있다고 응답함'), findsOneWidget);
    expect(find.text('지금 해야 할 일'), findsOneWidget);
    expect(find.text('지금 의료진의 평가를 받으세요'), findsOneWidget);
    expect(find.text('판단 근거 1건'), findsNothing);
    expect(find.text('개발자 상세'), findsNothing);
    expect(find.textContaining('ASCO-IDSA-FN-2018#REC-1.1'), findsNothing);
    expect(find.textContaining('qwen3.5:4b'), findsNothing);
    expect(find.textContaining('urgent_evaluation'), findsNothing);
    expect(find.textContaining('FN_URGENT_EVALUATION_ABLATION'), findsNothing);

    await tester.tap(find.byTooltip('개발자 모드'));
    await tester.pumpAndSettle();

    expect(find.text('개발자 모드'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('응답 2'),
      300,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.text('응답 2'), findsOneWidget);
    expect(find.text('status: urgent_evaluation'), findsOneWidget);
    expect(find.text('retrieval: grounded'), findsOneWidget);
    expect(
      find.text('candidate: FN_FEVER_NEUTROPENIA_EVALUATION'),
      findsWidgets,
    );
    expect(
      find.text('conversation_policy: finite-rule-pruning-v0.1'),
      findsWidgets,
    );
    expect(
      find.text('action: FN_URGENT_EVALUATION_ABLATION · immediate'),
      findsOneWidget,
    );
    expect(
      find.text('rule: FN_FEVER_NEUTROPENIA_EVALUATION · 0.1-ablation'),
      findsOneWidget,
    );
    expect(
      find.textContaining(
        'patient_information: FN_FEVER_NEUTROPENIA_WHY_ABLATION',
      ),
      findsOneWidget,
    );
    expect(find.textContaining('handoff_report:'), findsOneWidget);
    expect(find.textContaining('ASCO-IDSA-FN-2018#REC-1.1'), findsWidgets);
    expect(find.textContaining('qwen3.5:4b'), findsNWidgets(2));
    expect(find.text('score: 0.910'), findsOneWidget);
  });

  testWidgets(
    'starts a new user conversation without retaining prior messages',
    (tester) async {
      await tester.pumpWidget(CareonApp(demoApi: FakeConversationApi()));

      await tester.enterText(
        find.byKey(const ValueKey('message-input')),
        '열이 39도예요',
      );
      await tester.tap(find.byTooltip('메시지 보내기'));
      await tester.pumpAndSettle();

      await tester.tap(find.byTooltip('새 대화 시작'));
      await tester.pumpAndSettle();

      expect(find.text('열이 39도예요'), findsNothing);
      expect(find.textContaining('어떤 증상이나 변화가 있었는지'), findsOneWidget);
    },
  );

  testWidgets('network failure appears as an assistant message', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(
      CareonApp(
        demoApi: FakeConversationApi(fail: true),
        enableDeveloperTools: true,
      ),
    );

    await tester.enterText(
      find.byKey(const ValueKey('message-input')),
      '합성 입력',
    );
    await tester.tap(find.byTooltip('메시지 보내기'));
    await tester.pumpAndSettle();

    expect(find.text('합성 입력'), findsOneWidget);
    expect(find.text('메시지를 처리하지 못했습니다. 잠시 후 다시 시도해 주세요.'), findsOneWidget);
    expect(find.textContaining('network_unavailable'), findsNothing);

    await tester.tap(find.byTooltip('개발자 모드'));
    await tester.pumpAndSettle();
    expect(find.text('network_unavailable'), findsOneWidget);
  });

  testWidgets('request timeout ends loading and lets the user retry', (
    tester,
  ) async {
    await tester.pumpWidget(CareonApp(demoApi: TimeoutConversationApi()));

    await tester.enterText(
      find.byKey(const ValueKey('message-input')),
      '온몸에 피로감이 있어요',
    );
    await tester.tap(find.byTooltip('메시지 보내기'));
    await tester.pumpAndSettle();

    expect(find.text('응답 시간이 길어 연결을 종료했습니다. 다시 시도해 주세요.'), findsOneWidget);
    expect(find.byType(CircularProgressIndicator), findsNothing);
    final input = tester.widget<TextField>(
      find.byKey(const ValueKey('message-input')),
    );
    expect(input.enabled, isTrue);
  });
}
