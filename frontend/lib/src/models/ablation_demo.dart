import 'package:careon_web/src/models/message_response.dart';

class AblationExtraction {
  const AblationExtraction({
    required this.symptomOnsetText,
    required this.symptomDurationText,
    required this.reportedTemperatureCelsius,
    required this.feverAtLeast38CForOneHour,
    required this.feverPresent,
    required this.neutropeniaFromCancerTherapy,
    required this.outpatientFebrileNeutropeniaTreatment,
    required this.noDefervescenceAfter2To3Days,
    required this.feverPersistentOrWorsening,
    required this.feverRecurrenceAfterDefervescence,
    required this.newInfectionSignsPresent,
    required this.inductionTherapyForAcuteLeukemia,
    required this.outpatientManagementPlanned,
    required this.dyspneaPresent,
    required this.coughPresent,
    required this.soreThroatPresent,
    required this.dysuriaPresent,
    required this.perianalPainPresent,
    required this.skinRednessOrLesionPresent,
    required this.antipyreticTaken,
    required this.epistaxisPresent,
    required this.gingivalBleedingPresent,
    required this.increasedBruisingPresent,
    required this.hematuriaPresent,
    required this.hematocheziaPresent,
    required this.petechiaePresent,
    required this.diarrheaPresent,
    required this.vomitingPresent,
    required this.nauseaPresent,
    required this.palpitationsPresent,
    required this.fatigueScore,
    required this.stemCellTransplantRecipient,
    required this.oralPainPresent,
    required this.oralUlcerPresent,
    required this.dryMouthPresent,
    required this.rashPresent,
    required this.pruritusPresent,
  });

