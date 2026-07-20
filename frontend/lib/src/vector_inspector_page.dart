import 'package:careon_web/src/api/careon_api.dart';
import 'package:careon_web/src/api/vector_inspector_api.dart';
import 'package:careon_web/src/models/vector_inspector.dart';
import 'package:flutter/material.dart';

class VectorInspectorPage extends StatefulWidget {
  const VectorInspectorPage({required this.api, super.key});

  final VectorInspectorApi api;

  @override
  State<VectorInspectorPage> createState() => _VectorInspectorPageState();
}

class _VectorInspectorPageState extends State<VectorInspectorPage> {
  final _queryController = TextEditingController();
  VectorIndexSummary? _summary;
  List<VectorChunk> _chunks = const <VectorChunk>[];
  VectorSearchResult? _searchResult;
  String? _errorCode;
  bool _loading = true;
  bool _searching = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _queryController.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _errorCode = null;
    });
    try {
      final results = await Future.wait<Object>([
        widget.api.fetchSummary(),
        widget.api.fetchChunks(),
      ]);
      if (!mounted) return;
      setState(() {
        _summary = results[0] as VectorIndexSummary;
        _chunks = results[1] as List<VectorChunk>;
      });
    } on CareonApiException catch (error) {
      if (mounted) setState(() => _errorCode = error.code);
    } on FormatException {
      if (mounted) setState(() => _errorCode = 'response_contract_error');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _search() async {
    final query = _queryController.text.trim();
    if (query.isEmpty || _searching) return;
    setState(() {
      _searching = true;
      _errorCode = null;
    });
    try {
      final result = await widget.api.search(query);
      if (mounted) setState(() => _searchResult = result);
    } on CareonApiException catch (error) {
      if (mounted) setState(() => _errorCode = error.code);
    } on FormatException {
      if (mounted) setState(() => _errorCode = 'response_contract_error');
    } finally {
      if (mounted) setState(() => _searching = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Vector DB 보기')),
    body: Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 920),
        child: _loading
            ? const Center(child: CircularProgressIndicator())
            : RefreshIndicator(
                onRefresh: _load,
                child: ListView(
                  padding: const EdgeInsets.all(24),
                  children: [
                    const _AblationNotice(),
                    const SizedBox(height: 16),
                    if (_errorCode case final errorCode?)
                      _InspectorError(errorCode: errorCode, onRetry: _load),
                    if (_summary case final summary?) ...[
                      _SummaryCard(summary: summary),
                      const SizedBox(height: 16),
                      _SearchCard(
                        controller: _queryController,
                        searching: _searching,
                        onSearch: _search,
                      ),
                      if (_searchResult case final result?) ...[
                        const SizedBox(height: 16),
                        _SearchResults(result: result),
                      ],
                      const SizedBox(height: 24),
                      Text('저장된 근거 청크', style: Theme.of(context).textTheme.titleLarge),
                      const SizedBox(height: 8),
                      for (final chunk in _chunks) _ChunkCard(chunk: chunk),
                    ],
                  ],
                ),
              ),
      ),
    ),
  );
}

class _AblationNotice extends StatelessWidget {
  const _AblationNotice();

  @override
  Widget build(BuildContext context) => Card(
    color: const Color(0xFFE7F1F5),
    child: const Padding(
      padding: EdgeInsets.all(16),
      child: Text(
        '로컬 ablation 검토 화면입니다. 실제 환자 데이터 입력과 임상 사용을 지원하지 않습니다.',
      ),
    ),
  );
}

class _SummaryCard extends StatelessWidget {
  const _SummaryCard({required this.summary});

  final VectorIndexSummary summary;

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(summary.indexId, style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          Text('상태 ${summary.status} · ${summary.executionMode}'),
          Text('모델 ${summary.embeddingModel}'),
          Text('버전 ${summary.version}'),
          Text(
            '문서 ${summary.documentCount}개 · 청크 ${summary.chunkCount}개 · ${summary.dimensions}차원',
          ),
        ],
      ),
    ),
  );
}

class _SearchCard extends StatelessWidget {
  const _SearchCard({
    required this.controller,
    required this.searching,
    required this.onSearch,
  });

  final TextEditingController controller;
  final bool searching;
  final VoidCallback onSearch;

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TextField(
            controller: controller,
            enabled: !searching,
            decoration: const InputDecoration(
              border: OutlineInputBorder(),
              labelText: '합성 검색어',
              hintText: '근거 검색 동작을 확인할 합성 질문을 입력하세요.',
            ),
            onSubmitted: (_) => onSearch(),
          ),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: searching ? null : onSearch,
            icon: searching
                ? const SizedBox.square(
                    dimension: 18,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.search),
            label: const Text('검색'),
          ),
        ],
      ),
    ),
  );
}

class _SearchResults extends StatelessWidget {
  const _SearchResults({required this.result});

  final VectorSearchResult result;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text('검색 결과 · ${result.status}', style: Theme.of(context).textTheme.titleLarge),
      if (result.matches.isEmpty) const Text('설정한 점수 이상인 근거가 없습니다.'),
      for (final match in result.matches)
        Card(
          child: ListTile(
            title: Text('${match.score.toStringAsFixed(3)} · ${match.documentId}'),
            subtitle: Text('${match.locator}\n${match.textPreview}'),
            isThreeLine: true,
          ),
        ),
    ],
  );
}

class _ChunkCard extends StatelessWidget {
  const _ChunkCard({required this.chunk});

  final VectorChunk chunk;

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(chunk.documentTitle, style: Theme.of(context).textTheme.titleMedium),
          Text('${chunk.documentId} · ${chunk.documentVersion}'),
          Text(chunk.locator, style: const TextStyle(fontWeight: FontWeight.w600)),
          const SizedBox(height: 8),
          Text(chunk.textPreview),
          const SizedBox(height: 8),
          Text('${chunk.characterCount}자 · ${chunk.dimensions}차원 · ${chunk.sourceStatus}'),
        ],
      ),
    ),
  );
}

class _InspectorError extends StatelessWidget {
  const _InspectorError({required this.errorCode, required this.onRetry});

  final String errorCode;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) => Card(
    color: Theme.of(context).colorScheme.errorContainer,
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Row(
        children: [
          Expanded(child: Text('Vector DB를 읽지 못했습니다. ($errorCode)')),
          TextButton(onPressed: onRetry, child: const Text('다시 시도')),
        ],
      ),
    ),
  );
}
