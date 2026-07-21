import 'package:careon_web/src/local_cache.dart';
import 'package:careon_web/src/models/ablation_demo.dart';

final _internalLabelPattern = RegExp(
  r'\b(?:ablation|synthetic|fixture|demo|test)\b|합성|데모|테스트',
  caseSensitive: false,
);

String patientFacingLabel(String value, {required String fallback}) {
  final cleaned = value
      .replaceAll(_internalLabelPattern, '')
      .replaceAll(RegExp(r'\s+'), ' ')
      .trim();
  return cleaned.isEmpty ? fallback : cleaned;
}

String visitRecordTitle(SyntheticVisitRecord record) =>
    patientFacingLabel(record.title, fallback: '최근 ${record.department} 내원 기록');

String patientFacingFact(String value) =>
    patientFacingLabel(value, fallback: '내원 기록에서 확인한 정보');

List<String> additionalSymptomExamples(
  AblationExtraction? extraction, {
  int limit = 5,
}) {
  if (limit <= 0) return const <String>[];
  final bleedingWasChecked =
      extraction != null &&
      <bool?>[
        extraction.epistaxisPresent,
        extraction.gingivalBleedingPresent,
        extraction.increasedBruisingPresent,
        extraction.hematuriaPresent,
        extraction.hematocheziaPresent,
        extraction.petechiaePresent,
      ].any((value) => value != null);
  final candidates = <(String, bool)>[
    (
      '평소보다 높은 체온 또는 측정한 체온',
      extraction?.reportedTemperatureCelsius != null ||
          extraction?.feverPresent != null,
    ),
    ('숨이 참', extraction?.dyspneaPresent != null),
    ('코피·잇몸 출혈·혈뇨·혈변', bleedingWasChecked),
    ('반복되는 구토', extraction?.vomitingPresent != null),
    ('가슴 두근거림', extraction?.palpitationsPresent != null),
    (
      '입안 통증이나 구강 궤양',
      extraction?.oralPainPresent != null ||
          extraction?.oralUlcerPresent != null,
    ),
    ('새로 생긴 발진', extraction?.rashPresent != null),
    ('심한 피로', extraction?.fatigueScore != null),
    ('설사', extraction?.diarrheaPresent != null),
    ('구역감', extraction?.nauseaPresent != null),
  ];
  final examples = candidates
      .where((candidate) => !candidate.$2)
      .map((candidate) => candidate.$1)
      .take(limit)
      .toList(growable: false);
  return examples.isEmpty ? const <String>['새로 생기거나 이전보다 심해진 변화'] : examples;
}

String buildPatientHandoffMarkdown(AblationHandoffReport report) {
  final buffer = StringBuffer()
    ..writeln('# 의료진 전달용 요약')
    ..writeln()
    ..writeln('## 확인한 내용');
  if (report.confirmedFacts.isEmpty) {
    buffer.writeln('- 확인된 항목이 없습니다.');
  } else {
    for (final fact in report.confirmedFacts) {
      buffer.writeln('- ${patientFacingFact(fact)}');
    }
  }
  buffer
    ..writeln()
    ..writeln('## 지금 해야 할 일');
  for (final step in report.nextSteps) {
    buffer.writeln('- ${patientFacingFact(step)}');
  }
  buffer
    ..writeln()
    ..writeln('## 대화에서 전달한 내용');
  for (final message in report.conversation) {
    buffer.writeln('- $message');
  }
  if (report.patientProfile.readableFacts().isNotEmpty) {
    buffer
      ..writeln()
      ..writeln('## 참고 내원 기록');
    for (final fact in report.patientProfile.readableFacts()) {
      buffer.writeln('- ${patientFacingFact(fact)}');
    }
  }
  if (report.evidence.isNotEmpty) {
    buffer
      ..writeln()
      ..writeln('## 참고 정보')
      ..writeln('- 검토된 의료 근거 ${report.evidence.length}건을 참고했습니다.');
  }
  buffer
    ..writeln()
    ..writeln('CareON은 의료진의 진단이나 치료를 대신하지 않습니다.');
  return buffer.toString().trimRight();
}
