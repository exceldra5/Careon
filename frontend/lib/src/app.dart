import 'dart:async';

import 'package:careon_web/src/api/ablation_demo_api.dart';
import 'package:careon_web/src/api/ablation_session_recovery.dart';
import 'package:careon_web/src/api/vector_inspector_api.dart';
import 'package:careon_web/src/demo_scenarios.dart';
import 'package:careon_web/src/design_system.dart';
import 'package:careon_web/src/developer_mode_page.dart';
import 'package:careon_web/src/handoff_report_page.dart';
import 'package:careon_web/src/local_cache.dart';
import 'package:careon_web/src/models/ablation_demo.dart';
import 'package:careon_web/src/models/message_response.dart';
import 'package:careon_web/src/pipeline_page.dart';
import 'package:careon_web/src/records_page.dart';
import 'package:careon_web/src/start_page.dart';
import 'package:careon_web/src/submission_presentation.dart';
import 'package:flutter/material.dart';

class CareonApp extends StatelessWidget {
  const CareonApp({
    required this.demoApi,
    this.vectorInspectorApi,
    this.recoveryApi,
    this.checkpointStore,
    this.localDataStore,
    this.showStartPage = false,
    this.enableDeveloperTools = const bool.fromEnvironment(
      'CAREON_ENABLE_DEV_TOOLS',
    ),
    super.key,
  });

  final AblationDemoApi demoApi;
  final VectorInspectorApi? vectorInspectorApi;
  final AblationSessionRecoveryApi? recoveryApi;
  final AblationSessionCheckpointStore? checkpointStore;
  final CareonLocalDataStore? localDataStore;
  final bool showStartPage;
  final bool enableDeveloperTools;

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'CareON',
    debugShowCheckedModeBanner: false,
    theme: CareonTheme.light,
    home: _CareonEntryFlow(
      demoApi: demoApi,
      vectorInspectorApi: vectorInspectorApi,
      recoveryApi: recoveryApi,
      checkpointStore: checkpointStore,
      localDataStore: localDataStore,
      showStartPage: showStartPage,
      enableDeveloperTools: enableDeveloperTools,
    ),
  );
}

class _CareonEntryFlow extends StatefulWidget {
  const _CareonEntryFlow({
    required this.demoApi,
    required this.showStartPage,
    required this.enableDeveloperTools,
    this.vectorInspectorApi,
    this.recoveryApi,
    this.checkpointStore,
    this.localDataStore,
  });

  final AblationDemoApi demoApi;
  final VectorInspectorApi? vectorInspectorApi;
  final AblationSessionRecoveryApi? recoveryApi;
  final AblationSessionCheckpointStore? checkpointStore;
  final CareonLocalDataStore? localDataStore;
  final bool showStartPage;
  final bool enableDeveloperTools;

  @override
  State<_CareonEntryFlow> createState() => _CareonEntryFlowState();
}

class _CareonEntryFlowState extends State<_CareonEntryFlow> {
  late bool _showStartPage = widget.showStartPage;

  @override
  Widget build(BuildContext context) {
    if (_showStartPage) {
      return CareonStartPage(
        onStart: () => setState(() => _showStartPage = false),
      );
    }
    return CareonHomePage(
      demoApi: widget.demoApi,
      vectorInspectorApi: widget.vectorInspectorApi,
      recoveryApi: widget.recoveryApi,
      checkpointStore: widget.checkpointStore,
      localDataStore: widget.localDataStore,
      enableDeveloperTools: widget.enableDeveloperTools,
    );
  }
}

class CareonHomePage extends StatefulWidget {
  const CareonHomePage({
    required this.demoApi,
    this.vectorInspectorApi,
    this.recoveryApi,
    this.checkpointStore,
    this.localDataStore,
    required this.enableDeveloperTools,
    super.key,
  });

  final AblationDemoApi demoApi;
  final VectorInspectorApi? vectorInspectorApi;
  final AblationSessionRecoveryApi? recoveryApi;
  final AblationSessionCheckpointStore? checkpointStore;
  final CareonLocalDataStore? localDataStore;
  final bool enableDeveloperTools;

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
  final _responses = <AblationDemoResponse>[];
  final _developerEvents = <String>[];
  final _conversationSummaries = <CachedConversationSummary>[];
  final _visitRecords = <SyntheticVisitRecord>[];
  String? _sessionId;
  String? _selectedVisitRecordId;
  DemoChatScenario? _activeScenario;
  Map<String, Object?> _syntheticProfile = const <String, Object?>{};
  int _scenarioMessageIndex = 0;
  bool _loading = false;
  bool _restoring = false;

  @override
  void initState() {
    super.initState();
    if (widget.localDataStore != null ||
        (widget.recoveryApi != null && widget.checkpointStore != null)) {
      _restoring = true;
      unawaited(_initializeLocalState());
    }
  }

  Future<void> _initializeLocalState() async {
    try {
      await _loadLocalRecords();
      if (widget.recoveryApi != null && widget.checkpointStore != null) {
        final sessionId = await widget.checkpointStore!.read();
        if (sessionId != null && sessionId.isNotEmpty) {
          await _restoreConversation(sessionId);
        }
      }
    } finally {
      if (mounted) setState(() => _restoring = false);
    }
  }

  Future<void> _loadLocalRecords() async {
    final store = widget.localDataStore;
    if (store == null) return;
    try {
      var visitRecords = await store.readVisitRecords();
      var selectedVisitRecordId = await store.readSelectedVisitRecordId();
      final needsDefaultProfileMigration = visitRecords.any(
        (record) =>
            record.id == 'PROFILE_MULTI_PGHD_001' &&
            !record.profile.containsKey('neutropenia_from_cancer_therapy'),
      );
      if (visitRecords.isEmpty || needsDefaultProfileMigration) {
        final suite = await widget.demoApi.listSyntheticScenarios();
        final seededRecord = SyntheticVisitRecord.fromProfile(
          suite.syntheticProfile,
        );
        if (visitRecords.isEmpty) {
          visitRecords = <SyntheticVisitRecord>[seededRecord];
          selectedVisitRecordId = seededRecord.id;
          await store.writeVisitRecords(visitRecords);
          await store.writeSelectedVisitRecordId(seededRecord.id);
        } else {
          visitRecords = [
            for (final record in visitRecords)
              if (record.id == seededRecord.id &&
                  !record.profile.containsKey(
                    'neutropenia_from_cancer_therapy',
                  ))
                SyntheticVisitRecord(
                  id: record.id,
                  title: record.title,
                  department: record.department,
                  occurredAt: record.occurredAt,
                  profile: Map<String, Object?>.unmodifiable({
                    ...record.profile,
                    'neutropenia_from_cancer_therapy':
                        seededRecord.profile['neutropenia_from_cancer_therapy'],
                  }),
                )
              else
                record,
          ];
          await store.writeVisitRecords(visitRecords);
        }
      }
      if (!visitRecords.any((item) => item.id == selectedVisitRecordId)) {
        selectedVisitRecordId = visitRecords.first.id;
        await store.writeSelectedVisitRecordId(selectedVisitRecordId);
      }
      final conversations = await store.readConversationSummaries();
      if (!mounted) return;
      setState(() {
        _visitRecords
          ..clear()
          ..addAll(visitRecords);
        _conversationSummaries
          ..clear()
          ..addAll(conversations);
        _selectedVisitRecordId = selectedVisitRecordId;
        _syntheticProfile =
            _selectedVisitRecord?.profile ?? const <String, Object?>{};
      });
    } on AblationDemoApiException catch (error) {
      if (mounted) {
        setState(() => _developerEvents.add('local_seed_${error.code}'));
      }
    } on FormatException {
      if (mounted) {
        setState(() => _developerEvents.add('local_cache_contract_error'));
      }
    }
  }

