import 'package:careon_web/src/design_system.dart';
import 'package:flutter/material.dart';

class CareonStartPage extends StatelessWidget {
  const CareonStartPage({required this.onStart, super.key});

  final VoidCallback onStart;

  @override
  Widget build(BuildContext context) => Scaffold(
    key: const ValueKey('careon-start-page'),
    body: SafeArea(
      child: LayoutBuilder(
        builder: (context, constraints) => SingleChildScrollView(
          padding: EdgeInsets.symmetric(
            horizontal: constraints.maxWidth >= 900 ? 56 : 22,
            vertical: constraints.maxWidth >= 900 ? 36 : 24,
          ),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 1180),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const _StartWordmark(),
                  SizedBox(height: constraints.maxWidth >= 900 ? 58 : 38),
                  if (constraints.maxWidth >= 900)
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.center,
                      children: [
                        Expanded(
                          flex: 10,
                          child: _StartIntroduction(onStart: onStart),
                        ),
                        const SizedBox(width: 58),
                        const Expanded(flex: 9, child: _CarePreview()),
                      ],
                    )
                  else ...[
                    _StartIntroduction(onStart: onStart),
                    const SizedBox(height: 34),
                    const _CarePreview(),
                  ],
                  const SizedBox(height: 32),
                  const _SafetyNotice(),
                ],
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

class _StartWordmark extends StatelessWidget {
  const _StartWordmark();

  @override
  Widget build(BuildContext context) => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      Container(
        width: 42,
        height: 42,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: CareonColors.primary,
          borderRadius: BorderRadius.circular(14),
          boxShadow: const [
            BoxShadow(
              color: Color(0x220B746A),
              blurRadius: 18,
              offset: Offset(0, 8),
            ),
          ],
        ),
        child: const Icon(
          Icons.favorite_outline_rounded,
          color: Colors.white,
          size: 24,
        ),
      ),
      const SizedBox(width: 12),
      Text(
        'CareON',
        style: Theme.of(context).textTheme.headlineSmall?.copyWith(
          fontWeight: FontWeight.w800,
          letterSpacing: -0.5,
        ),
      ),
    ],
  );
}

class _StartIntroduction extends StatelessWidget {
  const _StartIntroduction({required this.onStart});

  final VoidCallback onStart;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Container(
        padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 8),
        decoration: const ShapeDecoration(
          color: CareonColors.primarySoft,
          shape: StadiumBorder(),
        ),
        child: const Wrap(
          spacing: 7,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Icon(
              Icons.health_and_safety_outlined,
              color: CareonColors.primaryStrong,
              size: 18,
            ),
            Text(
              '퇴원 후 건강 변화 지원',
              style: TextStyle(
                color: CareonColors.primaryStrong,
                fontWeight: FontWeight.w800,
              ),
            ),
          ],
        ),
      ),
      const SizedBox(height: 22),
      Text(
        '퇴원 후 건강 변화, 혼자 정리하지 마세요',
        style: Theme.of(context).textTheme.displaySmall?.copyWith(
          color: CareonColors.ink,
          fontWeight: FontWeight.w800,
          height: 1.18,
          letterSpacing: -1.2,
        ),
      ),
      const SizedBox(height: 18),
      Text(
        'CareON은 내원 기록과 대화를 함께 참고해 건강 변화를 정리하고, '
        '필요한 다음 단계와 의료진에게 전달할 내용을 준비할 수 있도록 도와드려요.',
        style: Theme.of(context).textTheme.bodyLarge?.copyWith(
          color: CareonColors.inkMuted,
          height: 1.65,
        ),
      ),
      const SizedBox(height: 28),
      const _FeatureList(),
      const SizedBox(height: 30),
      ConstrainedBox(
        constraints: const BoxConstraints(minWidth: 210),
        child: FilledButton.icon(
          key: const ValueKey('careon-start-button'),
          onPressed: onStart,
          icon: const Icon(Icons.arrow_forward_rounded),
          label: const Padding(
            padding: EdgeInsets.symmetric(vertical: 4),
            child: Text('CareON 시작하기'),
          ),
        ),
      ),
    ],
  );
}

class _FeatureList extends StatelessWidget {
  const _FeatureList();

  @override
  Widget build(BuildContext context) => const Column(
    children: [
      _FeatureItem(
        icon: Icons.folder_shared_outlined,
        title: '내원 기록을 참고해요',
        description: '선택한 기록을 새 대화의 배경 정보로 연결해요.',
      ),
      SizedBox(height: 14),
      _FeatureItem(
        icon: Icons.chat_bubble_outline_rounded,
        title: '건강 변화를 대화로 남겨요',
        description: '증상, 체온, 변화 시점을 편한 말로 입력할 수 있어요.',
      ),
      SizedBox(height: 14),
      _FeatureItem(
        icon: Icons.task_alt_rounded,
        title: '필요한 다음 단계를 확인해요',
        description: '검토된 안전 규칙과 근거에 따라 필요한 내용을 정리해요.',
      ),
    ],
  );
}

