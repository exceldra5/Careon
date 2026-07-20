import 'package:careon_web/src/design_system.dart';
import 'package:careon_web/src/models/ablation_demo.dart';
import 'package:careon_web/src/models/message_response.dart';
import 'package:flutter/material.dart';

enum CareonPipelineStage {
  inputSafety,
  structuring,
  ruleCheck,
  evidenceSearch,
  explanation,
  history,
}

enum CareonPipelineBranch { none, moreInfo, fixedGuidance, grounded, abstain }

class CareonPipelineProgress {
  const CareonPipelineProgress({
    required this.completedStages,
    required this.activeBranch,
    required this.reportReady,
  });

  factory CareonPipelineProgress.idle() => const CareonPipelineProgress(
    completedStages: <CareonPipelineStage>{},
    activeBranch: CareonPipelineBranch.none,
    reportReady: false,
  );

  factory CareonPipelineProgress.fromResponse(AblationDemoResponse? response) {
    if (response == null) return CareonPipelineProgress.idle();
    return CareonPipelineProgress.fromDecision(
      status: response.status,
      retrievalStatus: response.retrievalStatus,
      hasReport: response.handoffReport != null,
    );
  }

  factory CareonPipelineProgress.fromDecision({
    required DecisionStatus status,
    required String retrievalStatus,
    required bool hasReport,
  }) {
    final completed = <CareonPipelineStage>{CareonPipelineStage.inputSafety};
    if (status != DecisionStatus.configurationBlocked) {
      completed
        ..add(CareonPipelineStage.structuring)
        ..add(CareonPipelineStage.ruleCheck)
        ..add(CareonPipelineStage.history);
    }
    final branch = switch (status) {
      DecisionStatus.needsInfo => CareonPipelineBranch.moreInfo,
      DecisionStatus.urgentEvaluation ||
      DecisionStatus.contactClinician => CareonPipelineBranch.fixedGuidance,
      DecisionStatus.selfCare when retrievalStatus == 'grounded' =>
        CareonPipelineBranch.grounded,
      _ => CareonPipelineBranch.abstain,
    };
    if (branch == CareonPipelineBranch.grounded) {
      completed
        ..add(CareonPipelineStage.evidenceSearch)
        ..add(CareonPipelineStage.explanation);
    } else if (retrievalStatus == 'grounded' &&
        branch != CareonPipelineBranch.fixedGuidance) {
      completed.add(CareonPipelineStage.evidenceSearch);
    }
    return CareonPipelineProgress(
      completedStages: Set.unmodifiable(completed),
      activeBranch: branch,
      reportReady: hasReport,
    );
  }

  final Set<CareonPipelineStage> completedStages;
  final CareonPipelineBranch activeBranch;
  final bool reportReady;
}

class CareonPipelinePage extends StatelessWidget {
  const CareonPipelinePage({required this.latestResponse, super.key});

  final AblationDemoResponse? latestResponse;

  @override
  Widget build(BuildContext context) {
    final progress = CareonPipelineProgress.fromResponse(latestResponse);
    return Scaffold(
      key: const ValueKey('careon-pipeline-page'),
      appBar: AppBar(title: const Text('CareON 작동 방식')),
      body: LayoutBuilder(
        builder: (context, constraints) => SingleChildScrollView(
          padding: EdgeInsets.symmetric(
            horizontal: constraints.maxWidth >= 900 ? 32 : 18,
            vertical: 22,
          ),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 1180),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const _PipelineHero(),
                  const SizedBox(height: 22),
                  _PipelineFlow(progress: progress),
                  const SizedBox(height: 22),
                  const _RoleBoundary(),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _PipelineHero extends StatelessWidget {
  const _PipelineHero();

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(22),
    decoration: BoxDecoration(
      color: CareonColors.primarySoft,
      borderRadius: BorderRadius.circular(20),
    ),
    child: const Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'CareON은 어떻게 답변을 만들까요?',
          style: TextStyle(fontSize: 24, fontWeight: FontWeight.w800),
        ),
        SizedBox(height: 8),
        Text(
          '대화와 내원 기록을 함께 살피고, 안전 규칙과 검토된 의료 근거를 순서대로 확인합니다.',
          style: TextStyle(fontSize: 15, height: 1.5),
        ),
        SizedBox(height: 15),
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              Icons.verified_user_outlined,
              color: CareonColors.primaryStrong,
            ),
            SizedBox(width: 9),
            Expanded(
              child: Text(
                'AI가 임의로 위험도를 결정하지 않습니다.',
                style: TextStyle(fontWeight: FontWeight.w800),
              ),
            ),
          ],
        ),
      ],
    ),
  );
}