  Future<void> _restoreConversation(String sessionId) async {
    try {
      final snapshot = await widget.recoveryApi!.readSyntheticSession(
        sessionId,
      );
      if (!mounted) return;
      final profileFixtureId = snapshot.profile['fixture_id'];
      final restoredVisitRecordId =
          profileFixtureId is String &&
              _visitRecords.any((item) => item.id == profileFixtureId)
          ? profileFixtureId
          : null;
      setState(() {
        _sessionId = snapshot.sessionId;
        _syntheticProfile = snapshot.profile;
        _selectedVisitRecordId = restoredVisitRecordId;
        _responses
          ..clear()
          ..addAll(snapshot.turns.map((turn) => turn.response));
        _messages
          ..clear()
          ..add(const _ChatMessage.assistant(text: _welcomeMessage));
        for (final turn in snapshot.turns) {
          _messages
            ..add(_ChatMessage.user(turn.message))
            ..add(_ChatMessage.assistant(response: turn.response));
        }
      });
      if (restoredVisitRecordId != null) {
        await widget.localDataStore?.writeSelectedVisitRecordId(
          restoredVisitRecordId,
        );
      }
      await widget.checkpointStore?.write(snapshot.sessionId);
      await _cacheConversationSnapshot(snapshot);
    } on AblationDemoApiException catch (error) {
      if (!mounted) return;
      setState(() => _developerEvents.add('restore_${error.code}'));
      if (error.code == 'http_404') {
        await widget.checkpointStore?.clear();
      }
    } on FormatException {
      if (!mounted) return;
      setState(() => _developerEvents.add('restore_contract_error'));
      await widget.checkpointStore?.clear();
    } finally {
      if (mounted) _scrollToBottom();
    }
  }

  SyntheticVisitRecord? get _selectedVisitRecord {
    for (final record in _visitRecords) {
      if (record.id == _selectedVisitRecordId) return record;
    }
    return null;
  }

  Future<void> _cacheConversationSnapshot(
    AblationSessionSnapshot snapshot,
  ) async {
    if (snapshot.turns.isEmpty || widget.localDataStore == null) return;
    final updatedAt = snapshot.turns.last.createdAt;
    final profileFixtureId = snapshot.profile['fixture_id'];
    await _upsertConversationSummary(
      CachedConversationSummary(
        sessionId: snapshot.sessionId,
        title: _conversationTitle(snapshot.turns.first.message),
        createdAt: snapshot.createdAt,
        updatedAt: updatedAt,
        visitRecordId: profileFixtureId is String ? profileFixtureId : null,
        finalStatus: snapshot.turns.last.response.status.wireValue,
      ),
    );
  }

  Future<void> _cacheConversationTurn({
    required String sessionId,
    required String firstMessage,
    required DecisionStatus finalStatus,
  }) async {
    if (widget.localDataStore == null) return;
    CachedConversationSummary? existing;
    for (final summary in _conversationSummaries) {
      if (summary.sessionId == sessionId) {
        existing = summary;
        break;
      }
    }
    final now = DateTime.now().toUtc();
    await _upsertConversationSummary(
      CachedConversationSummary(
        sessionId: sessionId,
        title: existing?.title ?? _conversationTitle(firstMessage),
        createdAt: existing?.createdAt ?? now,
        updatedAt: now,
        visitRecordId: existing?.visitRecordId ?? _selectedVisitRecordId,
        finalStatus: finalStatus.wireValue,
      ),
    );
  }

  Future<void> _upsertConversationSummary(
    CachedConversationSummary summary,
  ) async {
    await widget.localDataStore?.upsertConversationSummary(summary);
    if (!mounted) return;
    setState(() {
      _conversationSummaries.removeWhere(
        (item) => item.sessionId == summary.sessionId,
      );
      _conversationSummaries.add(summary);
      _conversationSummaries.sort(
        (left, right) => right.updatedAt.compareTo(left.updatedAt),
      );
    });
  }