class _FeatureItem extends StatelessWidget {
  const _FeatureItem({
    required this.icon,
    required this.title,
    required this.description,
  });

  final IconData icon;
  final String title;
  final String description;

  @override
  Widget build(BuildContext context) => Row(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Container(
        width: 42,
        height: 42,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: CareonColors.surface,
          border: Border.all(color: CareonColors.border),
          borderRadius: BorderRadius.circular(13),
        ),
        child: Icon(icon, color: CareonColors.primary, size: 21),
      ),
      const SizedBox(width: 13),
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(title, style: const TextStyle(fontWeight: FontWeight.w800)),
            const SizedBox(height: 3),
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
    ],
  );
}

class _CarePreview extends StatelessWidget {
  const _CarePreview();

  @override
  Widget build(BuildContext context) => DecoratedBox(
    decoration: BoxDecoration(
      gradient: const LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [Color(0xFFDDF0EB), Color(0xFFF2EDE6)],
      ),
      borderRadius: BorderRadius.circular(32),
      border: Border.all(color: const Color(0xFFC9DDD7)),
    ),
    child: Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const _PreviewRecordCard(),
          const SizedBox(height: 16),
          Align(
            alignment: Alignment.centerRight,
            child: Container(
              constraints: const BoxConstraints(maxWidth: 280),
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 13),
              decoration: BoxDecoration(
                color: CareonColors.primary,
                borderRadius: BorderRadius.circular(
                  18,
                ).copyWith(bottomRight: const Radius.circular(5)),
              ),
              child: const Text(
                '오늘 아침부터 체온이 평소보다 높아요',
                style: TextStyle(
                  color: Colors.white,
                  fontWeight: FontWeight.w700,
                  height: 1.4,
                ),
              ),
            ),
          ),
          const SizedBox(height: 16),
          const _PreviewResponseCard(),
        ],
      ),
    ),
  );
}

class _PreviewRecordCard extends StatelessWidget {
  const _PreviewRecordCard();

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(17),
    decoration: BoxDecoration(
      color: CareonColors.surface.withValues(alpha: 0.92),
      borderRadius: BorderRadius.circular(19),
      border: Border.all(color: Colors.white),
    ),
    child: const Row(
      children: [
        _PreviewIcon(icon: Icons.local_hospital_outlined),
        SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                '최근 내원 기록 참고 중',
                style: TextStyle(fontWeight: FontWeight.w800),
              ),
              SizedBox(height: 3),
              Text(
                '혈액종양내과 · 퇴원 후 관리',
                style: TextStyle(color: CareonColors.inkMuted, fontSize: 12),
              ),
            ],
          ),
        ),
        Icon(Icons.check_circle_rounded, color: CareonColors.primary, size: 21),
      ],
    ),
  );
}

class _PreviewResponseCard extends StatelessWidget {
  const _PreviewResponseCard();

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(18),
    decoration: BoxDecoration(
      color: CareonColors.surface,
      borderRadius: BorderRadius.circular(
        20,
      ).copyWith(bottomLeft: const Radius.circular(5)),
      border: Border.all(color: CareonColors.border),
      boxShadow: const [
        BoxShadow(
          color: Color(0x10000000),
          blurRadius: 18,
          offset: Offset(0, 8),
        ),
      ],
    ),
    child: const Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            _PreviewIcon(icon: Icons.favorite_outline_rounded),
            SizedBox(width: 10),
            Expanded(
              child: Text(
                '건강 변화 확인',
                style: TextStyle(fontWeight: FontWeight.w800),
              ),
            ),
          ],
        ),
        SizedBox(height: 13),
        Text(
          '평소 체온과 현재 체온이 몇 도인지 알려 주세요. '
          '관련 내원 기록과 함께 확인할게요.',
          style: TextStyle(height: 1.55),
        ),
      ],
    ),
  );
}

class _PreviewIcon extends StatelessWidget {
  const _PreviewIcon({required this.icon});

  final IconData icon;

  @override
  Widget build(BuildContext context) => Container(
    width: 34,
    height: 34,
    alignment: Alignment.center,
    decoration: BoxDecoration(
      color: CareonColors.primarySoft,
      borderRadius: BorderRadius.circular(11),
    ),
    child: Icon(icon, color: CareonColors.primary, size: 18),
  );
}

class _SafetyNotice extends StatelessWidget {
  const _SafetyNotice();

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 13),
    decoration: BoxDecoration(
      color: CareonColors.surface,
      border: Border.all(color: CareonColors.border),
      borderRadius: BorderRadius.circular(14),
    ),
    child: const Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(Icons.shield_outlined, color: CareonColors.primary, size: 19),
        SizedBox(width: 9),
        Expanded(
          child: Text(
            'CareON은 건강 변화를 정리하는 도구이며 의료진의 진단이나 치료를 대신하지 않습니다. '
            '응급상황에서는 즉시 119 또는 응급의료기관에 연락하세요.',
            style: TextStyle(
              color: CareonColors.inkMuted,
              fontSize: 12,
              height: 1.45,
            ),
          ),
        ),
      ],
    ),
  );
}