class _PipelineFlow extends StatelessWidget {
  const _PipelineFlow({required this.progress});

  final CareonPipelineProgress progress;

  static const _stages = <(CareonPipelineStage, String, String, IconData)>[
    (
      CareonPipelineStage.inputSafety,
      '1. 입력 안전 확인',
      '의료 증상과 다른 요청을 구분하고 입력 내용을 안전하게 보존합니다.',
      Icons.shield_outlined,
    ),
    (
      CareonPipelineStage.structuring,
      '2. 건강 정보 정리',
      'LLM이 체온, 증상, 시점과 정도를 구조화합니다.',
      Icons.auto_awesome_outlined,
    ),
    (
      CareonPipelineStage.ruleCheck,
      '3. 안전 규칙 확인',
      'Rule Engine이 위험 단계와 필요한 행동을 결정합니다.',
      Icons.rule_outlined,
    ),
    (
      CareonPipelineStage.evidenceSearch,
      '4. 검토된 근거 검색',
      'RAG가 검토된 의료 문서 안에서 관련 근거만 찾습니다.',
      Icons.manage_search_outlined,
    ),
    (
      CareonPipelineStage.explanation,
      '5. 이해하기 쉬운 설명',
      '확인된 근거 범위 안에서 안내 이유를 이해하기 쉽게 보여 줍니다.',
      Icons.forum_outlined,
    ),
    (
      CareonPipelineStage.history,
      '6. 대화·판정 이력 저장',
      '대화와 확인 과정을 연결해 의료진 전달용 요약을 준비합니다.',
      Icons.history_rounded,
    ),
  ];

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final wide = constraints.maxWidth >= 900;
      if (!wide) {
        return Column(
          children: [
            for (final (index, stage) in _stages.indexed) ...[
              _StageCard(
                stage: stage.$1,
                title: stage.$2,
                description: stage.$3,
                icon: stage.$4,
                complete: progress.completedStages.contains(stage.$1),
              ),
              if (index == 2) ...[
                const SizedBox(height: 10),
                _DecisionBranches(progress: progress),
              ],
              if (index != _stages.length - 1)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 7),
                  child: Icon(
                    Icons.arrow_downward_rounded,
                    color: CareonColors.inkMuted,
                  ),
                ),
            ],
            if (progress.reportReady) ...[
              const SizedBox(height: 12),
              const _ReportReadyCard(),
            ],
          ],
        );
      }
      return Column(
        children: [
          _StageRow(stages: _stages.take(3).toList(), progress: progress),
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 12),
            child: Icon(
              Icons.arrow_downward_rounded,
              color: CareonColors.inkMuted,
            ),
          ),
          _DecisionBranches(progress: progress),
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 12),
            child: Icon(
              Icons.arrow_downward_rounded,
              color: CareonColors.inkMuted,
            ),
          ),
          _StageRow(stages: _stages.skip(3).toList(), progress: progress),
          if (progress.reportReady) ...[
            const SizedBox(height: 14),
            const _ReportReadyCard(),
          ],
        ],
      );
    },
  );
}

class _StageRow extends StatelessWidget {
  const _StageRow({required this.stages, required this.progress});

  final List<(CareonPipelineStage, String, String, IconData)> stages;
  final CareonPipelineProgress progress;

  @override
  Widget build(BuildContext context) => Row(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      for (final (index, stage) in stages.indexed) ...[
        Expanded(
          child: _StageCard(
            stage: stage.$1,
            title: stage.$2,
            description: stage.$3,
            icon: stage.$4,
            complete: progress.completedStages.contains(stage.$1),
          ),
        ),
        if (index != stages.length - 1)
          const Padding(
            padding: EdgeInsets.symmetric(horizontal: 8),
            child: Icon(
              Icons.arrow_forward_rounded,
              color: CareonColors.inkMuted,
            ),
          ),
      ],
    ],
  );
}

class _StageCard extends StatelessWidget {
  const _StageCard({
    required this.stage,
    required this.title,
    required this.description,
    required this.icon,
    required this.complete,
  });

  final CareonPipelineStage stage;
  final String title;
  final String description;
  final IconData icon;
  final bool complete;

