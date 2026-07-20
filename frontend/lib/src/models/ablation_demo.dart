import 'package:careon_web/src/models/message_response.dart';

class AblationExtraction {
  const AblationExtraction({
    required this.reportedTemperatureCelsius,
    required this.feverPresent,
    required this.neutropeniaFromCancerTherapy,
    required this.outpatientFebrileNeutropeniaTreatment,
    required this.noDefervescenceAfter2To3Days,
    required this.feverRecurrenceAfterDefervescence,
    required this.newInfectionSignsPresent,
    required this.inductionTherapyForAcuteLeukemia,
    required this.outpatientManagementPlanned,
  });

  factory AblationExtraction.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'reported_temperature_celsius',
      'fever_present',
      'neutropenia_from_cancer_therapy',
      'outpatient_febrile_neutropenia_treatment',
      'no_defervescence_after_2_to_3_days',
      'fever_recurrence_after_defervescence',
      'new_infection_signs_present',
      'induction_therapy_for_acute_leukemia',
      'outpatient_management_planned',
    });
    return AblationExtraction(
      reportedTemperatureCelsius: _nullableDouble(
        json['reported_temperature_celsius'],
        'reported_temperature_celsius',
      ),
      feverPresent: _nullableBool(json['fever_present'], 'fever_present'),
      neutropeniaFromCancerTherapy: _nullableBool(
        json['neutropenia_from_cancer_therapy'],
        'neutropenia_from_cancer_therapy',
      ),
      outpatientFebrileNeutropeniaTreatment: _nullableBool(
        json['outpatient_febrile_neutropenia_treatment'],
        'outpatient_febrile_neutropenia_treatment',
      ),
      noDefervescenceAfter2To3Days: _nullableBool(
        json['no_defervescence_after_2_to_3_days'],
        'no_defervescence_after_2_to_3_days',
      ),
      feverRecurrenceAfterDefervescence: _nullableBool(
        json['fever_recurrence_after_defervescence'],
        'fever_recurrence_after_defervescence',
      ),
      newInfectionSignsPresent: _nullableBool(
        json['new_infection_signs_present'],
        'new_infection_signs_present',
      ),
      inductionTherapyForAcuteLeukemia: _nullableBool(
        json['induction_therapy_for_acute_leukemia'],
        'induction_therapy_for_acute_leukemia',
      ),
      outpatientManagementPlanned: _nullableBool(
        json['outpatient_management_planned'],
        'outpatient_management_planned',
      ),
    );
  }

  final double? reportedTemperatureCelsius;
  final bool? feverPresent;
  final bool? neutropeniaFromCancerTherapy;
  final bool? outpatientFebrileNeutropeniaTreatment;
  final bool? noDefervescenceAfter2To3Days;
  final bool? feverRecurrenceAfterDefervescence;
  final bool? newInfectionSignsPresent;
  final bool? inductionTherapyForAcuteLeukemia;
  final bool? outpatientManagementPlanned;

  Iterable<MapEntry<String, String>> readableFacts() sync* {
    if (reportedTemperatureCelsius case final value?) {
      yield MapEntry('보고된 체온', '${value.toStringAsFixed(1)}°C');
    }
    final facts = <String, bool?>{
      '발열 명시': feverPresent,
      '항암치료 관련 호중구감소 명시': neutropeniaFromCancerTherapy,
      '외래 발열성 호중구감소 치료 명시': outpatientFebrileNeutropeniaTreatment,
      '2~3일 후에도 해열되지 않음 명시': noDefervescenceAfter2To3Days,
      '해열 후 발열 재발 명시': feverRecurrenceAfterDefervescence,
      '새 감염 징후 명시': newInfectionSignsPresent,
      '급성백혈병 관해유도치료 명시': inductionTherapyForAcuteLeukemia,
      '외래 관리 계획 명시': outpatientManagementPlanned,
    };
    for (final entry in facts.entries) {
      if (entry.value case final value?) {
        yield MapEntry(entry.key, value ? 'true' : 'false');
      }
    }
  }

  Iterable<String> userReadableFacts() sync* {
    if (reportedTemperatureCelsius case final value?) {
      yield '체온 ${value.toStringAsFixed(1)}°C';
    }
    final facts = <(bool?, String, String)>[
      (feverPresent, '발열이 있다고 입력함', '발열이 없다고 응답함'),
      (
        neutropeniaFromCancerTherapy,
        '항암치료 관련 호중구 감소가 있다고 응답함',
        '항암치료 관련 호중구 감소가 없다고 응답함',
      ),
      (
        outpatientFebrileNeutropeniaTreatment,
        '외래에서 발열성 호중구 감소 치료 중이라고 응답함',
        '외래 발열성 호중구 감소 치료 중이 아니라고 응답함',
      ),
      (
        noDefervescenceAfter2To3Days,
        '2~3일이 지나도 열이 내리지 않았다고 응답함',
        '2~3일 내에 열이 내렸다고 응답함',
      ),
      (
        feverRecurrenceAfterDefervescence,
        '열이 내린 뒤 다시 발열했다고 응답함',
        '열이 내린 뒤 다시 발열하지 않았다고 응답함',
      ),
      (newInfectionSignsPresent, '새로운 감염 징후가 있다고 응답함', '새로운 감염 징후가 없다고 응답함'),
      (
        inductionTherapyForAcuteLeukemia,
        '급성백혈병 관해유도치료 중이라고 응답함',
        '급성백혈병 관해유도치료 중이 아니라고 응답함',
      ),
      (outpatientManagementPlanned, '외래 관리가 계획되어 있다고 응답함', '외래 관리 계획이 없다고 응답함'),
    ];
    for (final (value, positive, negative) in facts) {
      if (value case final answer?) {
        yield answer ? positive : negative;
      }
    }
  }
}

