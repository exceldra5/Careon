import 'package:careon_web/src/api/ablation_demo_api.dart';
import 'package:careon_web/src/api/vector_inspector_api.dart';
import 'package:careon_web/src/models/ablation_demo.dart';
import 'package:careon_web/src/models/message_response.dart';
import 'package:careon_web/src/vector_inspector_page.dart';
import 'package:flutter/material.dart';

class CareonApp extends StatelessWidget {
  const CareonApp({required this.demoApi, this.vectorInspectorApi, super.key});

  final AblationDemoApi demoApi;
  final VectorInspectorApi? vectorInspectorApi;

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'CareON',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF176B87)),
      scaffoldBackgroundColor: const Color(0xFFF4F7F9),
      useMaterial3: true,
    ),
    home: CareonHomePage(
      demoApi: demoApi,
      vectorInspectorApi: vectorInspectorApi,
    ),
  );
}

class CareonHomePage extends StatefulWidget {
  const CareonHomePage({
    required this.demoApi,
    this.vectorInspectorApi,
    super.key,
  });

  final AblationDemoApi demoApi;
  final VectorInspectorApi? vectorInspectorApi;

  @override
  State<CareonHomePage> createState() => _CareonHomePageState();
}

class _CareonHomePageState extends State<CareonHomePage> {
  static const _welcomeMessage = '안녕하세요. 어떤 증상이나 변화가 있었는지 편하게 말씀해 주세요.';

  final _controller = TextEditingController();
  final _scrollController = ScrollController();
  final _messages = <_ChatMessage>[
    const _ChatMessage.assistant(text: _welcomeMessage),
  ];
  String? _sessionId;
  bool _loading = false;