  factory AblationExtraction.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'symptom_onset_text',
      'symptom_duration_text',
      'reported_temperature_celsius',
      'fever_at_least_38_c_for_one_hour',
      'fever_present',
      'neutropenia_from_cancer_therapy',
      'outpatient_febrile_neutropenia_treatment',
      'no_defervescence_after_2_to_3_days',
      'fever_persistent_or_worsening',
      'fever_recurrence_after_defervescence',
      'new_infection_signs_present',
      'induction_therapy_for_acute_leukemia',
      'outpatient_management_planned',
      'dyspnea_present',
      'cough_present',
      'sore_throat_present',
      'dysuria_present',
      'perianal_pain_present',
      'skin_redness_or_lesion_present',
      'antipyretic_taken',
      'epistaxis_present',
      'gingival_bleeding_present',
      'increased_bruising_present',
      'hematuria_present',
      'hematochezia_present',
      'petechiae_present',
      'diarrhea_present',
      'vomiting_present',
      'nausea_present',
      'palpitations_present',
      'fatigue_score',
      'stem_cell_transplant_recipient',
      'oral_pain_present',
      'oral_ulcer_present',
      'dry_mouth_present',
      'rash_present',
      'pruritus_present',
    });
    return AblationExtraction(
      symptomOnsetText: _nullableString(
        json['symptom_onset_text'],
        'symptom_onset_text',
      ),
      symptomDurationText: _nullableString(
        json['symptom_duration_text'],
        'symptom_duration_text',
      ),
      reportedTemperatureCelsius: _nullableDouble(
        json['reported_temperature_celsius'],
        'reported_temperature_celsius',
      ),
      feverAtLeast38CForOneHour: _nullableBool(
        json['fever_at_least_38_c_for_one_hour'],
        'fever_at_least_38_c_for_one_hour',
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
      feverPersistentOrWorsening: _nullableBool(
        json['fever_persistent_or_worsening'],
        'fever_persistent_or_worsening',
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
      dyspneaPresent: _nullableBool(json['dyspnea_present'], 'dyspnea_present'),
      coughPresent: _nullableBool(json['cough_present'], 'cough_present'),
      soreThroatPresent: _nullableBool(
        json['sore_throat_present'],
        'sore_throat_present',
      ),
      dysuriaPresent: _nullableBool(json['dysuria_present'], 'dysuria_present'),
      perianalPainPresent: _nullableBool(
        json['perianal_pain_present'],
        'perianal_pain_present',
      ),
      skinRednessOrLesionPresent: _nullableBool(
        json['skin_redness_or_lesion_present'],
        'skin_redness_or_lesion_present',
      ),
      antipyreticTaken: _nullableBool(
        json['antipyretic_taken'],
        'antipyretic_taken',
      ),
      epistaxisPresent: _nullableBool(
        json['epistaxis_present'],
        'epistaxis_present',
      ),
      gingivalBleedingPresent: _nullableBool(
        json['gingival_bleeding_present'],
        'gingival_bleeding_present',
      ),
      increasedBruisingPresent: _nullableBool(
        json['increased_bruising_present'],
        'increased_bruising_present',
      ),
      hematuriaPresent: _nullableBool(
        json['hematuria_present'],
        'hematuria_present',
      ),
      hematocheziaPresent: _nullableBool(
        json['hematochezia_present'],
        'hematochezia_present',
      ),
      petechiaePresent: _nullableBool(
        json['petechiae_present'],
        'petechiae_present',
      ),
      diarrheaPresent: _nullableBool(
        json['diarrhea_present'],
        'diarrhea_present',
      ),
      vomitingPresent: _nullableBool(
        json['vomiting_present'],
        'vomiting_present',
      ),
      nauseaPresent: _nullableBool(json['nausea_present'], 'nausea_present'),
      palpitationsPresent: _nullableBool(
        json['palpitations_present'],
        'palpitations_present',
      ),
      fatigueScore: _nullableInt(json['fatigue_score'], 'fatigue_score'),
      stemCellTransplantRecipient: _nullableBool(
        json['stem_cell_transplant_recipient'],
        'stem_cell_transplant_recipient',
      ),
      oralPainPresent: _nullableBool(
        json['oral_pain_present'],
        'oral_pain_present',
      ),
      oralUlcerPresent: _nullableBool(
        json['oral_ulcer_present'],
        'oral_ulcer_present',
      ),
      dryMouthPresent: _nullableBool(
        json['dry_mouth_present'],
        'dry_mouth_present',
      ),
      rashPresent: _nullableBool(json['rash_present'], 'rash_present'),
      pruritusPresent: _nullableBool(
        json['pruritus_present'],
        'pruritus_present',
      ),
    );
  }

  final double? reportedTemperatureCelsius;
  final bool? feverAtLeast38CForOneHour;
  final String? symptomOnsetText;
  final String? symptomDurationText;
  final bool? feverPresent;
  final bool? neutropeniaFromCancerTherapy;
  final bool? outpatientFebrileNeutropeniaTreatment;
  final bool? noDefervescenceAfter2To3Days;
  final bool? feverPersistentOrWorsening;
  final bool? feverRecurrenceAfterDefervescence;
  final bool? newInfectionSignsPresent;
  final bool? inductionTherapyForAcuteLeukemia;
  final bool? outpatientManagementPlanned;
  final bool? dyspneaPresent;
  final bool? coughPresent;
  final bool? soreThroatPresent;
  final bool? dysuriaPresent;
  final bool? perianalPainPresent;
  final bool? skinRednessOrLesionPresent;
  final bool? antipyreticTaken;
  final bool? epistaxisPresent;
  final bool? gingivalBleedingPresent;
  final bool? increasedBruisingPresent;
  final bool? hematuriaPresent;
  final bool? hematocheziaPresent;
  final bool? petechiaePresent;
  final bool? diarrheaPresent;
  final bool? vomitingPresent;
  final bool? nauseaPresent;
  final bool? palpitationsPresent;
  final int? fatigueScore;
  final bool? stemCellTransplantRecipient;
  final bool? oralPainPresent;
  final bool? oralUlcerPresent;
  final bool? dryMouthPresent;
  final bool? rashPresent;
  final bool? pruritusPresent;

  Iterable<MapEntry<String, String>> readableFacts() sync* {
    if (symptomOnsetText case final value?) {
      yield MapEntry('증상 발생 표현', value);
    }
    if (symptomDurationText case final value?) {
      yield MapEntry('증상 지속 표현', value);
    }
    if (reportedTemperatureCelsius case final value?) {
      yield MapEntry('보고된 체온', '${value.toStringAsFixed(1)}°C');
    }
    final facts = <String, bool?>{
      '발열 명시': feverPresent,
      '38.0°C 이상 1시간 지속 명시': feverAtLeast38CForOneHour,
      '항암치료 관련 호중구감소 명시': neutropeniaFromCancerTherapy,
      '외래 발열성 호중구감소 치료 명시': outpatientFebrileNeutropeniaTreatment,
      '발열 지속 또는 악화 명시': feverPersistentOrWorsening,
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
    final pghdFacts = <String, Object?>{
      '호흡곤란 명시': dyspneaPresent,
      '기침 명시': coughPresent,
      '인후통 명시': soreThroatPresent,
      '배뇨통 명시': dysuriaPresent,
      '항문 주위 통증 명시': perianalPainPresent,
      '피부 발적 또는 병변 명시': skinRednessOrLesionPresent,
      '해열제 복용 명시': antipyreticTaken,
      '코피 명시': epistaxisPresent,
      '잇몸 출혈 명시': gingivalBleedingPresent,
      '멍 증가 명시': increasedBruisingPresent,
      '혈뇨 명시': hematuriaPresent,
      '혈변 명시': hematocheziaPresent,
      '점상출혈 명시': petechiaePresent,
      '설사 명시': diarrheaPresent,
      '구토 명시': vomitingPresent,
      '구역감 명시': nauseaPresent,
      '가슴 두근거림 명시': palpitationsPresent,
      '피로도': fatigueScore,
      '조혈모세포이식 이력 명시': stemCellTransplantRecipient,
      '입안 통증 명시': oralPainPresent,
      '구강궤양 명시': oralUlcerPresent,
      '입마름 명시': dryMouthPresent,
      '발진 명시': rashPresent,
      '가려움 명시': pruritusPresent,
    };
    for (final entry in pghdFacts.entries) {
      if (entry.value case final value?) {
        yield MapEntry(
          entry.key,
          value is bool ? value.toString() : '$value/10',
        );
      }
    }
  }

  Iterable<String> userReadableFacts({
    Set<String> profileAppliedFields = const <String>{},
  }) sync* {
    if (reportedTemperatureCelsius case final value?) {
      yield '체온 ${value.toStringAsFixed(1)}°C';
    }
    final facts = <(bool?, String, String)>[
      (feverPresent, '발열이 있다고 입력함', '발열이 없다고 응답함'),
      (
        neutropeniaFromCancerTherapy,
        profileAppliedFields.contains('neutropenia_from_cancer_therapy')
            ? '합성 내원 기록에서 항암치료 관련 호중구 감소 상태가 확인됨'
            : '항암치료 관련 호중구 감소가 있다고 응답함',
        profileAppliedFields.contains('neutropenia_from_cancer_therapy')
            ? '합성 내원 기록에서 항암치료 관련 호중구 감소 없음이 확인됨'
            : '항암치료 관련 호중구 감소가 없다고 응답함',
      ),
      (
        outpatientFebrileNeutropeniaTreatment,
        '외래에서 발열성 호중구 감소 치료 중이라고 응답함',
        '외래 발열성 호중구 감소 치료 중이 아니라고 응답함',
      ),
      (
        feverPersistentOrWorsening,
        '열이 지속되거나 악화된다고 응답함',
        '열이 지속되거나 악화되지 않는다고 응답함',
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
    final symptoms = <(bool?, String)>[
      (dyspneaPresent, '호흡곤란이 있다고 입력함'),
      (coughPresent, '기침이 있다고 입력함'),
      (soreThroatPresent, '인후통이 있다고 입력함'),
      (dysuriaPresent, '배뇨통이 있다고 입력함'),
      (perianalPainPresent, '항문 주위 통증이 있다고 입력함'),
      (skinRednessOrLesionPresent, '피부 발적 또는 병변이 있다고 입력함'),
      (epistaxisPresent, '코피가 있다고 입력함'),
      (gingivalBleedingPresent, '잇몸 출혈이 있다고 입력함'),
      (increasedBruisingPresent, '멍이 증가했다고 입력함'),
      (hematuriaPresent, '혈뇨가 있다고 입력함'),
      (hematocheziaPresent, '혈변이 있다고 입력함'),
      (petechiaePresent, '점상출혈이 있다고 입력함'),
      (diarrheaPresent, '설사가 있다고 입력함'),
      (vomitingPresent, '구토가 있다고 입력함'),
      (nauseaPresent, '구역감이 있다고 입력함'),
      (palpitationsPresent, '가슴 두근거림이 있다고 입력함'),
      (stemCellTransplantRecipient, '조혈모세포이식 이력이 있다고 입력함'),
      (oralPainPresent, '입안 통증이 있다고 입력함'),
      (oralUlcerPresent, '구강궤양이 있다고 입력함'),
      (dryMouthPresent, '입마름이 있다고 입력함'),
      (rashPresent, '발진이 있다고 입력함'),
      (pruritusPresent, '가려움이 있다고 입력함'),
    ];
    for (final (value, label) in symptoms) {
      if (value == true) yield label;
    }
    if (fatigueScore case final score?) {
      yield '피로도 $score/10으로 입력함';
    }
    if (antipyreticTaken case final taken?) {
      yield taken ? '해열제를 복용했다고 입력함' : '해열제를 복용하지 않았다고 입력함';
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
    if (urgency != 'immediate' && urgency != 'prompt' && urgency != 'routine') {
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

class AblationExplicitMeasurement {
  const AblationExplicitMeasurement({
    required this.name,
    required this.value,
    required this.unit,
  });

  factory AblationExplicitMeasurement.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{'name', 'value', 'unit'});
    return AblationExplicitMeasurement(
      name: _requiredString(json, 'name'),
      value: _requiredDouble(json, 'value'),
      unit: _requiredString(json, 'unit'),
    );
  }

  final String name;
  final double value;
  final String unit;
}

class AblationTimelineEntry {
  const AblationTimelineEntry({
    required this.observedAt,
    required this.originalText,
    required this.structuredPghd,
    required this.symptomOnsetText,
    required this.symptomDurationText,
    required this.explicitMeasurements,
    required this.certainty,
    required this.ruleHits,
    required this.status,
    required this.versions,
  });

  factory AblationTimelineEntry.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'observed_at',
      'original_text',
      'structured_pghd',
      'symptom_onset_text',
      'symptom_duration_text',
      'explicit_measurements',
      'certainty',
      'rule_hits',
      'status',
      'versions',
    });
    final certainty = _requiredString(json, 'certainty');
    if (certainty != 'confirmed' && certainty != 'uncertain') {
      throw const FormatException('Unsupported timeline certainty');
    }
    return AblationTimelineEntry(
      observedAt: _requiredDateTime(json, 'observed_at'),
      originalText: _requiredString(json, 'original_text'),
      structuredPghd: _objectMap(json['structured_pghd'], 'structured_pghd'),
      symptomOnsetText: _nullableString(
        json['symptom_onset_text'],
        'symptom_onset_text',
      ),
      symptomDurationText: _nullableString(
        json['symptom_duration_text'],
        'symptom_duration_text',
      ),
      explicitMeasurements: _objectList(
        json['explicit_measurements'],
        'explicit_measurements',
      ).map(AblationExplicitMeasurement.fromJson).toList(growable: false),
      certainty: certainty,
      ruleHits: _objectList(
        json['rule_hits'],
        'rule_hits',
      ).map(AblationRuleHit.fromJson).toList(growable: false),
      status: DecisionStatus.fromJson(_requiredString(json, 'status')),
      versions: _stringMap(json['versions'], 'versions'),
    );
  }

  final DateTime observedAt;
  final String originalText;
  final Map<String, Object?> structuredPghd;
  final String? symptomOnsetText;
  final String? symptomDurationText;
  final List<AblationExplicitMeasurement> explicitMeasurements;
  final String certainty;
  final List<AblationRuleHit> ruleHits;
  final DecisionStatus status;
  final Map<String, String> versions;
}

class AblationRiskHistoryEntry {
  const AblationRiskHistoryEntry({
    required this.observedAt,
    required this.status,
    required this.ruleHits,
  });

  factory AblationRiskHistoryEntry.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'observed_at',
      'status',
      'rule_hits',
    });
    return AblationRiskHistoryEntry(
      observedAt: _requiredDateTime(json, 'observed_at'),
      status: DecisionStatus.fromJson(_requiredString(json, 'status')),
      ruleHits: _objectList(
        json['rule_hits'],
        'rule_hits',
      ).map(AblationRuleHit.fromJson).toList(growable: false),
    );
  }

  final DateTime observedAt;
  final DecisionStatus status;
  final List<AblationRuleHit> ruleHits;
}