  String _conversationTitle(String message) {
    final normalized = message.replaceAll(RegExp(r'\s+'), ' ').trim();
    return normalized.length <= 32
        ? normalized
        : '${normalized.substring(0, 32)}…';
  }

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
          _sessionId ??
          await widget.demoApi.createSyntheticSession(
            profile: _syntheticProfile,
          );
      await widget.checkpointStore?.write(sessionId);
      final response = await widget.demoApi.sendSyntheticMessage(
        sessionId: sessionId,
        message: message,
      );
      if (!mounted) return;
      setState(() {
        _sessionId = sessionId;
        _responses.add(response);
        _messages.add(_ChatMessage.assistant(response: response));
        final scenario = _activeScenario;
        if (scenario != null &&
            _scenarioMessageIndex < scenario.messages.length &&
            scenario.messages[_scenarioMessageIndex] == message) {
          _scenarioMessageIndex += 1;
          if (_scenarioMessageIndex < scenario.messages.length) {
            _controller.text = scenario.messages[_scenarioMessageIndex];
          }
        }
      });
      await _cacheConversationTurn(
        sessionId: sessionId,
        firstMessage: message,
        finalStatus: response.status,
      );
    } on AblationDemoApiException catch (error) {
      if (!mounted) return;
      setState(() {
        _developerEvents.add(error.code);
        _messages.add(
          _ChatMessage.error(
            error.code == 'request_timeout'
                ? '응답 시간이 길어 연결을 종료했습니다. 다시 시도해 주세요.'
                : '메시지를 처리하지 못했습니다. 잠시 후 다시 시도해 주세요.',
          ),
        );
      });
    } on FormatException {
      if (!mounted) return;
      setState(() {
        _developerEvents.add('response_contract_error');
        _messages.add(
          const _ChatMessage.error('응답을 확인하지 못했습니다. 잠시 후 다시 시도해 주세요.'),
        );
      });
    } finally {
      if (mounted) {
        setState(() => _loading = false);
        _scrollToBottom();
      }
    }
  }

  void _startNewConversation() {
    unawaited(widget.checkpointStore?.clear());
    setState(() {
      _controller.clear();
      _sessionId = null;
      _responses.clear();
      _developerEvents.clear();
      _activeScenario = null;
      _syntheticProfile =
          _selectedVisitRecord?.profile ?? const <String, Object?>{};
      _scenarioMessageIndex = 0;
      _messages
        ..clear()
        ..add(const _ChatMessage.assistant(text: _welcomeMessage));
    });
  }

  Future<void> _openRecords({int initialTab = 0}) async {
    final selection = await Navigator.of(context).push<CareonRecordsSelection>(
      MaterialPageRoute<CareonRecordsSelection>(
        builder: (_) => CareonRecordsPage(
          conversations: List.unmodifiable(_conversationSummaries),
          visitRecords: List.unmodifiable(_visitRecords),
          selectedVisitRecordId: _selectedVisitRecordId,
          initialTab: initialTab,
        ),
      ),
    );
    if (!mounted || selection == null) return;
    switch (selection) {
      case ConversationRecordsSelection(:final summary):
        if (widget.recoveryApi == null) return;
        setState(() => _restoring = true);
        await _restoreConversation(summary.sessionId);
        if (mounted) setState(() => _restoring = false);
      case VisitRecordsSelection(:final record):
        await widget.localDataStore?.writeSelectedVisitRecordId(record.id);
        if (!mounted) return;
        _startNewConversation();
        setState(() {
          _selectedVisitRecordId = record.id;
          _syntheticProfile = record.profile;
        });
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('선택한 내원 기록을 새 대화에서 참고합니다.')),
        );
      case UpsertVisitRecordSelection(:final record):
        final records = <SyntheticVisitRecord>[
          record,
          ..._visitRecords.where((item) => item.id != record.id),
        ];
        await widget.localDataStore?.writeVisitRecords(records);
        await widget.localDataStore?.writeSelectedVisitRecordId(record.id);
        if (!mounted) return;
        setState(() {
          _visitRecords
            ..clear()
            ..addAll(records);
          _selectedVisitRecordId = record.id;
        });
        _startNewConversation();
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('내원 기록을 저장하고 새 대화에 적용했습니다.')),
        );
      case StartConversationSelection():
        _startNewConversation();
    }
  }

  AblationHandoffReport? get _latestHandoffReport {
    for (final response in _responses.reversed) {
      if (response.handoffReport case final report?) return report;
    }
    return null;
  }

  void _openHandoffReport() {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => CareonHandoffReportPage(report: _latestHandoffReport),
      ),
    );
  }

  void _openPipeline() {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => CareonPipelinePage(
          latestResponse: _responses.isEmpty ? null : _responses.last,
        ),
      ),
    );
  }

  void _selectSuggestion(String suggestion) {
    if (_loading) return;
    setState(() {
      _controller
        ..text = suggestion
        ..selection = TextSelection.collapsed(offset: suggestion.length);
    });
  }

  Future<void> _openScenarioPicker() async {
    if (!widget.enableDeveloperTools) return;
    late final DemoScenarioSuite suite;
    try {
      suite = await widget.demoApi.listSyntheticScenarios();
    } on AblationDemoApiException catch (error) {
      if (!mounted) return;
      setState(() => _developerEvents.add(error.code));
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('테스트 시나리오를 불러오지 못했습니다.')));
      return;
    } on FormatException {
      if (!mounted) return;
      setState(() => _developerEvents.add('scenario_contract_error'));
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('테스트 시나리오 형식을 확인하지 못했습니다.')));
      return;
    }
    if (!mounted) return;
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (sheetContext) => DraggableScrollableSheet(
        expand: false,
        initialChildSize: 0.82,
        maxChildSize: 0.94,
        builder: (_, controller) => Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 20, 20, 8),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '채팅 테스트 시나리오',
                    style: Theme.of(context).textTheme.headlineSmall,
                  ),
                  const SizedBox(height: 5),
                  const Text(
                    '입력 명세의 여러 PGHD를 다룹니다. 발열·감염만 규칙·RAG가 연결되고 나머지는 기록 전용입니다.',
                  ),
                ],
              ),
            ),
            Expanded(
              child: ListView.builder(
                controller: controller,
                itemCount: suite.scenarios.length,
                itemBuilder: (_, index) {
                  final scenario = suite.scenarios[index];
                  return ListTile(
                    title: Text(scenario.title),
                    subtitle: Text(
                      '${scenario.pghdDomain} · ${scenario.supportLabel}\n'
                      '${scenario.description}\n기술 기대: ${scenario.expectedFlow}',
                    ),
                    isThreeLine: true,
                    trailing: Text('${scenario.messages.length}턴'),
                    onTap: () {
                      Navigator.of(sheetContext).pop();
                      _activateScenario(scenario, suite.syntheticProfile);
                    },
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _activateScenario(
    DemoChatScenario scenario,
    Map<String, Object?> syntheticProfile,
  ) {
    unawaited(widget.checkpointStore?.clear());
    setState(() {
      _sessionId = null;
      _responses.clear();
      _developerEvents.clear();
      _messages
        ..clear()
        ..add(const _ChatMessage.assistant(text: _welcomeMessage));
      _activeScenario = scenario;
      _syntheticProfile = syntheticProfile;
      _scenarioMessageIndex = 0;
      _controller.text = scenario.messages.first;
    });
  }

  void _openDeveloperMode() {
    if (!widget.enableDeveloperTools) return;
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => DeveloperModePage(
          responses: List.unmodifiable(_responses),
          events: List.unmodifiable(_developerEvents),
          vectorInspectorApi: widget.vectorInspectorApi,
        ),
      ),
    );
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
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final isDesktop = constraints.maxWidth >= 1180;
      final canStartNew = _sessionId != null || _messages.length > 1;
      final chat = _ChatWorkspace(
        messages: _messages,
        loading: _loading,
        restoring: _restoring,
        selectedVisitRecord: _selectedVisitRecord,
        activeScenario: _activeScenario,
        scenarioMessageIndex: _scenarioMessageIndex,
        controller: _controller,
        scrollController: _scrollController,
        showRecordBanner: !isDesktop,
        onSubmit: _submit,
        onStartNewConversation: _startNewConversation,
        onSuggestionSelected: _selectSuggestion,
      );
      if (isDesktop) {
        return Scaffold(
          key: const ValueKey('careon-desktop-shell'),
          body: SafeArea(
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1480),
                child: Padding(
                  padding: const EdgeInsets.all(20),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      _CareonSidebar(
                        recordsEnabled:
                            widget.localDataStore != null &&
                            !_loading &&
                            !_restoring,
                        scenarioEnabled: !_loading,
                        canStartNew: canStartNew,
                        developerToolsEnabled: widget.enableDeveloperTools,
                        onOpenRecords: () => _openRecords(),
                        onOpenHistory: () => _openRecords(initialTab: 1),
                        onOpenHandoffReport: _openHandoffReport,
                        onOpenPipeline: _openPipeline,
                        onOpenScenarios: _openScenarioPicker,
                        onStartNewConversation: _startNewConversation,
                        onOpenDeveloperMode: _openDeveloperMode,
                      ),
                      const SizedBox(width: 18),
                      Expanded(child: chat),
                      const SizedBox(width: 18),
                      _CareonContextRail(
                        record: _selectedVisitRecord,
                        recordsEnabled:
                            widget.localDataStore != null &&
                            !_loading &&
                            !_restoring,
                        onOpenRecords: () => _openRecords(),
                        onOpenPipeline: _openPipeline,
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        );
      }
      return Scaffold(
        key: const ValueKey('careon-compact-shell'),
        drawer: _CompactNavigationDrawer(
          recordsEnabled:
              widget.localDataStore != null && !_loading && !_restoring,
          developerToolsEnabled: widget.enableDeveloperTools,
          onOpenRecords: () => _openRecords(),
          onOpenHistory: () => _openRecords(initialTab: 1),
          onOpenHandoffReport: _openHandoffReport,
          onOpenPipeline: _openPipeline,
          onOpenScenarios: _openScenarioPicker,
          onOpenDeveloperMode: _openDeveloperMode,
        ),
        appBar: AppBar(
          titleSpacing: 18,
          title: const _CareonWordmark(compact: true),
          leading: Builder(
            builder: (context) => IconButton(
              tooltip: '메뉴 열기',
              onPressed: () => Scaffold.of(context).openDrawer(),
              icon: const Icon(Icons.menu_rounded),
            ),
          ),
          actions: [
            if (canStartNew)
              IconButton(
                tooltip: '새 대화 시작',
                icon: const Icon(Icons.edit_square),
                onPressed: _startNewConversation,
              ),
            const SizedBox(width: 6),
          ],
        ),
        body: SafeArea(
          top: false,
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 900),
              child: Padding(
                padding: const EdgeInsets.fromLTRB(12, 0, 12, 12),
                child: chat,
              ),
            ),
          ),
        ),
      );
    },
  );
}

