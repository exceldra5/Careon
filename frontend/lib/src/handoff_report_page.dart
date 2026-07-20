import 'package:careon_web/src/design_system.dart';
import 'package:careon_web/src/models/ablation_demo.dart';
import 'package:careon_web/src/report_export.dart';
import 'package:careon_web/src/submission_presentation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

class CareonHandoffReportPage extends StatelessWidget {
  const CareonHandoffReportPage({required this.report, super.key});

  final AblationHandoffReport? report;

  @override
  Widget build(BuildContext context) {
    final current = report;
    return Scaffold(
      key: const ValueKey('careon-handoff-page'),
      appBar: AppBar(title: const Text('의료진 전달용 요약')),
      body: current == null
          ? const _EmptyReport()
          : _ReportContent(report: current),
    );
  }
}

class _EmptyReport extends StatelessWidget {
  const _EmptyReport();

  @override
  Widget build(BuildContext context) => Center(
    child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 520),
      child: const Padding(
        padding: EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.description_outlined,
              size: 48,
              color: CareonColors.inkMuted,
            ),
            SizedBox(height: 16),
            Text(
              '아직 생성된 의료진 전달용 요약이 없습니다.',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800),
            ),
            SizedBox(height: 8),
            Text(
              '대화에서 의료진 확인이 필요한 상황이 정리되면 이곳에서 확인할 수 있습니다.',
              textAlign: TextAlign.center,
              style: TextStyle(color: CareonColors.inkMuted, height: 1.5),
            ),
          ],
        ),
      ),
    ),
  );
}

class _ReportContent extends StatelessWidget {
  const _ReportContent({required this.report});

  final AblationHandoffReport report;

  @override
  Widget build(BuildContext context) {
    final markdown = buildPatientHandoffMarkdown(report);
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 900),
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 32),
          children: [
            const _ReportIntro(),
            const SizedBox(height: 16),
            _ReportSection(
              icon: Icons.check_circle_outline,
              title: '확인한 내용',
              items: report.confirmedFacts.map(patientFacingFact).toList(),
            ),
            const SizedBox(height: 12),
            _ReportSection(
              icon: Icons.priority_high_rounded,
              title: '지금 해야 할 일',
              items: report.nextSteps.map(patientFacingFact).toList(),
              danger: true,
            ),
            const SizedBox(height: 12),
            _ReportSection(
              icon: Icons.chat_bubble_outline_rounded,
              title: '대화에서 전달한 내용',
              items: report.conversation,
            ),
            if (report.patientProfile.readableFacts().isNotEmpty) ...[
              const SizedBox(height: 12),
              _ReportSection(
                icon: Icons.local_hospital_outlined,
                title: '참고 내원 기록',
                items: report.patientProfile
                    .readableFacts()
                    .map(patientFacingFact)
                    .toList(),
              ),
            ],
            if (report.evidence.isNotEmpty) ...[
              const SizedBox(height: 12),
              _ReportSection(
                icon: Icons.menu_book_outlined,
                title: '참고 정보',
                items: <String>[
                  '검토된 의료 근거 ${report.evidence.length}건을 참고했습니다.',
                ],
              ),
            ],
            const SizedBox(height: 18),
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                FilledButton.tonalIcon(
                  onPressed: () => downloadReportMarkdown(
                    filename: 'careon-handoff.md',
                    markdown: markdown,
                  ),
                  icon: const Icon(Icons.download_rounded),
                  label: const Text('요약 저장'),
                ),
                OutlinedButton.icon(
                  onPressed: printReport,
                  icon: const Icon(Icons.print_rounded),
                  label: const Text('인쇄'),
                ),
                OutlinedButton.icon(
                  onPressed: () async {
                    await Clipboard.setData(ClipboardData(text: markdown));
                    if (context.mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('요약을 복사했습니다.')),
                      );
                    }
                  },
                  icon: const Icon(Icons.copy_rounded),
                  label: const Text('복사'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _ReportIntro extends StatelessWidget {
  const _ReportIntro();

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(18),
    decoration: BoxDecoration(
      color: CareonColors.primarySoft,
      borderRadius: BorderRadius.circular(16),
    ),
    child: const Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(Icons.description_outlined, color: CareonColors.primaryStrong),
        SizedBox(width: 12),
        Expanded(
          child: Text(
            '대화에서 확인한 건강 변화와 내원 기록을 의료진에게 보여 주기 쉽게 정리했습니다. '
            '실제 전송은 이루어지지 않습니다.',
            style: TextStyle(height: 1.5),
          ),
        ),
      ],
    ),
  );
}

class _ReportSection extends StatelessWidget {
  const _ReportSection({
    required this.icon,
    required this.title,
    required this.items,
    this.danger = false,
  });

  final IconData icon;
  final String title;
  final List<String> items;
  final bool danger;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(18),
    decoration: BoxDecoration(
      color: danger ? CareonColors.dangerSoft : CareonColors.surface,
      border: Border.all(
        color: danger
            ? CareonColors.danger.withValues(alpha: 0.25)
            : CareonColors.border,
      ),
      borderRadius: BorderRadius.circular(16),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(
              icon,
              size: 21,
              color: danger ? CareonColors.danger : CareonColors.primaryStrong,
            ),
            const SizedBox(width: 9),
            Text(
              title,
              style: Theme.of(
                context,
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
            ),
          ],
        ),
        const SizedBox(height: 12),
        if (items.isEmpty)
          const Text('확인된 항목이 없습니다.')
        else
          for (final item in items)
            Padding(
              padding: const EdgeInsets.only(bottom: 7),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('• '),
                  Expanded(
                    child: Text(item, style: const TextStyle(height: 1.45)),
                  ),
                ],
              ),
            ),
      ],
    ),
  );
}