class SyntheticPatientProfileView {
  const SyntheticPatientProfileView(this.values);

  factory SyntheticPatientProfileView.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'fixture_id',
      'age_years',
      'eln_risk_group',
      'mrd_status',
      'stem_cell_transplant_received',
      'central_venous_catheter_present',
      'neutropenia_from_cancer_therapy',
      'latest_blood_test_date',
      'anc',
      'anc_expected_below_500_within_48h',
      'platelet',
      'latest_chemotherapy_date',
      'discharge_date',
      'next_outpatient_date',
    });
    for (final key in const <String>['anc', 'platelet']) {
      final value = json[key];
      if (value != null) {
        final measurement = _objectMap(value, key);
        _rejectUnexpected(measurement, const <String>{'value', 'unit'});
        _requiredDouble(measurement, 'value');
        _requiredString(measurement, 'unit');
      }
    }
    return SyntheticPatientProfileView(Map.unmodifiable(json));
  }

  final Map<String, Object?> values;

  Iterable<String> readableFacts() sync* {
    const labels = <String, String>{
      'fixture_id': '합성 기록 ID',
      'age_years': '나이',
      'eln_risk_group': 'ELN 위험군',
      'mrd_status': 'MRD 상태',
      'stem_cell_transplant_received': '조혈모세포이식 여부',
      'central_venous_catheter_present': '중심정맥관 유무',
      'neutropenia_from_cancer_therapy': '항암치료 관련 호중구 감소 상태',
      'latest_blood_test_date': '최근 혈액검사일',
      'anc': '절대호중구수(ANC)',
      'anc_expected_below_500_within_48h': '48시간 이내 ANC 500 미만 감소 예상',
      'platelet': 'Platelet',
      'latest_chemotherapy_date': '최근 항암치료일',
      'discharge_date': '퇴원일',
      'next_outpatient_date': '다음 외래일',
    };
    for (final entry in values.entries) {
      final value = entry.value;
      final rendered = switch (value) {
        Map<String, Object?>() => '${value['value']} ${value['unit']}',
        bool() => value ? '예' : '아니요',
        _ => '$value',
      };
      yield '${labels[entry.key] ?? entry.key}: $rendered';
    }
  }
}