class _CareonWordmark extends StatelessWidget {
  const _CareonWordmark({this.compact = false});

  final bool compact;

  @override
  Widget build(BuildContext context) => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      Container(
        width: compact ? 30 : 34,
        height: compact ? 30 : 34,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: CareonColors.primary,
          borderRadius: BorderRadius.circular(compact ? 10 : 12),
        ),
        child: Icon(
          Icons.favorite_outline_rounded,
          size: compact ? 18 : 21,
          color: Colors.white,
        ),
      ),
      SizedBox(width: compact ? 10 : 8),
      Text(
        'CareON',
        style: Theme.of(context).textTheme.titleLarge?.copyWith(
          color: CareonColors.ink,
          fontWeight: FontWeight.w800,
          fontSize: compact ? 20 : 19,
        ),
      ),
    ],
  );
}

class _CareonSidebar extends StatelessWidget {
  const _CareonSidebar({
    required this.recordsEnabled,
    required this.scenarioEnabled,
    required this.canStartNew,
    required this.developerToolsEnabled,
    required this.onOpenRecords,
    required this.onOpenHistory,
    required this.onOpenHandoffReport,
    required this.onOpenPipeline,
    required this.onOpenScenarios,
    required this.onStartNewConversation,
    required this.onOpenDeveloperMode,
  });

  final bool recordsEnabled;
  final bool scenarioEnabled;
  final bool canStartNew;
  final bool developerToolsEnabled;
  final VoidCallback onOpenRecords;
  final VoidCallback onOpenHistory;
  final VoidCallback onOpenHandoffReport;
  final VoidCallback onOpenPipeline;
  final VoidCallback onOpenScenarios;
  final VoidCallback onStartNewConversation;
  final VoidCallback onOpenDeveloperMode;

  @override
  Widget build(BuildContext context) => SizedBox(
    width: 224,
    child: DecoratedBox(
      decoration: BoxDecoration(
        color: CareonColors.surface,
        border: Border.all(color: CareonColors.border),
        borderRadius: BorderRadius.circular(22),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Padding(
              padding: EdgeInsets.fromLTRB(8, 4, 8, 24),
              child: _CareonWordmark(),
            ),
            const _SidebarItem(
              icon: Icons.chat_bubble_outline_rounded,
              label: '대화',
              selected: true,
            ),
            const SizedBox(height: 6),
            _SidebarItem(
              icon: Icons.folder_shared_outlined,
              label: '내 기록',
              onPressed: recordsEnabled ? onOpenRecords : null,
            ),
            const SizedBox(height: 6),
            _SidebarItem(
              icon: Icons.history_rounded,
              label: '이전 대화',
              onPressed: recordsEnabled ? onOpenHistory : null,
            ),
            const SizedBox(height: 6),
            _SidebarItem(
              icon: Icons.description_outlined,
              label: '의료진 전달',
              onPressed: onOpenHandoffReport,
            ),
            const SizedBox(height: 6),
            _SidebarItem(
              icon: Icons.account_tree_outlined,
              label: 'CareON 작동 방식',
              onPressed: onOpenPipeline,
            ),
            if (developerToolsEnabled) ...[
              const SizedBox(height: 6),
              _SidebarItem(
                icon: Icons.fact_check_outlined,
                label: '테스트 시나리오',
                onPressed: scenarioEnabled ? onOpenScenarios : null,
              ),
            ],
            const SizedBox(height: 18),
            const Divider(),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: canStartNew ? onStartNewConversation : null,
              icon: const Icon(Icons.edit_square, size: 18),
              label: const Text('새 대화'),
            ),
            const Spacer(),
            if (developerToolsEnabled) ...[
              const Padding(
                padding: EdgeInsets.fromLTRB(8, 0, 8, 12),
                child: Text(
                  '개발 도구 활성화됨',
                  style: TextStyle(
                    color: CareonColors.inkMuted,
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
              _SidebarItem(
                icon: Icons.developer_mode_outlined,
                label: '개발자 모드',
                tooltip: '개발자 모드',
                onPressed: onOpenDeveloperMode,
              ),
            ] else
              const Padding(
                padding: EdgeInsets.all(8),
                child: Text(
                  '건강 변화를 안전하게 정리하고 필요한 다음 단계를 확인합니다.',
                  style: TextStyle(
                    color: CareonColors.inkMuted,
                    fontSize: 12,
                    height: 1.45,
                  ),
                ),
              ),
          ],
        ),
      ),
    ),
  );
}

