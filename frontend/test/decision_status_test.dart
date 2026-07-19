import 'package:careon_web/src/models/message_response.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('backend decision status values map one-to-one', () {
    const values = <String>[
      'configuration_blocked',
      'urgent_evaluation',
      'contact_clinician',
      'needs_info',
      'abstain',
      'self_care',
    ];

    expect(
      values.map(DecisionStatus.fromJson).map((status) => status.wireValue),
      values,
    );
  });

  test('unknown backend status is rejected', () {
    expect(
      () => DecisionStatus.fromJson('unknown_status'),
      throwsA(isA<FormatException>()),
    );
  });

  test('configuration blocked response parses technical blockers only', () {
    final response = MessageResponse.fromJson(<String, Object?>{
      'status': 'configuration_blocked',
      'trace_id': '00000000-0000-0000-0000-000000000001',
      'structured_observation': null,
      'missing_fields': <Object?>[],
      'action': null,
      'fixed_message': null,
      'grounded_explanation': null,
      'rule_hits': <Object?>[],
      'citations': <Object?>[],
      'abstention_reason': 'configuration_not_ready',
      'configuration_blockers': <Object?>['activation_manifest_missing'],
    });

    expect(response.status, DecisionStatus.configurationBlocked);
    expect(response.configurationBlockers, <String>[
      'activation_manifest_missing',
    ]);
    expect(response.action, isNull);
    expect(response.groundedExplanation, isNull);
  });

  test('configuration blocked response rejects clinical output', () {
    expect(
      () => MessageResponse.fromJson(<String, Object?>{
        'status': 'configuration_blocked',
        'trace_id': '00000000-0000-0000-0000-000000000001',
        'structured_observation': null,
        'missing_fields': <Object?>[],
        'action': <String, Object?>{
          'code': 'FIXTURE_ACTION',
          'display_text': 'fixture-only action',
        },
        'fixed_message': null,
        'grounded_explanation': null,
        'rule_hits': <Object?>[],
        'citations': <Object?>[],
        'abstention_reason': 'configuration_not_ready',
        'configuration_blockers': <Object?>['activation_manifest_missing'],
      }),
      throwsA(isA<FormatException>()),
    );
  });
}
