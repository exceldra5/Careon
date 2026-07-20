import 'package:careon_web/src/api/ablation_demo_api.dart';
import 'package:careon_web/src/api/vector_inspector_api.dart';
import 'package:careon_web/src/models/ablation_demo.dart';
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
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF365D72)),
      scaffoldBackgroundColor: const Color(0xFFF5F7F8),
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
  final _controller = TextEditingController();
  String? _sessionId;
  AblationDemoResponse? _response;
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
      final sessionId =
          _sessionId ?? await widget.demoApi.createSyntheticSession();
      final response = await widget.demoApi.sendSyntheticMessage(
        sessionId: sessionId,
        message: message,
      );
      if (!mounted) return;
      setState(() {
        _sessionId = sessionId;
        _response = response;
      });
    } on AblationDemoApiException catch (error) {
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

  final AblationDemoResponse response;

  @override
  Widget build(BuildContext context) => Card(
    color: const Color(0xFFEFF5F8),
    child: Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Ablation 기술 판정 · ${response.status.wireValue}',
            style: Theme.of(context).textTheme.titleLarge,
          ),
          const SizedBox(height: 8),
          const Text('아래 내용은 합성 입력의 처리 경로를 확인하기 위한 기술 로그입니다.'),
          if (response.extraction case final extraction?) ...[
            const SizedBox(height: 20),
            Text(
              'Ollama 구조화 추출',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            if (extraction.readableFacts().isEmpty)
              const Text('명시적으로 추출된 사실 없음'),
            for (final fact in extraction.readableFacts())
              Text('${fact.key}: ${fact.value}'),
          ],
          if (response.missingFields.isNotEmpty) ...[
            const SizedBox(height: 20),
            Text('누락 필드', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            for (final field in response.missingFields) Text('• $field'),
          ],
          const SizedBox(height: 20),
          Text('Rule Engine', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          if (response.ruleHits.isEmpty) const Text('일치 규칙 없음'),
          for (final hit in response.ruleHits)
            Text('${hit.ruleId} · ${hit.ruleVersion}'),
          const SizedBox(height: 20),
          Text(
            'RAG 검색 · ${response.retrievalStatus}',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 8),
          if (response.matches.isEmpty) const Text('검색 근거 없음'),
          for (final match in response.matches) ...[
            Text(
              '${match.score.toStringAsFixed(3)} · ${match.documentId}',
              style: const TextStyle(fontWeight: FontWeight.w600),
            ),
            Text(match.locator),
            Text(match.textPreview),
            const SizedBox(height: 10),
          ],
          const SizedBox(height: 10),
          Text('실행 버전', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          for (final version in response.versions.entries)
            Text('${version.key}: ${version.value}'),
          if (response.abstentionReason case final reason?) ...[
            const SizedBox(height: 12),
            Text('보류 사유: $reason'),
          ],
          const SizedBox(height: 20),
          Text(response.notice),
          const SizedBox(height: 8),
          Text('trace_id: ${response.traceId}'),
        ],
      ),
    ),
  );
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
