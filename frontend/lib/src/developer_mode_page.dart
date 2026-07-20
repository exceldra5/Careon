import 'package:careon_web/src/api/vector_inspector_api.dart';
import 'package:careon_web/src/models/ablation_demo.dart';
import 'package:careon_web/src/vector_inspector_page.dart';
import 'package:flutter/material.dart';

class DeveloperModePage extends StatelessWidget {
  const DeveloperModePage({
    required this.responses,
    required this.events,
    this.vectorInspectorApi,
    super.key,
  });

  final List<AblationDemoResponse> responses;
  final List<String> events;
  final VectorInspectorApi? vectorInspectorApi;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('개발자 모드')),
    body: SafeArea(
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 900),
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              const _DeveloperNotice(),
              const SizedBox(height: 16),
              if (vectorInspectorApi case final api?) ...[
                Card(
                  child: ListTile(
                    leading: const Icon(Icons.storage_outlined),
                    title: const Text('Vector DB 보기'),
                    subtitle: const Text('인덱스, 청크와 검색 점수를 확인합니다.'),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => VectorInspectorPage(api: api),
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 16),
              ],
              if (events.isNotEmpty) ...[
                Text('기술 이벤트', style: Theme.of(context).textTheme.titleMedium),
                const SizedBox(height: 8),
                for (final event in events)
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: SelectableText(event),
                    ),
                  ),
                const SizedBox(height: 16),
              ],
              Text('대화 기술 응답', style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 8),
              if (responses.isEmpty)
                const Card(
                  child: Padding(
                    padding: EdgeInsets.all(20),
                    child: Text('아직 기록된 기술 응답이 없습니다.'),
                  ),
                )
              else
                for (final (index, response) in responses.indexed)
                  _ResponseCard(index: index + 1, response: response),
            ],
          ),
        ),
      ),
    ),
  );
}

class _DeveloperNotice extends StatelessWidget {
  const _DeveloperNotice();

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(14),
    decoration: BoxDecoration(
      color: Theme.of(context).colorScheme.surfaceContainerHighest,
      borderRadius: BorderRadius.circular(12),
    ),
    child: const Row(
      children: [
        Icon(Icons.code_outlined),
        SizedBox(width: 10),
        Expanded(child: Text('합성 ablation 기술 검토 화면입니다. 이 정보는 사용자용 안내가 아닙니다.')),
      ],
    ),
  );
}

class _ResponseCard extends StatelessWidget {
  const _ResponseCard({required this.index, required this.response});

  final int index;
  final AblationDemoResponse response;

  @override
  Widget build(BuildContext context) => Card(
    margin: const EdgeInsets.only(bottom: 14),
    child: Padding(
      padding: const EdgeInsets.all(18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('응답 $index', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 10),
          SelectableText('status: ${response.status.wireValue}'),
          SelectableText('retrieval: ${response.retrievalStatus}'),
          if (response.extraction case final extraction?) ...[
            const SizedBox(height: 8),
            for (final fact in extraction.readableFacts())
              SelectableText('${fact.key}: ${fact.value}'),
          ],
          for (final field in response.missingFields)
            SelectableText('missing: $field'),
          for (final ruleId in response.candidateRuleIds)
            SelectableText('candidate: $ruleId'),
          for (final ruleId in response.excludedRuleIds)
            SelectableText('excluded: $ruleId'),
          for (final hit in response.ruleHits)
            SelectableText('rule: ${hit.ruleId} · ${hit.ruleVersion}'),
          if (response.action case final action?) ...[
            SelectableText('action: ${action.messageId} · ${action.urgency}'),
            for (final sourceRef in action.sourceRefs)
              SelectableText('action_source: $sourceRef'),
          ],
          for (final information in response.patientInformation)
            SelectableText(
              'patient_information: ${information.informationId} · ${information.sourceRef}',
            ),
          if (response.handoffReport case final report?)
            SelectableText('handoff_report: ${report.reportId}'),
          for (final version in response.versions.entries)
            SelectableText('${version.key}: ${version.value}'),
          if (response.abstentionReason case final reason?)
            SelectableText('abstention: $reason'),
          SelectableText('trace_id: ${response.traceId}'),
          if (response.matches.isNotEmpty) ...[
            const Divider(height: 28),
            Text('검색 근거 ${response.matches.length}건'),
            const SizedBox(height: 8),
            for (final match in response.matches)
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    SelectableText(
                      '${match.documentId} · ${match.documentVersion}',
                    ),
                    SelectableText(match.locator),
                    SelectableText('score: ${match.score.toStringAsFixed(3)}'),
                    SelectableText(match.textPreview),
                  ],
                ),
              ),
          ],
        ],
      ),
    ),
  );
}
