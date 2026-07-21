import 'package:careon_web/src/local_cache.dart';
import 'package:careon_web/src/submission_presentation.dart';
import 'package:careon_web/src/visit_record_form_page.dart';
import 'package:flutter/material.dart';

sealed class CareonRecordsSelection {
  const CareonRecordsSelection();
}

class ConversationRecordsSelection extends CareonRecordsSelection {
  const ConversationRecordsSelection(this.summary);

  final CachedConversationSummary summary;
}

class VisitRecordsSelection extends CareonRecordsSelection {
  const VisitRecordsSelection(this.record);

  final SyntheticVisitRecord record;
}

class UpsertVisitRecordSelection extends CareonRecordsSelection {
  const UpsertVisitRecordSelection(this.record);

  final SyntheticVisitRecord record;
}

class StartConversationSelection extends CareonRecordsSelection {
  const StartConversationSelection();
}

class CareonRecordsPage extends StatelessWidget {
  const CareonRecordsPage({
    required this.conversations,
    required this.visitRecords,
    required this.selectedVisitRecordId,
    this.initialTab = 0,
    super.key,
  });

  final List<CachedConversationSummary> conversations;
  final List<SyntheticVisitRecord> visitRecords;
  final String? selectedVisitRecordId;
  final int initialTab;

  @override
  Widget build(BuildContext context) => DefaultTabController(
    length: 2,
    initialIndex: initialTab,
    child: Scaffold(
      appBar: AppBar(
        title: const Text('내 기록'),
        bottom: const TabBar(
          tabs: [
            Tab(icon: Icon(Icons.local_hospital_outlined), text: '내원 기록'),
            Tab(icon: Icon(Icons.chat_bubble_outline), text: '이전 대화'),
          ],
        ),
      ),
      body: TabBarView(
        children: [
          _VisitRecords(
            records: visitRecords,
            selectedVisitRecordId: selectedVisitRecordId,
          ),
          _ConversationRecords(conversations: conversations),
        ],
      ),
    ),
  );
}

class _ConversationRecords extends StatelessWidget {
  const _ConversationRecords({required this.conversations});

  final List<CachedConversationSummary> conversations;

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(20),
    children: [
      const Text('이전 대화를 선택하면 대화 내용과 의료진 전달용 요약을 다시 확인할 수 있습니다.'),
      const SizedBox(height: 8),
      if (conversations.isEmpty)
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const _EmptyRecord(text: '아직 저장된 대화가 없습니다.'),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: () =>
                  Navigator.of(context).pop(const StartConversationSelection()),
              icon: const Icon(Icons.add_comment_outlined),
              label: const Text('새 대화 시작'),
            ),
          ],
        )
      else
        for (final summary in conversations)
          Card(
            child: ListTile(
              leading: const Icon(Icons.chat_bubble_outline),
              title: Text(summary.title),
              subtitle: Text(
                '${_conversationStatus(summary.finalStatus)} · '
                '최근 대화 ${_dateTime(summary.updatedAt)}',
              ),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => Navigator.of(
                context,
              ).pop(ConversationRecordsSelection(summary)),
            ),
          ),
    ],
  );
}

String _conversationStatus(String? status) => switch (status) {
  'urgent_evaluation' || 'contact_clinician' => '의료진 확인 필요',
  'needs_info' => '추가 정보 필요',
  'abstain' => '안내 보류',
  'self_care' => '확인 완료',
  'configuration_blocked' => '안내 준비 중',
  _ => '상태 미확인',
};

class _VisitRecords extends StatelessWidget {
  const _VisitRecords({
    required this.records,
    required this.selectedVisitRecordId,
  });

  final List<SyntheticVisitRecord> records;
  final String? selectedVisitRecordId;

  Future<void> _openForm(
    BuildContext context, [
    SyntheticVisitRecord? initialRecord,
  ]) async {
    final record = await Navigator.of(context).push<SyntheticVisitRecord>(
      MaterialPageRoute<SyntheticVisitRecord>(
        builder: (_) => VisitRecordFormPage(initialRecord: initialRecord),
      ),
    );
    if (record != null && context.mounted) {
      Navigator.of(context).pop(UpsertVisitRecordSelection(record));
    }
  }

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(20),
    children: [
      const Text('개인 식별정보는 입력하지 마세요.'),
      const SizedBox(height: 12),
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          onPressed: () => _openForm(context),
          icon: const Icon(Icons.add),
          label: const Text('기록 추가'),
        ),
      ),
      const SizedBox(height: 12),
      if (records.isEmpty)
        const _EmptyRecord(text: '저장된 내원 기록이 없습니다.')
      else
        for (final record in records)
          Card(
            child: ExpansionTile(
              leading: const Icon(Icons.local_hospital_outlined),
              title: Text(visitRecordTitle(record)),
              subtitle: Text(
                '${record.department} · ${_date(record.occurredAt)}'
                '${record.id == selectedVisitRecordId ? ' · 사용 중' : ''}',
              ),
              childrenPadding: const EdgeInsets.fromLTRB(20, 0, 20, 16),
              children: [
                for (final fact in record.readableFacts())
                  Align(
                    alignment: Alignment.centerLeft,
                    child: Padding(
                      padding: const EdgeInsets.only(bottom: 5),
                      child: Text('• $fact'),
                    ),
                  ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    OutlinedButton.icon(
                      onPressed: () => _openForm(context, record),
                      icon: const Icon(Icons.edit_outlined),
                      label: const Text('수정'),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: FilledButton.tonalIcon(
                        onPressed: () => Navigator.of(
                          context,
                        ).pop(VisitRecordsSelection(record)),
                        icon: const Icon(Icons.link),
                        label: const Text('이 기록을 새 채팅에서 참고'),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
    ],
  );
}

class _EmptyRecord extends StatelessWidget {
  const _EmptyRecord({required this.text});

  final String text;

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(padding: const EdgeInsets.all(16), child: Text(text)),
  );
}

String _date(DateTime value) =>
    '${value.year.toString().padLeft(4, '0')}-'
    '${value.month.toString().padLeft(2, '0')}-'
    '${value.day.toString().padLeft(2, '0')}';

String _dateTime(DateTime value) =>
    '${_date(value)} '
    '${value.hour.toString().padLeft(2, '0')}:'
    '${value.minute.toString().padLeft(2, '0')}';