class AblationRuleHit {
  const AblationRuleHit({required this.ruleId, required this.ruleVersion});

  factory AblationRuleHit.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{'rule_id', 'rule_version'});
    return AblationRuleHit(
      ruleId: _requiredString(json, 'rule_id'),
      ruleVersion: _requiredString(json, 'rule_version'),
    );
  }

  final String ruleId;
  final String ruleVersion;
}

class AblationAction {
  const AblationAction({
    required this.messageId,
    required this.urgency,
    required this.title,
    required this.steps,
    required this.sourceRefs,
  });

  factory AblationAction.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'message_id',
      'urgency',
      'title',
      'steps',
      'source_refs',
    });
    final urgency = _requiredString(json, 'urgency');
    if (urgency != 'immediate' && urgency != 'prompt') {
      throw const FormatException('Unsupported action urgency');
    }
    final steps = _stringList(json['steps'], 'steps');
    final sourceRefs = _stringList(json['source_refs'], 'source_refs');
    if (steps.isEmpty || sourceRefs.isEmpty) {
      throw const FormatException(
        'Action requires steps and source references',
      );
    }
    return AblationAction(
      messageId: _requiredString(json, 'message_id'),
      urgency: urgency,
      title: _requiredString(json, 'title'),
      steps: steps,
      sourceRefs: sourceRefs,
    );
  }

  final String messageId;
  final String urgency;
  final String title;
  final List<String> steps;
  final List<String> sourceRefs;
}

class AblationPatientInformation {
  const AblationPatientInformation({
    required this.informationId,
    required this.title,
    required this.body,
    required this.sourceRef,
    required this.documentTitle,
    required this.locator,
  });

  factory AblationPatientInformation.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'information_id',
      'title',
      'body',
      'source_ref',
      'document_title',
      'locator',
    });
    return AblationPatientInformation(
      informationId: _requiredString(json, 'information_id'),
      title: _requiredString(json, 'title'),
      body: _requiredString(json, 'body'),
      sourceRef: _requiredString(json, 'source_ref'),
      documentTitle: _requiredString(json, 'document_title'),
      locator: _requiredString(json, 'locator'),
    );
  }

  final String informationId;
  final String title;
  final String body;
  final String sourceRef;
  final String documentTitle;
  final String locator;
}

class AblationReportEvidence {
  const AblationReportEvidence({
    required this.documentTitle,
    required this.locator,
  });

  factory AblationReportEvidence.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{'document_title', 'locator'});
    return AblationReportEvidence(
      documentTitle: _requiredString(json, 'document_title'),
      locator: _requiredString(json, 'locator'),
    );
  }

  final String documentTitle;
  final String locator;
}

class AblationHandoffReport {
  const AblationHandoffReport({
    required this.reportId,
    required this.status,
    required this.title,
    required this.confirmedFacts,
    required this.conversation,
    required this.nextSteps,
    required this.evidence,
    required this.markdown,
    required this.notice,
  });

