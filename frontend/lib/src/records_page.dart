import 'package:careon_web/src/local_cache.dart';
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

class CareonRecordsPage extends StatelessWidget {
  const CareonRecordsPage({
    required this.conversations,
    required this.visitRecords,
    required this.selectedVisitRecordId,
    super.key,
  });

  final List<CachedConversationSummary> conversations;
  final List<SyntheticVisitRecord> visitRecords;
  final String? selectedVisitRecordId;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('채팅 및 내원 기록')),
    body: ListView(
      padding: const EdgeInsets.all(20),
      children: [
        Text('채팅 기록', style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: 8),
        if (conversations.isEmpty)
          const _EmptyRecord(text: '저장된 채팅 기록이 없습니다.')
        else
          for (final summary in conversations)
            Card(
              child: ListTile(
                leading: const Icon(Icons.chat_bubble_outline),
                title: Text(summary.title),
                subtitle: Text('최근 대화 ${_dateTime(summary.updatedAt)}'),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => Navigator.of(
                  context,
                ).pop(ConversationRecordsSelection(summary)),
              ),
            ),
        const SizedBox(height: 28),
        Text('병원 내원 기록', style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: 4),
        const Text('합성 데모 기록만 로컬에 보관합니다. 실제 환자정보를 입력하지 마세요.'),
        const SizedBox(height: 8),
        if (visitRecords.isEmpty)
          const _EmptyRecord(text: '저장된 합성 내원 기록이 없습니다.')
        else
          for (final record in visitRecords)
            Card(
              child: ExpansionTile(
                leading: const Icon(Icons.local_hospital_outlined),
                title: Text(record.title),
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
                  SizedBox(
                    width: double.infinity,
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
            ),
      ],
    ),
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