  @override
  void dispose() {
    _controller.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final message = _controller.text.trim();
    if (message.isEmpty || _loading) return;
    setState(() {
      _loading = true;
      _controller.clear();
      _messages.add(_ChatMessage.user(message));
    });
    _scrollToBottom();

    try {
      final sessionId =
          _sessionId ?? await widget.demoApi.createSyntheticSession();
      final response = await widget.demoApi.sendSyntheticMessage(
        sessionId: sessionId,
        message: message,
      );
      if (!mounted) return;
      setState(() {
        _sessionId = sessionId;
        _messages.add(_ChatMessage.assistant(response: response));
      });
    } on AblationDemoApiException catch (error) {
      if (!mounted) return;
      setState(() {
        _messages.add(
          _ChatMessage.error(
            '메시지를 처리하지 못했습니다. 잠시 후 다시 시도해 주세요. (${error.code})',
          ),
        );
      });
    } on FormatException {
      if (!mounted) return;
      setState(() {
        _messages.add(
          const _ChatMessage.error(
            '응답 형식을 확인할 수 없습니다. (response_contract_error)',
          ),
        );
      });
    } finally {
      if (mounted) {
        setState(() => _loading = false);
        _scrollToBottom();
      }
    }
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scrollController.hasClients) return;
      _scrollController.animateTo(
        _scrollController.position.maxScrollExtent,
        duration: const Duration(milliseconds: 220),
        curve: Curves.easeOut,
      );
    });
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('CareON'),
      centerTitle: false,
      actions: [
        if (widget.vectorInspectorApi case final inspectorApi?)
          IconButton(
            tooltip: 'Vector DB 보기',
            icon: const Icon(Icons.storage_outlined),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute<void>(
                builder: (_) => VectorInspectorPage(api: inspectorApi),
              ),
            ),
          ),
      ],
    ),
    body: SafeArea(
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 820),
          child: Column(
            children: [
              const _DemoNotice(),
              Expanded(
                child: ListView.separated(
                  controller: _scrollController,
                  padding: const EdgeInsets.fromLTRB(20, 12, 20, 20),
                  itemCount: _messages.length + (_loading ? 1 : 0),
                  separatorBuilder: (_, _) => const SizedBox(height: 14),
                  itemBuilder: (context, index) {
                    if (_loading && index == _messages.length) {
                      return const _TypingIndicator();
                    }
                    return _ChatBubble(message: _messages[index]);
                  },
                ),
              ),
              _MessageComposer(
                controller: _controller,
                loading: _loading,
                onSubmit: _submit,
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

enum _ChatRole { assistant, user, error }

class _ChatMessage {
  const _ChatMessage._({required this.role, this.text, this.response});

  const _ChatMessage.assistant({String? text, AblationDemoResponse? response})
    : this._(role: _ChatRole.assistant, text: text, response: response);

  const _ChatMessage.user(String text)
    : this._(role: _ChatRole.user, text: text);

  const _ChatMessage.error(String text)
    : this._(role: _ChatRole.error, text: text);

  final _ChatRole role;
  final String? text;
  final AblationDemoResponse? response;
}

class _DemoNotice extends StatelessWidget {
  const _DemoNotice();

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    margin: const EdgeInsets.fromLTRB(20, 12, 20, 0),
    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
    decoration: BoxDecoration(
      color: const Color(0xFFE6F2F6),
      borderRadius: BorderRadius.circular(12),
    ),
    child: const Row(
      children: [
        Icon(Icons.science_outlined, size: 18),
        SizedBox(width: 8),
        Text('합성 테스트 모드', style: TextStyle(fontWeight: FontWeight.w700)),
        SizedBox(width: 8),
        Expanded(child: Text('실제 진단이나 의료 행동 안내를 제공하지 않습니다.')),
      ],
    ),
  );
}

class _ChatBubble extends StatelessWidget {
  const _ChatBubble({required this.message});

  final _ChatMessage message;

  @override
  Widget build(BuildContext context) {
    final isUser = message.role == _ChatRole.user;
    final isError = message.role == _ChatRole.error;
    final colors = Theme.of(context).colorScheme;
    return Align(
      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 620),
        child: Material(
          color: isUser
              ? colors.primary
              : isError
              ? colors.errorContainer
              : Colors.white,
          elevation: 2,
          shadowColor: const Color(0x33000000),
          borderRadius: BorderRadius.only(
            topLeft: const Radius.circular(18),
            topRight: const Radius.circular(18),
            bottomLeft: Radius.circular(isUser ? 18 : 4),
            bottomRight: Radius.circular(isUser ? 4 : 18),
          ),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: switch (message.response) {
              final response? => _AssistantResponse(response: response),
              null => Text(
                message.text ?? '',
                style: TextStyle(color: isUser ? colors.onPrimary : null),
              ),
            },
          ),
        ),
      ),
    );
  }
}

class _AssistantResponse extends StatelessWidget {
  const _AssistantResponse({required this.response});

  final AblationDemoResponse response;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      _StatusChip(status: response.status),
      const SizedBox(height: 10),
      Text(response.assistantMessage),
      if (response.followUpQuestion case final question?) ...[
        const SizedBox(height: 10),
        Text(
          question.text,
          style: const TextStyle(fontWeight: FontWeight.w700),
        ),
        if (question.answerType == 'yes_no') ...[
          const SizedBox(height: 6),
          const Text('네 또는 아니요로 답하거나, 알고 있는 내용을 설명해 주세요.'),
        ],
      ],
      if (response.matches.isNotEmpty) ...[
        const Divider(height: 28),
        _EvidenceDetails(matches: response.matches),
      ],
      const Divider(height: 20),
      _DeveloperDetails(response: response),
    ],
  );
}

class _StatusChip extends StatelessWidget {
  const _StatusChip({required this.status});

  final DecisionStatus status;