class AblationHandoffReport {
  const AblationHandoffReport({
    required this.reportId,
    required this.status,
    required this.title,
    required this.confirmedFacts,
    required this.conversation,
    required this.patientProfile,
    required this.timeline,
    required this.riskHistory,
    required this.appliedRules,
    required this.nextSteps,
    required this.retrievalStatus,
    required this.evidence,
    required this.versions,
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
      'patient_profile',
      'timeline',
      'risk_history',
      'applied_rules',
      'next_steps',
      'retrieval_status',
      'evidence',
      'versions',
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
      patientProfile: SyntheticPatientProfileView.fromJson(
        _objectMap(json['patient_profile'], 'patient_profile'),
      ),
      timeline: _objectList(
        json['timeline'],
        'timeline',
      ).map(AblationTimelineEntry.fromJson).toList(growable: false),
      riskHistory: _objectList(
        json['risk_history'],
        'risk_history',
      ).map(AblationRiskHistoryEntry.fromJson).toList(growable: false),
      appliedRules: _objectList(
        json['applied_rules'],
        'applied_rules',
      ).map(AblationRuleHit.fromJson).toList(growable: false),
      nextSteps: nextSteps,
      retrievalStatus: _requiredString(json, 'retrieval_status'),
      evidence: _objectList(
        json['evidence'],
        'evidence',
      ).map(AblationReportEvidence.fromJson).toList(growable: false),
      versions: _stringMap(json['versions'], 'versions'),
      markdown: _requiredString(json, 'markdown'),
      notice: _requiredString(json, 'notice'),
    );
  }

