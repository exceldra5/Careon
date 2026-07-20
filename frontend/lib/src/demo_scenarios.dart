import 'package:careon_web/src/models/message_response.dart';

/// One synthetic chat script served from the backend's versioned scenario snapshot.
class DemoChatScenario {
  const DemoChatScenario({
    required this.id,
    required this.scenarioGroup,
    required this.title,
    required this.category,
    required this.description,
    required this.pghdDomains,
    required this.supportLevel,
    required this.messages,
    required this.expectedStatus,
    required this.expectedRuleIds,
    required this.expectedSourceRefs,
    required this.expectedMissingFields,
    required this.expectedRetrievalStatus,
    required this.expectedReport,
    required this.expectedFlow,
    required this.clinicalReviewStatus,
    required this.expectedExtraction,
  });

  factory DemoChatScenario.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'scenario_id',
      'scenario_group',
      'title',
      'category',
      'description',
      'pghd_domains',
      'support_level',
      'synthetic',
      'messages',
      'expected_status',
      'expected_rule_ids',
      'expected_source_refs',
      'expected_missing_fields',
      'expected_retrieval_status',
      'expected_report',
      'expected_flow',
      'clinical_review_status',
      'expected_extraction',
    });
    if (json['synthetic'] != true) {
      throw const FormatException('Scenario must be explicitly synthetic');
    }
    final supportLevel = _requiredString(json, 'support_level');
    if (!const <String>{
      'rule_rag',
      'capture_only',
      'mixed',
    }.contains(supportLevel)) {
      throw const FormatException('Unsupported scenario support level');
    }
    final expectedRetrievalStatus = _requiredString(
      json,
      'expected_retrieval_status',
    );
    if (!const <String>{
      'grounded',
      'no_evidence',
      'configuration_blocked',
      'unavailable',
      'not_run',
    }.contains(expectedRetrievalStatus)) {
      throw const FormatException('Unsupported expected retrieval status');
    }
    return DemoChatScenario(
      id: _requiredString(json, 'scenario_id'),
      scenarioGroup: _requiredString(json, 'scenario_group'),
      title: _requiredString(json, 'title'),
      category: _requiredString(json, 'category'),
      description: _requiredString(json, 'description'),
      pghdDomains: _stringList(json['pghd_domains'], 'pghd_domains'),
      supportLevel: supportLevel,
      messages: _stringList(json['messages'], 'messages'),
      expectedStatus: DecisionStatus.fromJson(
        _requiredString(json, 'expected_status'),
      ),
      expectedRuleIds: _stringList(
        json['expected_rule_ids'],
        'expected_rule_ids',
      ),
      expectedSourceRefs: _stringList(
        json['expected_source_refs'],
        'expected_source_refs',
      ),
      expectedMissingFields: _stringList(
        json['expected_missing_fields'],
        'expected_missing_fields',
      ),
      expectedRetrievalStatus: expectedRetrievalStatus,
      expectedReport: _requiredBool(json, 'expected_report'),
      expectedFlow: _requiredString(json, 'expected_flow'),
      clinicalReviewStatus: _requiredString(json, 'clinical_review_status'),
      expectedExtraction: Map<String, Object?>.unmodifiable(
        _objectMap(json['expected_extraction'], 'expected_extraction'),
      ),
    );
  }

  final String id;
  final String scenarioGroup;
  final String title;
  final String category;
  final String description;
  final List<String> pghdDomains;
  final String supportLevel;
  final List<String> messages;
  final DecisionStatus expectedStatus;
  final List<String> expectedRuleIds;
  final List<String> expectedSourceRefs;
  final List<String> expectedMissingFields;
  final String expectedRetrievalStatus;
  final bool expectedReport;
  final String expectedFlow;
  final String clinicalReviewStatus;
  final Map<String, Object?> expectedExtraction;

  String get pghdDomain => pghdDomains.map(_domainLabel).join('·');

  String get supportLabel => switch (supportLevel) {
    'rule_rag' => '규칙·RAG 연결',
    'capture_only' => '기록 전용',
    'mixed' => '혼합',
    _ => supportLevel,
  };

  static String _domainLabel(String domain) => switch (domain) {
    'fever_infection' => '발열·감염',
    'respiratory' => '호흡기',
    'bleeding' => '출혈',
    'gastrointestinal' => '위장관',
    'palpitations' => '심계항진',
    'fatigue' => '피로도',
    'transplant_oral' => '이식 후 구강',
    'transplant_skin' => '이식 후 피부',
    'multi_pghd' => '복합 PGHD',
    _ => domain,
  };
}

class DemoScenarioSuite {
  const DemoScenarioSuite({
    required this.suiteVersion,
    required this.snapshotHash,
    required this.syntheticProfile,
    required this.scenarios,
  });

  factory DemoScenarioSuite.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'suite_version',
      'snapshot_hash',
      'synthetic_profile',
      'scenarios',
    });
    final rawScenarios = json['scenarios'];
    if (rawScenarios is! List<Object?> || rawScenarios.isEmpty) {
      throw const FormatException('Scenario suite requires scenarios');
    }
    return DemoScenarioSuite(
      suiteVersion: _requiredString(json, 'suite_version'),
      snapshotHash: _requiredString(json, 'snapshot_hash'),
      syntheticProfile: Map<String, Object?>.unmodifiable(
        _objectMap(json['synthetic_profile'], 'synthetic_profile'),
      ),
      scenarios: rawScenarios
          .map(
            (item) => DemoChatScenario.fromJson(_objectMap(item, 'scenarios')),
          )
          .toList(growable: false),
    );
  }

  final String suiteVersion;
  final String snapshotHash;
  final Map<String, Object?> syntheticProfile;
  final List<DemoChatScenario> scenarios;
}

String _requiredString(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! String || value.isEmpty) {
    throw FormatException('$key is invalid');
  }
  return value;
}

bool _requiredBool(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! bool) throw FormatException('$key is invalid');
  return value;
}

List<String> _stringList(Object? value, String key) {
  if (value is! List<Object?> ||
      value.any((item) => item is! String || item.isEmpty)) {
    throw FormatException('$key must be a non-blank string list');
  }
  return value.cast<String>().toList(growable: false);
}

Map<String, Object?> _objectMap(Object? value, String key) {
  if (value is! Map<String, Object?>) {
    throw FormatException('$key must be an object');
  }
  return value;
}

void _rejectUnexpected(Map<String, Object?> json, Set<String> allowed) {
  final unexpected = json.keys.where((key) => !allowed.contains(key));
  if (unexpected.isNotEmpty) {
    throw FormatException('Unexpected fields: ${unexpected.join(', ')}');
  }
}