class _CompactNavigationDrawer extends StatelessWidget {
  const _CompactNavigationDrawer({
    required this.recordsEnabled,
    required this.developerToolsEnabled,
    required this.onOpenRecords,
    required this.onOpenHistory,
    required this.onOpenHandoffReport,
    required this.onOpenPipeline,
    required this.onOpenScenarios,
    required this.onOpenDeveloperMode,
  });

  final bool recordsEnabled;
  final bool developerToolsEnabled;
  final VoidCallback onOpenRecords;
  final VoidCallback onOpenHistory;
  final VoidCallback onOpenHandoffReport;
  final VoidCallback onOpenPipeline;
  final VoidCallback onOpenScenarios;
  final VoidCallback onOpenDeveloperMode;

  void _closeAndRun(BuildContext context, VoidCallback callback) {
    Navigator.of(context).pop();
    callback();
  }

  @override
  Widget build(BuildContext context) => Drawer(
    child: SafeArea(
      child: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          const Padding(
            padding: EdgeInsets.fromLTRB(8, 8, 8, 20),
            child: _CareonWordmark(),
          ),
          ListTile(
            selected: true,
            leading: const Icon(Icons.chat_bubble_outline_rounded),
            title: const Text('대화'),
            onTap: () => Navigator.of(context).pop(),
          ),
          ListTile(
            enabled: recordsEnabled,
            leading: const Icon(Icons.folder_shared_outlined),
            title: const Text('내 기록'),
            onTap: recordsEnabled
                ? () => _closeAndRun(context, onOpenRecords)
                : null,
          ),
          ListTile(
            enabled: recordsEnabled,
            leading: const Icon(Icons.history_rounded),
            title: const Text('이전 대화'),
            onTap: recordsEnabled
                ? () => _closeAndRun(context, onOpenHistory)
                : null,
          ),
          ListTile(
            leading: const Icon(Icons.description_outlined),
            title: const Text('의료진 전달'),
            onTap: () => _closeAndRun(context, onOpenHandoffReport),
          ),
          ListTile(
            leading: const Icon(Icons.account_tree_outlined),
            title: const Text('CareON 작동 방식'),
            onTap: () => _closeAndRun(context, onOpenPipeline),
          ),
          if (developerToolsEnabled) ...[
            const Divider(height: 28),
            ListTile(
              leading: const Icon(Icons.fact_check_outlined),
              title: const Text('테스트 시나리오'),
              onTap: () => _closeAndRun(context, onOpenScenarios),
            ),
            ListTile(
              leading: const Icon(Icons.developer_mode_outlined),
              title: const Text('개발자 모드'),
              onTap: () => _closeAndRun(context, onOpenDeveloperMode),
            ),
          ],
          const SizedBox(height: 18),
          const Padding(
            padding: EdgeInsets.all(12),
            child: Text(
              'CareON은 의료진의 진단이나 치료를 대신하지 않습니다.',
              style: TextStyle(
                color: CareonColors.inkMuted,
                fontSize: 12,
                height: 1.45,
              ),
            ),
          ),
        ],
      ),
    ),
  );
}

class _SidebarItem extends StatelessWidget {
  const _SidebarItem({
    required this.icon,
    required this.label,
    this.selected = false,
    this.tooltip,
    this.onPressed,
  });

  final IconData icon;
  final String label;
  final bool selected;
  final String? tooltip;
  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) {
    final foreground = selected
        ? CareonColors.primaryStrong
        : CareonColors.inkMuted;
    return Tooltip(
      message: tooltip ?? label,
      child: Material(
        color: selected ? CareonColors.primarySoft : Colors.transparent,
        borderRadius: BorderRadius.circular(12),
        child: InkWell(
          onTap: onPressed,
          borderRadius: BorderRadius.circular(12),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
            child: Row(
              children: [
                Icon(icon, size: 20, color: foreground),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    label,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      color: foreground,
                      fontWeight: selected ? FontWeight.w800 : FontWeight.w600,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _CareonContextRail extends StatelessWidget {
  const _CareonContextRail({
    required this.record,
    required this.recordsEnabled,
    required this.onOpenRecords,
    required this.onOpenPipeline,
  });

  final SyntheticVisitRecord? record;
  final bool recordsEnabled;
  final VoidCallback onOpenRecords;
  final VoidCallback onOpenPipeline;

  @override
  Widget build(BuildContext context) => SizedBox(
    width: 272,
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _ContextCard(
          icon: Icons.local_hospital_outlined,
          title: '현재 참고 기록',
          action: recordsEnabled
              ? TextButton(onPressed: onOpenRecords, child: const Text('기록 관리'))
              : null,
          child: switch (record) {
            final record? => Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  visitRecordTitle(record),
                  style: const TextStyle(fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 5),
                Text(
                  record.department,
                  style: const TextStyle(color: CareonColors.inkMuted),
                ),
                const SizedBox(height: 12),
                const Row(
                  children: [
                    Icon(
                      Icons.link_rounded,
                      size: 16,
                      color: CareonColors.primary,
                    ),
                    SizedBox(width: 6),
                    Expanded(
                      child: Text(
                        '새 대화의 참고 정보로 연결됩니다.',
                        style: TextStyle(fontSize: 12),
                      ),
                    ),
                  ],
                ),
              ],
            ),
            null => const Text(
              '선택된 내원 기록이 없습니다.',
              style: TextStyle(color: CareonColors.inkMuted),
            ),
          },
        ),
        const SizedBox(height: 14),
        _ContextCard(
          icon: Icons.shield_outlined,
          title: 'CareON이 확인하는 방식',
          action: TextButton(
            onPressed: onOpenPipeline,
            child: const Text('전체 보기'),
          ),
          child: const Column(
            children: [
              _ProcessStep(index: '1', text: '대화에서 증상과 변화를 구조화해요.'),
              _ProcessStep(index: '2', text: '검토된 안전 규칙을 먼저 확인해요.'),
              _ProcessStep(index: '3', text: '관련 근거가 있을 때만 정보를 보여줘요.'),
            ],
          ),
        ),
        const Spacer(),
        const Padding(
          padding: EdgeInsets.all(8),
          child: Text(
            '필요한 경우 의료진에게 보여 줄 내용을 한곳에 정리할 수 있습니다.',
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

class _ContextCard extends StatelessWidget {
  const _ContextCard({
    required this.icon,
    required this.title,
    required this.child,
    this.action,
  });

  final IconData icon;
  final String title;
  final Widget child;
  final Widget? action;

  @override
  Widget build(BuildContext context) => DecoratedBox(
    decoration: BoxDecoration(
      color: CareonColors.surface,
      border: Border.all(color: CareonColors.border),
      borderRadius: BorderRadius.circular(18),
    ),
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, size: 19, color: CareonColors.primary),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  title,
                  style: const TextStyle(fontWeight: FontWeight.w800),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          child,
          if (action case final action?) ...[
            const SizedBox(height: 8),
            Align(alignment: Alignment.centerLeft, child: action),
          ],
        ],
      ),
    ),
  );
}

class _ProcessStep extends StatelessWidget {
  const _ProcessStep({required this.index, required this.text});

  final String index;
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          width: 24,
          height: 24,
          alignment: Alignment.center,
          decoration: const BoxDecoration(
            color: CareonColors.primarySoft,
            shape: BoxShape.circle,
          ),
          child: Text(
            index,
            style: const TextStyle(
              color: CareonColors.primaryStrong,
              fontSize: 12,
              fontWeight: FontWeight.w800,
            ),
          ),
        ),
        const SizedBox(width: 9),
        Expanded(child: Text(text, style: const TextStyle(fontSize: 13))),
      ],
    ),
  );
}