  factory AblationHandoffReport.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'report_id',
      'status',
      'title',
      'confirmed_facts',
      'conversation',
      'next_steps',
      'evidence',
      'markdown',
      'notice',
    });
    final status = _requiredString(json, 'status');
    if (status != 'urgent_evaluation' && status != 'contact_clinician') {
      throw const FormatException('Unsupported handoff report status');
    }
    final conversation = _stringList(json['conversation'], 'conversation');
    final nextSteps = _stringList(json['next_steps'], 'next_steps');
    if (conversation.isEmpty || nextSteps.isEmpty) {
      throw const FormatException(
        'Handoff report requires conversation and next steps',
      );
    }
    return AblationHandoffReport(
      reportId: _requiredString(json, 'report_id'),
      status: status,
      title: _requiredString(json, 'title'),
      confirmedFacts: _stringList(json['confirmed_facts'], 'confirmed_facts'),
      conversation: conversation,
      nextSteps: nextSteps,
      evidence: _objectList(
        json['evidence'],
        'evidence',
      ).map(AblationReportEvidence.fromJson).toList(growable: false),
      markdown: _requiredString(json, 'markdown'),
      notice: _requiredString(json, 'notice'),
    );
  }

  final String reportId;
  final String status;
  final String title;
  final List<String> confirmedFacts;
  final List<String> conversation;
  final List<String> nextSteps;
  final List<AblationReportEvidence> evidence;
  final String markdown;
  final String notice;
}

class AblationMatch {
  const AblationMatch({
    required this.chunkId,
    required this.documentId,
    required this.documentVersion,
    required this.documentTitle,
    required this.locator,
    required this.textPreview,
    required this.score,
  });

  factory AblationMatch.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'chunk_id',
      'document_id',
      'document_version',
      'document_title',
      'locator',
      'text_preview',
      'score',
    });
    return AblationMatch(
      chunkId: _requiredString(json, 'chunk_id'),
      documentId: _requiredString(json, 'document_id'),
      documentVersion: _requiredString(json, 'document_version'),
      documentTitle: _requiredString(json, 'document_title'),
      locator: _requiredString(json, 'locator'),
      textPreview: _requiredString(json, 'text_preview'),
      score: _requiredDouble(json, 'score'),
    );
  }

  final String chunkId;
  final String documentId;
  final String documentVersion;
  final String documentTitle;
  final String locator;
  final String textPreview;
  final double score;
}

class FollowUpQuestion {
  const FollowUpQuestion({
    required this.field,
    required this.text,
    required this.answerType,
  });

  factory FollowUpQuestion.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{'field', 'text', 'answer_type'});
    final answerType = _requiredString(json, 'answer_type');
    if (answerType != 'yes_no') {
      throw const FormatException('Unsupported follow-up answer type');
    }
    return FollowUpQuestion(
      field: _requiredString(json, 'field'),
      text: _requiredString(json, 'text'),
      answerType: answerType,
    );
  }

  final String field;
  final String text;
  final String answerType;
}

class AblationDemoResponse {
  const AblationDemoResponse({
    required this.traceId,
    required this.status,
    required this.extraction,
    required this.missingFields,
    required this.ruleHits,
    required this.action,
    required this.patientInformation,
    required this.handoffReport,
    required this.retrievalStatus,
    required this.matches,
    required this.abstentionReason,
    required this.versions,
    required this.assistantMessage,
    required this.followUpQuestion,
    required this.notice,
  });