  final String reportId;
  final String status;
  final String title;
  final List<String> confirmedFacts;
  final List<String> conversation;
  final SyntheticPatientProfileView patientProfile;
  final List<AblationTimelineEntry> timeline;
  final List<AblationRiskHistoryEntry> riskHistory;
  final List<AblationRuleHit> appliedRules;
  final List<String> nextSteps;
  final String retrievalStatus;
  final List<AblationReportEvidence> evidence;
  final Map<String, String> versions;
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
    required this.clinicalDomain,
    required this.applicableRuleIds,
    required this.reviewStatus,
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
      'clinical_domain',
      'applicable_rule_ids',
      'review_status',
      'text_preview',
      'score',
    });
    return AblationMatch(
      chunkId: _requiredString(json, 'chunk_id'),
      documentId: _requiredString(json, 'document_id'),
      documentVersion: _requiredString(json, 'document_version'),
      documentTitle: _requiredString(json, 'document_title'),
      locator: _requiredString(json, 'locator'),
      clinicalDomain: _requiredString(json, 'clinical_domain'),
      applicableRuleIds: _stringList(
        json['applicable_rule_ids'],
        'applicable_rule_ids',
      ),
      reviewStatus: _requiredString(json, 'review_status'),
      textPreview: _requiredString(json, 'text_preview'),
      score: _requiredDouble(json, 'score'),
    );
  }

  final String chunkId;
  final String documentId;
  final String documentVersion;
  final String documentTitle;
  final String locator;
  final String clinicalDomain;
  final List<String> applicableRuleIds;
  final String reviewStatus;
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
    if (!const <String>{
      'yes_no',
      'scale_0_10',
      'temperature_celsius',
    }.contains(answerType)) {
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

class AblationProfileContext {
  const AblationProfileContext({
    required this.fixtureId,
    required this.referencedFields,
    required this.appliedFields,
    required this.notice,
  });

  factory AblationProfileContext.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'fixture_id',
      'referenced_fields',
      'applied_fields',
      'notice',
    });
    return AblationProfileContext(
      fixtureId: _nullableString(json['fixture_id'], 'fixture_id'),
      referencedFields: _stringList(
        json['referenced_fields'],
        'referenced_fields',
      ),
      appliedFields: _stringList(json['applied_fields'], 'applied_fields'),
      notice: _requiredString(json, 'notice'),
    );
  }

  final String? fixtureId;
  final List<String> referencedFields;
  final List<String> appliedFields;
  final String notice;
}