class _ChatWorkspace extends StatelessWidget {
  const _ChatWorkspace({
    required this.messages,
    required this.loading,
    required this.restoring,
    required this.selectedVisitRecord,
    required this.activeScenario,
    required this.scenarioMessageIndex,
    required this.controller,
    required this.scrollController,
    required this.showRecordBanner,
    required this.onSubmit,
    required this.onStartNewConversation,
    required this.onSuggestionSelected,
  });

  final List<_ChatMessage> messages;
  final bool loading;
  final bool restoring;
  final SyntheticVisitRecord? selectedVisitRecord;
  final DemoChatScenario? activeScenario;
  final int scenarioMessageIndex;
  final TextEditingController controller;
  final ScrollController scrollController;
  final bool showRecordBanner;
  final VoidCallback onSubmit;
  final VoidCallback onStartNewConversation;
  final ValueChanged<String> onSuggestionSelected;

  @override
  Widget build(BuildContext context) => DecoratedBox(
    decoration: BoxDecoration(
      color: CareonColors.surface,
      border: Border.all(color: CareonColors.border),
      borderRadius: BorderRadius.circular(22),
      boxShadow: const [
        BoxShadow(
          color: Color(0x100E2824),
          blurRadius: 24,
          offset: Offset(0, 8),
        ),
      ],
    ),
    child: ClipRRect(
      borderRadius: BorderRadius.circular(21),
      child: Column(
        children: [
          _ChatHeader(hasRecord: selectedVisitRecord != null),
          const _SafetyNotice(),
          if (showRecordBanner)
            if (selectedVisitRecord case final record?)
              _ActiveVisitRecordBanner(record: record),
          Expanded(
            child: ColoredBox(
              color: const Color(0xFFFAF9F7),
              child: ListView.separated(
                controller: scrollController,
                padding: const EdgeInsets.fromLTRB(20, 18, 20, 24),
                itemCount:
                    messages.length +
                    (messages.length == 1 && !loading ? 1 : 0) +
                    (loading ? 1 : 0),
                separatorBuilder: (_, _) => const SizedBox(height: 16),
                itemBuilder: (context, index) {
                  if (index < messages.length) {
                    return _ChatBubble(message: messages[index]);
                  }
                  if (messages.length == 1 && !loading) {
                    return _WelcomeSuggestions(
                      onSelected: onSuggestionSelected,
                    );
                  }
                  return const _TypingIndicator();
                },
              ),
            ),
          ),
          if (activeScenario case final scenario?)
            _ScenarioProgress(
              scenario: scenario,
              messageIndex: scenarioMessageIndex,
              onClose: onStartNewConversation,
            ),
          _MessageComposer(
            controller: controller,
            loading: loading || restoring,
            onSubmit: onSubmit,
          ),
        ],
      ),
    ),
  );
}

class _ChatHeader extends StatelessWidget {
  const _ChatHeader({required this.hasRecord});

  final bool hasRecord;

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    padding: const EdgeInsets.fromLTRB(20, 17, 20, 15),
    decoration: const BoxDecoration(
      color: CareonColors.surface,
      border: Border(bottom: BorderSide(color: CareonColors.border)),
    ),
    child: Row(
      children: [
        Container(
          width: 10,
          height: 10,
          decoration: const BoxDecoration(
            color: Color(0xFF31A56F),
            shape: BoxShape.circle,
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('건강 변화 상담', style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 2),
              const Text(
                '증상과 변화를 편하게 남겨 주세요',
                style: TextStyle(color: CareonColors.inkMuted, fontSize: 12),
              ),
            ],
          ),
        ),
        if (hasRecord)
          const Chip(
            avatar: Icon(Icons.link_rounded, size: 15),
            label: Text('내원 기록 연결됨'),
            visualDensity: VisualDensity.compact,
          ),
      ],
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

class _SafetyNotice extends StatelessWidget {
  const _SafetyNotice();

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    margin: const EdgeInsets.fromLTRB(20, 12, 20, 2),
    padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 9),
    decoration: BoxDecoration(
      color: CareonColors.primarySoft,
      borderRadius: BorderRadius.circular(10),
    ),
    child: const Row(
      children: [
        Icon(
          Icons.health_and_safety_outlined,
          size: 17,
          color: CareonColors.primaryStrong,
        ),
        SizedBox(width: 8),
        Expanded(
          child: Text(
            'CareON은 의료진의 진단이나 치료를 대신하지 않습니다.',
            style: TextStyle(fontSize: 13),
          ),
        ),
      ],
    ),
  );
}

class _WelcomeSuggestions extends StatelessWidget {
  const _WelcomeSuggestions({required this.onSelected});

  final ValueChanged<String> onSelected;

  static const _suggestions = <String>[
    '체온이 평소보다 높아요',
    '열이 내렸다가 다시 났어요',
    '열과 함께 기침이 있어요',
  ];

  @override
  Widget build(BuildContext context) => Align(
    alignment: Alignment.centerLeft,
    child: Padding(
      padding: const EdgeInsets.only(left: 42),
      child: Wrap(
        spacing: 8,
        runSpacing: 8,
        children: [
          for (final suggestion in _suggestions)
            ActionChip(
              avatar: const Icon(Icons.chat_bubble_outline_rounded, size: 16),
              label: Text(suggestion),
              onPressed: () => onSelected(suggestion),
            ),
        ],
      ),
    ),
  );
}