  factory AblationDemoResponse.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'execution_mode',
      'synthetic',
      'trace_id',
      'status',
      'extraction',
      'missing_fields',
      'rule_hits',
      'action',
      'patient_information',
      'handoff_report',
      'retrieval_status',
      'matches',
      'abstention_reason',
      'versions',
      'assistant_message',
      'follow_up_question',
      'notice',
    });
    if (json['execution_mode'] != 'ablation' || json['synthetic'] != true) {
      throw const FormatException('Ablation response boundary is invalid');
    }
    final rawExtraction = json['extraction'];
    final status = DecisionStatus.fromJson(_requiredString(json, 'status'));
    final rawFollowUpQuestion = json['follow_up_question'];
    final rawAction = json['action'];
    final rawHandoffReport = json['handoff_report'];
    final action = rawAction == null
        ? null
        : AblationAction.fromJson(_objectMap(rawAction, 'action'));
    final followUpQuestion = rawFollowUpQuestion == null
        ? null
        : FollowUpQuestion.fromJson(
            _objectMap(rawFollowUpQuestion, 'follow_up_question'),
          );
    if (status == DecisionStatus.needsInfo && followUpQuestion == null) {
      throw const FormatException('needs_info requires a follow-up question');
    }
    if (status != DecisionStatus.needsInfo && followUpQuestion != null) {
      throw const FormatException('follow-up question requires needs_info');
    }
    final actionStatuses = <DecisionStatus>{
      DecisionStatus.urgentEvaluation,
      DecisionStatus.contactClinician,
    };
    if (actionStatuses.contains(status) && action == null) {
      throw const FormatException('Rule action status requires a fixed action');
    }
    if (!actionStatuses.contains(status) && action != null) {
      throw const FormatException('Fixed action requires a rule action status');
    }
    final handoffReport = rawHandoffReport == null
        ? null
        : AblationHandoffReport.fromJson(
            _objectMap(rawHandoffReport, 'handoff_report'),
          );
    if (actionStatuses.contains(status) && handoffReport == null) {
      throw const FormatException(
        'Rule action status requires a handoff report',
      );
    }
    if (!actionStatuses.contains(status) && handoffReport != null) {
      throw const FormatException(
        'Handoff report requires a rule action status',
      );
    }
    return AblationDemoResponse(
      traceId: _requiredString(json, 'trace_id'),
      status: status,
      extraction: rawExtraction == null
          ? null
          : AblationExtraction.fromJson(
              _objectMap(rawExtraction, 'extraction'),
            ),
      missingFields: _stringList(json['missing_fields'], 'missing_fields'),
      ruleHits: _objectList(
        json['rule_hits'],
        'rule_hits',
      ).map(AblationRuleHit.fromJson).toList(growable: false),
      action: action,
      patientInformation: _objectList(
        json['patient_information'],
        'patient_information',
      ).map(AblationPatientInformation.fromJson).toList(growable: false),
      handoffReport: handoffReport,
      retrievalStatus: _requiredString(json, 'retrieval_status'),
      matches: _objectList(
        json['matches'],
        'matches',
      ).map(AblationMatch.fromJson).toList(growable: false),
      abstentionReason: _nullableString(
        json['abstention_reason'],
        'abstention_reason',
      ),
      versions: _stringMap(json['versions'], 'versions'),
      assistantMessage: _requiredString(json, 'assistant_message'),
      followUpQuestion: followUpQuestion,
      notice: _requiredString(json, 'notice'),
    );
  }

  final String traceId;
  final DecisionStatus status;
  final AblationExtraction? extraction;
  final List<String> missingFields;
  final List<AblationRuleHit> ruleHits;
  final AblationAction? action;
  final List<AblationPatientInformation> patientInformation;
  final AblationHandoffReport? handoffReport;
  final String retrievalStatus;
  final List<AblationMatch> matches;
  final String? abstentionReason;
  final Map<String, String> versions;
  final String assistantMessage;
  final FollowUpQuestion? followUpQuestion;
  final String notice;
}

String _requiredString(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! String || value.isEmpty) {
    throw FormatException('$key is invalid');
  }
  return value;
}

String? _nullableString(Object? value, String key) {
  if (value == null) return null;
  if (value is! String || value.isEmpty) {
    throw FormatException('$key is invalid');
  }
  return value;
}

bool? _nullableBool(Object? value, String key) {
  if (value == null) return null;
  if (value is! bool) throw FormatException('$key is invalid');
  return value;
}

double? _nullableDouble(Object? value, String key) {
  if (value == null) return null;
  if (value is! num || !value.isFinite) {
    throw FormatException('$key is invalid');
  }
  return value.toDouble();
}

double _requiredDouble(Map<String, Object?> json, String key) {
  final value = _nullableDouble(json[key], key);
  if (value == null) throw FormatException('$key is required');
  return value;
}

List<String> _stringList(Object? value, String key) {
  if (value is! List<Object?> || value.any((item) => item is! String)) {
    throw FormatException('$key must be a string list');
  }
  return value.cast<String>().toList(growable: false);
}

Map<String, String> _stringMap(Object? value, String key) {
  final object = _objectMap(value, key);
  if (object.values.any((item) => item is! String)) {
    throw FormatException('$key must contain strings');
  }
  return object.map((key, value) => MapEntry(key, value as String));
}

List<Map<String, Object?>> _objectList(Object? value, String key) {
  if (value is! List<Object?>) throw FormatException('$key must be a list');
  return value.map((item) => _objectMap(item, key)).toList(growable: false);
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