  @override
  Widget build(BuildContext context) {
    final (label, color) = switch (status) {
      DecisionStatus.needsInfo => ('추가 확인', const Color(0xFF8A5A00)),
      DecisionStatus.urgentEvaluation => ('안전 규칙 확인', const Color(0xFF9D2A2A)),
      DecisionStatus.contactClinician => ('검토 규칙 확인', const Color(0xFF8A5A00)),
      DecisionStatus.abstain => ('응답 보류', const Color(0xFF5F6368)),
      DecisionStatus.configurationBlocked => (
        '구성 준비 중',
        const Color(0xFF5F6368),
      ),
      DecisionStatus.selfCare => ('제한된 안내', const Color(0xFF256B45)),
    };
    return DecoratedBox(
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.10),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
        child: Text(
          label,
          style: TextStyle(color: color, fontWeight: FontWeight.w700),
        ),
      ),
    );
  }
}

class _EvidenceDetails extends StatelessWidget {
  const _EvidenceDetails({required this.matches});

  final List<AblationMatch> matches;

  @override
  Widget build(BuildContext context) => ExpansionTile(
    tilePadding: EdgeInsets.zero,
    childrenPadding: const EdgeInsets.only(bottom: 8),
    title: Text('판단 근거 ${matches.length}건'),
    children: [
      for (final match in matches)
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                match.documentTitle,
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
              Text('${match.documentId} · ${match.documentVersion}'),
              Text(match.locator),
              const SizedBox(height: 4),
              Text(match.textPreview),
            ],
          ),
        ),
    ],
  );
}

class _DeveloperDetails extends StatelessWidget {
  const _DeveloperDetails({required this.response});

  final AblationDemoResponse response;

  @override
  Widget build(BuildContext context) => ExpansionTile(
    tilePadding: EdgeInsets.zero,
    childrenPadding: const EdgeInsets.only(bottom: 8),
    title: const Text('개발자 상세'),
    children: [
      Align(
        alignment: Alignment.centerLeft,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('status: ${response.status.wireValue}'),
            Text('retrieval: ${response.retrievalStatus}'),
            if (response.extraction case final extraction?)
              for (final fact in extraction.readableFacts())
                Text('${fact.key}: ${fact.value}'),
            for (final field in response.missingFields) Text('missing: $field'),
            for (final hit in response.ruleHits)
              Text('rule: ${hit.ruleId} · ${hit.ruleVersion}'),
            for (final version in response.versions.entries)
              Text('${version.key}: ${version.value}'),
            if (response.abstentionReason case final reason?)
              Text('abstention: $reason'),
            Text('trace_id: ${response.traceId}'),
          ],
        ),
      ),
    ],
  );
}

class _TypingIndicator extends StatelessWidget {
  const _TypingIndicator();

  @override
  Widget build(BuildContext context) => const Align(
    alignment: Alignment.centerLeft,
    child: DecoratedBox(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.all(Radius.circular(18)),
      ),
      child: Padding(
        padding: EdgeInsets.symmetric(horizontal: 18, vertical: 12),
        child: SizedBox.square(
          dimension: 18,
          child: CircularProgressIndicator(strokeWidth: 2),
        ),
      ),
    ),
  );
}

class _MessageComposer extends StatelessWidget {
  const _MessageComposer({
    required this.controller,
    required this.loading,
    required this.onSubmit,
  });

  final TextEditingController controller;
  final bool loading;
  final VoidCallback onSubmit;

  @override
  Widget build(BuildContext context) => Material(
    color: Colors.white,
    elevation: 8,
    child: Padding(
      padding: const EdgeInsets.fromLTRB(16, 12, 12, 16),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.end,
        children: [
          Expanded(
            child: TextField(
              key: const ValueKey('message-input'),
              controller: controller,
              enabled: !loading,
              minLines: 1,
              maxLines: 4,
              maxLength: 4000,
              decoration: const InputDecoration(
                counterText: '',
                hintText: '증상이나 관찰 내용을 입력해 주세요.',
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.all(Radius.circular(18)),
                ),
              ),
            ),
          ),
          const SizedBox(width: 10),
          IconButton.filled(
            tooltip: '메시지 보내기',
            onPressed: loading ? null : onSubmit,
            icon: const Icon(Icons.arrow_upward_rounded),
          ),
        ],
      ),
    ),
  );
}
