enum DecisionStatus {
  configurationBlocked,
  urgentEvaluation,
  contactClinician,
  needsInfo,
  abstain,
  selfCare;

  static DecisionStatus fromJson(String value) => switch (value) {
    'configuration_blocked' => DecisionStatus.configurationBlocked,
    'urgent_evaluation' => DecisionStatus.urgentEvaluation,
    'contact_clinician' => DecisionStatus.contactClinician,
    'needs_info' => DecisionStatus.needsInfo,
    'abstain' => DecisionStatus.abstain,
    'self_care' => DecisionStatus.selfCare,
    _ => throw FormatException('Unknown decision status: $value'),
  };

  String get wireValue => switch (this) {
    DecisionStatus.configurationBlocked => 'configuration_blocked',
    DecisionStatus.urgentEvaluation => 'urgent_evaluation',
    DecisionStatus.contactClinician => 'contact_clinician',
    DecisionStatus.needsInfo => 'needs_info',
    DecisionStatus.abstain => 'abstain',
    DecisionStatus.selfCare => 'self_care',
  };
}

class ActionMessage {
  const ActionMessage({required this.code, required this.displayText});

  factory ActionMessage.fromJson(Map<String, Object?> json) => ActionMessage(
    code: _requiredString(json, 'code'),
    displayText: _requiredString(json, 'display_text'),
  );

  final String code;
  final String displayText;
}

class Citation {
  const Citation({
    required this.documentId,
    required this.documentVersion,
    required this.locator,
    required this.chunkId,
  });

  factory Citation.fromJson(Map<String, Object?> json) => Citation(
    documentId: _requiredString(json, 'document_id'),
    documentVersion: _requiredString(json, 'document_version'),
    locator: _requiredString(json, 'locator'),
    chunkId: _requiredString(json, 'chunk_id'),
  );

  final String documentId;
  final String documentVersion;
  final String locator;
  final String chunkId;
}

class MessageResponse {
  const MessageResponse({
    required this.status,
    required this.traceId,
    required this.missingFields,
    required this.configurationBlockers,
    required this.citations,
    this.action,
    this.fixedMessage,
    this.groundedExplanation,
    this.abstentionReason,
  });

  factory MessageResponse.fromJson(Map<String, Object?> json) {
    final status = DecisionStatus.fromJson(_requiredString(json, 'status'));
    final actionJson = json['action'];
    final structuredObservation = json['structured_observation'];
    if (structuredObservation != null) {
      _objectMap(structuredObservation, 'structured_observation');
    }
    final ruleHits = _objectList(json['rule_hits'], 'rule_hits');
    final response = MessageResponse(
      status: status,
      traceId: _requiredString(json, 'trace_id'),
      missingFields: _stringList(json['missing_fields'], 'missing_fields'),
      configurationBlockers: _stringList(
        json['configuration_blockers'],
        'configuration_blockers',
      ),
      citations: _objectList(
        json['citations'],
        'citations',
      ).map(Citation.fromJson).toList(growable: false),
      action: actionJson == null
          ? null
          : ActionMessage.fromJson(_objectMap(actionJson, 'action')),
      fixedMessage: _optionalString(json['fixed_message'], 'fixed_message'),
      groundedExplanation: _optionalString(
        json['grounded_explanation'],
        'grounded_explanation',
      ),
      abstentionReason: _optionalString(
        json['abstention_reason'],
        'abstention_reason',
      ),
    );
    if (status == DecisionStatus.configurationBlocked) {
      final hasClinicalOutput =
          response.missingFields.isNotEmpty ||
          structuredObservation != null ||
          response.action != null ||
          response.fixedMessage != null ||
          response.groundedExplanation != null ||
          ruleHits.isNotEmpty ||
          response.citations.isNotEmpty;
      if (hasClinicalOutput || response.configurationBlockers.isEmpty) {
        throw const FormatException(
          'configuration_blocked response violated the client safety contract',
        );
      }
    }
    return response;
  }

  final DecisionStatus status;
  final String traceId;
  final List<String> missingFields;
  final ActionMessage? action;
  final String? fixedMessage;
  final String? groundedExplanation;
  final String? abstentionReason;
  final List<String> configurationBlockers;
  final List<Citation> citations;
}

String _requiredString(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! String || value.isEmpty) {
    throw FormatException('$key must be a non-empty string');
  }
  return value;
}

String? _optionalString(Object? value, String key) {
  if (value == null) return null;
  if (value is! String || value.isEmpty) {
    throw FormatException('$key must be null or a non-empty string');
  }
  return value;
}

List<String> _stringList(Object? value, String key) {
  if (value is! List<Object?> || value.any((item) => item is! String)) {
    throw FormatException('$key must be a string list');
  }
  return value.cast<String>().toList(growable: false);
}

List<Map<String, Object?>> _objectList(Object? value, String key) {
  if (value is! List<Object?>) {
    throw FormatException('$key must be an object list');
  }
  return value.map((item) => _objectMap(item, key)).toList(growable: false);
}

Map<String, Object?> _objectMap(Object? value, String key) {
  if (value is! Map<String, Object?>) {
    throw FormatException('$key must contain JSON objects');
  }
  return value;
}