class AblationDemoResponse {
  const AblationDemoResponse({
    required this.traceId,
    required this.status,
    required this.extraction,
    required this.missingFields,
    required this.candidateRuleIds,
    required this.excludedRuleIds,
    required this.ruleHits,
    required this.timelineEntry,
    required this.action,
    required this.profileContext,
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
      'candidate_rule_ids',
      'excluded_rule_ids',
      'rule_hits',
      'timeline_entry',
      'action',
      'profile_context',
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
    final rawProfileContext = json['profile_context'];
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
      DecisionStatus.selfCare,
    };
    final handoffStatuses = <DecisionStatus>{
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
    if (handoffStatuses.contains(status) && handoffReport == null) {
      throw const FormatException(
        'Rule action status requires a handoff report',
      );
    }
    if (!handoffStatuses.contains(status) && handoffReport != null) {
      throw const FormatException(
        'Handoff report requires a rule action status',
      );
    }
    final patientInformation = _objectList(
      json['patient_information'],
      'patient_information',
    ).map(AblationPatientInformation.fromJson).toList(growable: false);
    final retrievalStatus = _requiredString(json, 'retrieval_status');
    if (status == DecisionStatus.selfCare &&
        (retrievalStatus != 'grounded' || patientInformation.isEmpty)) {
      throw const FormatException(
        'self_care requires grounded patient information',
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
      candidateRuleIds: _stringList(
        json['candidate_rule_ids'],
        'candidate_rule_ids',
      ),
      excludedRuleIds: _stringList(
        json['excluded_rule_ids'],
        'excluded_rule_ids',
      ),
      ruleHits: _objectList(
        json['rule_hits'],
        'rule_hits',
      ).map(AblationRuleHit.fromJson).toList(growable: false),
      timelineEntry: AblationTimelineEntry.fromJson(
        _objectMap(json['timeline_entry'], 'timeline_entry'),
      ),
      action: action,
      profileContext: rawProfileContext == null
          ? null
          : AblationProfileContext.fromJson(
              _objectMap(rawProfileContext, 'profile_context'),
            ),
      patientInformation: patientInformation,
      handoffReport: handoffReport,
      retrievalStatus: retrievalStatus,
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
  final List<String> candidateRuleIds;
  final List<String> excludedRuleIds;
  final List<AblationRuleHit> ruleHits;
  final AblationTimelineEntry timelineEntry;
  final AblationAction? action;
  final AblationProfileContext? profileContext;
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

DateTime _requiredDateTime(Map<String, Object?> json, String key) {
  final value = _requiredString(json, key);
  final parsed = DateTime.tryParse(value);
  if (parsed == null) throw FormatException('$key is invalid');
  return parsed;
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

int? _nullableInt(Object? value, String key) {
  if (value == null) return null;
  if (value is! int) throw FormatException('$key is invalid');
  return value;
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