class _ActiveVisitRecordBanner extends StatelessWidget {
  const _ActiveVisitRecordBanner({required this.record});

  final SyntheticVisitRecord record;

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    margin: const EdgeInsets.fromLTRB(20, 8, 20, 0),
    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
    decoration: BoxDecoration(
      color: CareonColors.surfaceSubtle,
      borderRadius: BorderRadius.circular(10),
    ),
    child: Row(
      children: [
        const Icon(
          Icons.local_hospital_outlined,
          size: 18,
          color: CareonColors.primaryStrong,
        ),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            '${visitRecordTitle(record)} 참고 중',
            style: const TextStyle(fontWeight: FontWeight.w700),
          ),
        ),
      ],
    ),
  );
}

class _ScenarioProgress extends StatelessWidget {
  const _ScenarioProgress({
    required this.scenario,
    required this.messageIndex,
    required this.onClose,
  });

  final DemoChatScenario scenario;
  final int messageIndex;
  final VoidCallback onClose;

  @override
  Widget build(BuildContext context) {
    final complete = messageIndex >= scenario.messages.length;
    final position = complete ? scenario.messages.length : messageIndex + 1;
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.fromLTRB(16, 0, 16, 8),
      padding: const EdgeInsets.fromLTRB(14, 10, 6, 10),
      decoration: BoxDecoration(
        color: CareonColors.warningSoft,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        children: [
          const Icon(
            Icons.fact_check_outlined,
            size: 19,
            color: CareonColors.warning,
          ),
          const SizedBox(width: 9),
          Expanded(
            child: Text(
              complete
                  ? '${scenario.title} · 실행 완료'
                  : '${scenario.title} · $position / ${scenario.messages.length}',
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
          ),
          IconButton(
            tooltip: '시나리오 종료',
            onPressed: onClose,
            icon: const Icon(Icons.close_rounded),
          ),
        ],
      ),
    );
  }
}

class _ChatBubble extends StatelessWidget {
  const _ChatBubble({required this.message});

  final _ChatMessage message;

  @override
  Widget build(BuildContext context) {
    final isUser = message.role == _ChatRole.user;
    final isError = message.role == _ChatRole.error;
    return Align(
      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 700),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            if (!isUser) ...[
              Container(
                width: 32,
                height: 32,
                alignment: Alignment.center,
                decoration: BoxDecoration(
                  color: isError
                      ? CareonColors.dangerSoft
                      : CareonColors.primarySoft,
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Icon(
                  isError
                      ? Icons.error_outline_rounded
                      : Icons.favorite_outline_rounded,
                  size: 18,
                  color: isError
                      ? CareonColors.danger
                      : CareonColors.primaryStrong,
                ),
              ),
              const SizedBox(width: 10),
            ],
            Flexible(
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: isUser
                      ? CareonColors.primary
                      : isError
                      ? CareonColors.dangerSoft
                      : CareonColors.surface,
                  border: isUser
                      ? null
                      : Border.all(color: CareonColors.border),
                  borderRadius: BorderRadius.only(
                    topLeft: const Radius.circular(18),
                    topRight: const Radius.circular(18),
                    bottomLeft: Radius.circular(isUser ? 18 : 5),
                    bottomRight: Radius.circular(isUser ? 5 : 18),
                  ),
                ),
                child: Padding(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 17,
                    vertical: 14,
                  ),
                  child: switch (message.response) {
                    final response? => _AssistantResponse(response: response),
                    null => Text(
                      message.text ?? '',
                      style: TextStyle(
                        color: isUser ? Colors.white : CareonColors.ink,
                        height: 1.45,
                      ),
                    ),
                  },
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _AssistantResponse extends StatelessWidget {
  const _AssistantResponse({required this.response});

  final AblationDemoResponse response;

  @override
  Widget build(BuildContext context) {
    final content = response.status == DecisionStatus.needsInfo
        ? _FollowUpResponse(response: response)
        : _UserResult(response: response);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (response.profileContext case final profileContext?) ...[
          Row(
            children: [
              const Icon(Icons.folder_shared_outlined, size: 17),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  profileContext.appliedFields.contains(
                        'neutropenia_from_cancer_therapy',
                      )
                      ? '내원 기록의 호중구 감소 상태를 이번 판정에 적용했어요.'
                      : '저장된 내원 기록을 참고했어요.',
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
        ],
        content,
      ],
    );
  }
}

class _FollowUpResponse extends StatelessWidget {
  const _FollowUpResponse({required this.response});

  final AblationDemoResponse response;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      const Text('추가로 확인할 내용이 있어요.'),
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
    ],
  );
}

class _UserResult extends StatelessWidget {
  const _UserResult({required this.response});

  final AblationDemoResponse response;

  @override
  Widget build(BuildContext context) {
    final facts =
        response.extraction
            ?.userReadableFacts(
              profileAppliedFields:
                  response.profileContext?.appliedFields.toSet() ??
                  const <String>{},
            )
            .map(patientFacingFact)
            .toList() ??
        const [];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (facts.isNotEmpty) ...[
          Text('확인된 내용', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          for (final fact in facts)
            Padding(
              padding: const EdgeInsets.only(bottom: 5),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(Icons.check_circle_outline, size: 18),
                  const SizedBox(width: 8),
                  Expanded(child: Text(fact)),
                ],
              ),
            ),
          const Divider(height: 28),
        ],
        Text(
          response.abstentionReason == 'out_of_scope'
              ? '추가 증상 확인'
              : response.status == DecisionStatus.abstain
              ? '현재 내용 확인 완료'
              : '안내 결과',
          style: Theme.of(context).textTheme.titleMedium,
        ),
        if (response.action case final action?) ...[
          const SizedBox(height: 10),
          _ActionGuidance(action: action, status: response.status),
          if (response.patientInformation.isNotEmpty) ...[
            const SizedBox(height: 14),
            _PatientInformationSection(items: response.patientInformation),
          ],
          if (response.handoffReport case final report?) ...[
            const SizedBox(height: 14),
            _HandoffReportCard(report: report),
          ],
          if (response.status == DecisionStatus.selfCare) ...[
            const SizedBox(height: 14),
            _AdditionalSymptomsPrompt(extraction: response.extraction),
          ],
        ] else ...[
          const SizedBox(height: 8),
          if (response.abstentionReason == 'out_of_scope') ...[
            Text(response.assistantMessage),
          ] else if (response.abstentionReason ==
              'clinical_domain_not_configured') ...[
            const Text(
              '기록 완료 · 안전 규칙 검토 대기',
              style: TextStyle(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 6),
            Text(response.assistantMessage),
            const SizedBox(height: 10),
            _AdditionalSymptomsPrompt(extraction: response.extraction),
          ] else if (response.status == DecisionStatus.abstain) ...[
            Text(response.assistantMessage),
            const SizedBox(height: 10),
            _AdditionalSymptomsPrompt(extraction: response.extraction),
          ] else
            Text(_resultMessage(response.status)),
        ],
      ],
    );
  }

  String _resultMessage(DecisionStatus status) => switch (status) {
    DecisionStatus.urgentEvaluation => '입력한 정보에 안전 규칙을 적용했습니다.',
    DecisionStatus.contactClinician => '입력한 정보에 검토된 규칙을 적용했습니다.',
    DecisionStatus.abstain => '현재 입력만으로는 안전하게 안내하기 어렵습니다.',
    DecisionStatus.configurationBlocked => '현재 안내 기능을 준비하고 있습니다.',
    DecisionStatus.selfCare => '입력한 건강 정보를 확인했습니다.',
    DecisionStatus.needsInfo => '추가 확인이 필요합니다.',
  };
}

