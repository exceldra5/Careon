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
