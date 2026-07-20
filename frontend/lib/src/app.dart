import 'package:careon_web/src/api/careon_api.dart';
import 'package:careon_web/src/api/vector_inspector_api.dart';
import 'package:careon_web/src/models/message_response.dart';
import 'package:careon_web/src/vector_inspector_page.dart';
import 'package:flutter/material.dart';

class CareonApp extends StatelessWidget {
  const CareonApp({required this.api, this.vectorInspectorApi, super.key});

  final CareonApi api;
  final VectorInspectorApi? vectorInspectorApi;

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'CareON',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF365D72)),
      scaffoldBackgroundColor: const Color(0xFFF5F7F8),
      useMaterial3: true,
    ),
    home: CareonHomePage(api: api, vectorInspectorApi: vectorInspectorApi),
  );
}

class CareonHomePage extends StatefulWidget {
  const CareonHomePage({required this.api, this.vectorInspectorApi, super.key});

  final CareonApi api;
  final VectorInspectorApi? vectorInspectorApi;

  @override
  State<CareonHomePage> createState() => _CareonHomePageState();
}

class _CareonHomePageState extends State<CareonHomePage> {
  final _controller = TextEditingController();
  String? _sessionId;
  MessageResponse? _response;
  String? _errorCode;
  bool _loading = false;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final message = _controller.text.trim();
    if (message.isEmpty || _loading) return;
    setState(() {
      _loading = true;
      _errorCode = null;
    });
    try {
      final sessionId = _sessionId ?? await widget.api.createSyntheticSession();
      final response = await widget.api.sendSyntheticMessage(
        sessionId: sessionId,
        message: message,
      );
      if (!mounted) return;
      setState(() {
        _sessionId = sessionId;
        _response = response;
      });
    } on CareonApiException catch (error) {
      if (!mounted) return;
      setState(() => _errorCode = error.code);
    } on FormatException {
      if (!mounted) return;
      setState(() => _errorCode = 'response_contract_error');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('CareON'),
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
    body: Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 760),
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            Text(
              '합성 데이터 기반 안전 통제 프로토타입',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: 8),
            const Text('실제 진단·치료 또는 응급상황 대응을 대신하지 않습니다.'),
            const SizedBox(height: 24),
            TextField(
              controller: _controller,
              maxLength: 4000,
              minLines: 4,
              maxLines: 8,
              enabled: !_loading,
              decoration: const InputDecoration(
                border: OutlineInputBorder(),
                labelText: '증상 또는 관찰 내용',
                hintText: '합성 테스트 내용만 입력하세요.',
              ),
            ),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: _loading ? null : _submit,
              icon: _loading
                  ? const SizedBox.square(
                      dimension: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.send_outlined),
              label: const Text('보내기'),
            ),
            if (_errorCode case final errorCode?) ...[
              const SizedBox(height: 24),
              _TechnicalErrorPanel(errorCode: errorCode),
            ],
            if (_response case final response?) ...[
              const SizedBox(height: 24),
              _ResultPanel(response: response),
            ],
          ],
        ),
      ),
    ),
  );
}

class _ResultPanel extends StatelessWidget {
  const _ResultPanel({required this.response});

  final MessageResponse response;

  @override
  Widget build(BuildContext context) {
    if (response.status == DecisionStatus.configurationBlocked) {
      return Card(
        color: const Color(0xFFFFF4D6),
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('구성 준비 중', style: Theme.of(context).textTheme.titleLarge),
              const SizedBox(height: 8),
              const Text('현재 임상 구성이 준비되지 않았습니다.'),
              const SizedBox(height: 12),
              for (final blocker in response.configurationBlockers)
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('• '),
                    Expanded(child: Text(blocker, key: ValueKey(blocker))),
                  ],
                ),
            ],
          ),
        ),
      );
    }

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              _statusTitle(response.status),
              style: Theme.of(context).textTheme.titleLarge,
            ),
            if (response.action case final action?) Text(action.displayText),
            if (response.fixedMessage case final message?) Text(message),
            if (response.groundedExplanation case final explanation?)
              Text(explanation),
            for (final field in response.missingFields) Text('필요 정보: $field'),
            for (final citation in response.citations)
              Text(
                '${citation.documentId} ${citation.documentVersion} · ${citation.locator}',
              ),
          ],
        ),
      ),
    );
  }
}

class _TechnicalErrorPanel extends StatelessWidget {
  const _TechnicalErrorPanel({required this.errorCode});

  final String errorCode;

  @override
  Widget build(BuildContext context) => Card(
    color: Theme.of(context).colorScheme.errorContainer,
    child: Padding(
      padding: const EdgeInsets.all(20),
      child: Text('요청을 처리하지 못했습니다. ($errorCode)'),
    ),
  );
}

String _statusTitle(DecisionStatus status) => switch (status) {
  DecisionStatus.configurationBlocked => '구성 준비 중',
  DecisionStatus.urgentEvaluation => '긴급 평가 안내',
  DecisionStatus.contactClinician => '의료진 연락 안내',
  DecisionStatus.needsInfo => '추가 정보 필요',
  DecisionStatus.abstain => '안내 보류',
  DecisionStatus.selfCare => '제한된 안내',
};