  @override
  Widget build(BuildContext context) => Semantics(
    label: '$title. $description${complete ? '. 현재 대화에서 확인됨' : ''}',
    child: AnimatedContainer(
      duration: const Duration(milliseconds: 180),
      width: double.infinity,
      constraints: const BoxConstraints(minHeight: 148),
      padding: const EdgeInsets.all(17),
      decoration: BoxDecoration(
        color: complete ? CareonColors.primarySoft : CareonColors.surface,
        border: Border.all(
          color: complete ? CareonColors.primary : CareonColors.border,
        ),
        borderRadius: BorderRadius.circular(17),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            complete ? Icons.check_circle_rounded : icon,
            color: complete
                ? CareonColors.primaryStrong
                : CareonColors.inkMuted,
          ),
          const SizedBox(height: 12),
          Text(title, style: const TextStyle(fontWeight: FontWeight.w800)),
          const SizedBox(height: 7),
          Text(
            description,
            style: const TextStyle(
              color: CareonColors.inkMuted,
              fontSize: 13,
              height: 1.45,
            ),
          ),
        ],
      ),
    ),
  );
}

class _DecisionBranches extends StatelessWidget {
  const _DecisionBranches({required this.progress});

  final CareonPipelineProgress progress;

  @override
  Widget build(BuildContext context) {
    const branches = <(CareonPipelineBranch, String, IconData)>[
      (CareonPipelineBranch.moreInfo, '추가 질문', Icons.help_outline_rounded),
      (
        CareonPipelineBranch.fixedGuidance,
        '승인된 고정 안내',
        Icons.priority_high_rounded,
      ),
      (CareonPipelineBranch.grounded, '근거가 있는 설명', Icons.menu_book_outlined),
      (
        CareonPipelineBranch.abstain,
        '답변 보류 또는 의료진 연결',
        Icons.pause_circle_outline_rounded,
      ),
    ];
    return Semantics(
      label: '안전 규칙 확인 이후 가능한 처리 분기',
      child: Container(
        width: double.infinity,
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: CareonColors.surfaceSubtle,
          borderRadius: BorderRadius.circular(17),
        ),
        child: Wrap(
          alignment: WrapAlignment.center,
          spacing: 10,
          runSpacing: 10,
          children: [
            for (final branch in branches)
              Chip(
                avatar: Icon(branch.$3, size: 17),
                label: Text(branch.$2),
                backgroundColor: progress.activeBranch == branch.$1
                    ? CareonColors.primarySoft
                    : CareonColors.surface,
                side: BorderSide(
                  color: progress.activeBranch == branch.$1
                      ? CareonColors.primary
                      : CareonColors.border,
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _ReportReadyCard extends StatelessWidget {
  const _ReportReadyCard();

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: CareonColors.primarySoft,
      border: Border.all(color: CareonColors.primary),
      borderRadius: BorderRadius.circular(16),
    ),
    child: const Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        Icon(Icons.description_outlined, color: CareonColors.primaryStrong),
        SizedBox(width: 9),
        Text(
          '의료진 전달용 요약이 준비되었습니다.',
          style: TextStyle(fontWeight: FontWeight.w800),
        ),
      ],
    ),
  );
}

class _RoleBoundary extends StatelessWidget {
  const _RoleBoundary();

  @override
  Widget build(BuildContext context) {
    const roles = <(String, String)>[
      ('LLM', '말에서 건강 정보를 정리합니다.'),
      ('안전 규칙', '위험 단계와 행동을 결정합니다.'),
      ('RAG', '검토된 문서에서 설명 근거를 확인합니다.'),
      ('의료진 전달', '누적 정보와 확인 과정을 요약합니다.'),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('각 기술이 맡는 역할', style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: 12),
        LayoutBuilder(
          builder: (context, constraints) {
            final itemWidth = constraints.maxWidth >= 760
                ? (constraints.maxWidth - 36) / 4
                : constraints.maxWidth;
            return Wrap(
              spacing: 12,
              runSpacing: 12,
              children: [
                for (final role in roles)
                  SizedBox(
                    width: itemWidth,
                    child: Container(
                      padding: const EdgeInsets.all(16),
                      decoration: BoxDecoration(
                        color: CareonColors.surface,
                        border: Border.all(color: CareonColors.border),
                        borderRadius: BorderRadius.circular(15),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            role.$1,
                            style: const TextStyle(fontWeight: FontWeight.w800),
                          ),
                          const SizedBox(height: 6),
                          Text(
                            role.$2,
                            style: const TextStyle(
                              color: CareonColors.inkMuted,
                              fontSize: 13,
                              height: 1.45,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
              ],
            );
          },
        ),
      ],
    );
  }
}
