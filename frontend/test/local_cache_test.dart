import 'package:careon_web/src/local_cache.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  setUp(() => SharedPreferences.setMockInitialValues(<String, Object>{}));

  test(
    'persists synthetic visit records and conversation summaries locally',
    () async {
      const store = SharedPreferencesCareonLocalDataStore();
      final visit = SyntheticVisitRecord(
        id: 'VISIT_AML_20260718',
        title: 'AML 퇴원 후 합성 내원 기록',
        department: '혈액종양내과',
        occurredAt: DateTime.utc(2026, 7, 18),
        profile: const <String, Object?>{
          'fixture_id': 'VISIT_AML_20260718',
          'latest_blood_test_date': '2026-07-18',
          'anc': <String, Object?>{'value': 0.3, 'unit': '10^9/L'},
        },
      );
      final conversation = CachedConversationSummary(
        sessionId: '00000000-0000-0000-0000-000000000001',
        title: '열이 39도예요',
        createdAt: DateTime.utc(2026, 7, 21, 9),
        updatedAt: DateTime.utc(2026, 7, 21, 9, 1),
        visitRecordId: visit.id,
        finalStatus: 'needs_info',
      );

      await store.writeVisitRecords(<SyntheticVisitRecord>[visit]);
      await store.writeSelectedVisitRecordId(visit.id);
      await store.upsertConversationSummary(conversation);

      expect(await store.readVisitRecords(), hasLength(1));
      expect((await store.readVisitRecords()).single.profile['anc'], isNotNull);
      expect(await store.readSelectedVisitRecordId(), visit.id);
      expect(
        (await store.readConversationSummaries()).single.title,
        '열이 39도예요',
      );
      expect(
        (await store.readConversationSummaries()).single.finalStatus,
        'needs_info',
      );
    },
  );

  test('rejects a cached hospital record that is not explicitly synthetic', () {
    expect(
      () => SyntheticVisitRecord.fromJson(<String, Object?>{
        'synthetic': false,
        'id': 'REAL_VISIT',
        'title': '내원 기록',
        'department': '혈액종양내과',
        'occurred_at': '2026-07-18T00:00:00.000Z',
        'profile': <String, Object?>{},
      }),
      throwsFormatException,
    );
  });
}