class _AdditionalSymptomsPrompt extends StatelessWidget {
  const _AdditionalSymptomsPrompt({required this.extraction});

  final AblationExtraction? extraction;

  @override
  Widget build(BuildContext context) {
    final examples = additionalSymptomExamples(extraction);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(13),
      decoration: BoxDecoration(
        color: CareonColors.primarySoft,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            '다른 증상이나 변화가 있다면 같은 대화에서 계속 알려 주세요.',
            style: TextStyle(fontWeight: FontWeight.w700, height: 1.45),
          ),
          const SizedBox(height: 5),
          Text(
            '아직 확인하지 않은 변화 예: ${examples.join(', ')}',
            style: const TextStyle(
              color: CareonColors.inkMuted,
              fontSize: 13,
              height: 1.4,
            ),
          ),
        ],
      ),
    );
  }
}

class _PatientInformationSection extends StatelessWidget {
  const _PatientInformationSection({required this.items});

  final List<AblationPatientInformation> items;

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: const Color(0xFFEAF3F8),
      borderRadius: BorderRadius.circular(14),
      border: Border.all(color: CareonColors.border),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            const Icon(Icons.menu_book_outlined, size: 20),
            const SizedBox(width: 8),
            Text(
              '근거에서 확인한 정보',
              style: Theme.of(
                context,
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
            ),
          ],
        ),
        const SizedBox(height: 10),
        for (final item in items) ...[
          Text(item.title, style: const TextStyle(fontWeight: FontWeight.w700)),
          const SizedBox(height: 4),
          Text(item.body),
          const SizedBox(height: 5),
          Material(
            color: Colors.transparent,
            child: ExpansionTile(
              tilePadding: EdgeInsets.zero,
              childrenPadding: EdgeInsets.zero,
              title: const Text(
                '검토된 의료 근거를 참고했습니다',
                style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700),
              ),
              children: [
                Align(
                  alignment: Alignment.centerLeft,
                  child: Text(
                    '${item.documentTitle} · ${item.locator}',
                    style: const TextStyle(
                      color: Color(0xFF5F6368),
                      fontSize: 12,
                    ),
                  ),
                ),
              ],
            ),
          ),
          if (item != items.last) const Divider(height: 22),
        ],
        const SizedBox(height: 3),
        const Text(
          '현재 대화와 관련된 검토 근거가 있을 때만 추가 정보를 표시합니다.',
          style: TextStyle(color: Color(0xFF5F6368), fontSize: 12),
        ),
      ],
    ),
  );
}

class _HandoffReportCard extends StatelessWidget {
  const _HandoffReportCard({required this.report});

  final AblationHandoffReport report;

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: Colors.white,
      border: Border.all(color: CareonColors.border),
      borderRadius: BorderRadius.circular(14),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            const Icon(Icons.description_outlined),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                '의료진 전달용 요약',
                style: Theme.of(
                  context,
                ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
              ),
            ),
            const Chip(label: Text('자동 생성됨')),
          ],
        ),
        const SizedBox(height: 8),
        Text(
          '확인된 내용 ${report.confirmedFacts.length}개 · 대화 ${report.conversation.length}턴',
        ),
        const SizedBox(height: 10),
        FilledButton.tonalIcon(
          onPressed: () => Navigator.of(context).push(
            MaterialPageRoute<void>(
              builder: (_) => CareonHandoffReportPage(report: report),
            ),
          ),
          icon: const Icon(Icons.open_in_new_rounded),
          label: const Text('요약 보기'),
        ),
      ],
    ),
  );
}

class _ActionGuidance extends StatelessWidget {
  const _ActionGuidance({required this.action, required this.status});

  final AblationAction action;
  final DecisionStatus status;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final isSelfCare = status == DecisionStatus.selfCare;
    final accent = isSelfCare ? CareonColors.primary : colors.error;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: isSelfCare ? CareonColors.primarySoft : CareonColors.dangerSoft,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: accent.withValues(alpha: 0.25)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                isSelfCare
                    ? Icons.health_and_safety_outlined
                    : Icons.priority_high_rounded,
                color: accent,
              ),
              const SizedBox(width: 8),
              Text(
                isSelfCare ? '근거에 따른 대처 방법' : '지금 해야 할 일',
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                  color: accent,
                  fontWeight: FontWeight.w800,
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Text(
            action.title,
            style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 17),
          ),
          const SizedBox(height: 10),
          for (final (index, step) in action.steps.indexed)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Container(
                    width: 22,
                    height: 22,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      color: accent,
                      shape: BoxShape.circle,
                    ),
                    child: Text(
                      '${index + 1}',
                      style: TextStyle(
                        color: isSelfCare ? Colors.white : colors.onError,
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                  const SizedBox(width: 9),
                  Expanded(child: Text(step)),
                ],
              ),
            ),
          const SizedBox(height: 2),
          const Text(
            '검토된 규칙이 선택한 고정 안내이며, AI가 행동 문구를 자유 생성하지 않습니다.',
            style: TextStyle(color: Color(0xFF5F6368), fontSize: 12),
          ),
        ],
      ),
    );
  }
}

class _TypingIndicator extends StatelessWidget {
  const _TypingIndicator();

  @override
  Widget build(BuildContext context) => const Align(
    alignment: Alignment.centerLeft,
    child: DecoratedBox(
      decoration: BoxDecoration(
        color: CareonColors.surface,
        borderRadius: BorderRadius.all(Radius.circular(18)),
        border: Border.fromBorderSide(BorderSide(color: CareonColors.border)),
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
  Widget build(BuildContext context) => DecoratedBox(
    decoration: const BoxDecoration(
      color: CareonColors.surface,
      border: Border(top: BorderSide(color: CareonColors.border)),
    ),
    child: Padding(
      padding: const EdgeInsets.fromLTRB(16, 14, 14, 16),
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
