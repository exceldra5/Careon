import 'package:careon_web/src/api/careon_api.dart';
import 'package:careon_web/src/app.dart';
import 'package:careon_web/src/models/message_response.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeCareonApi implements CareonApi {
  int sendCount = 0;

  @override
  Future<String> createSyntheticSession() async =>
      '00000000-0000-0000-0000-000000000001';

  @override
  Future<MessageResponse> sendSyntheticMessage({
    required String sessionId,
    required String message,
  }) async {
    sendCount += 1;
    return MessageResponse.fromJson(<String, Object?>{
      'status': 'configuration_blocked',
      'trace_id': '00000000-0000-0000-0000-000000000002',
      'structured_observation': null,
      'missing_fields': <Object?>[],
      'action': null,
      'fixed_message': null,
      'grounded_explanation': null,
      'rule_hits': <Object?>[],
      'citations': <Object?>[],
      'abstention_reason': 'configuration_not_ready',
      'configuration_blockers': <Object?>['approved_artifacts_missing'],
    });
  }
}

void main() {
  testWidgets('configuration blocked state never renders clinical output', (
    tester,
  ) async {
    final api = FakeCareonApi();
    await tester.pumpWidget(CareonApp(api: api));

    expect(find.text('CareON'), findsOneWidget);
    expect(find.byType(TextField), findsOneWidget);

    await tester.enterText(find.byType(TextField), 'fixture-only input');
    await tester.tap(find.text('보내기'));
    await tester.pumpAndSettle();

    expect(api.sendCount, 1);
    expect(find.text('구성 준비 중'), findsOneWidget);
    expect(find.text('현재 임상 구성이 준비되지 않았습니다.'), findsOneWidget);
    expect(find.text('approved_artifacts_missing'), findsOneWidget);
    expect(find.textContaining('자가관리'), findsNothing);
    expect(find.textContaining('fixture-only action'), findsNothing);
  });
}
