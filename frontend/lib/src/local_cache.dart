import 'dart:convert';

import 'package:careon_web/src/models/ablation_demo.dart';
import 'package:shared_preferences/shared_preferences.dart';

abstract interface class CareonLocalDataStore {
  Future<List<CachedConversationSummary>> readConversationSummaries();

  Future<void> upsertConversationSummary(CachedConversationSummary summary);

  Future<List<SyntheticVisitRecord>> readVisitRecords();

  Future<void> writeVisitRecords(List<SyntheticVisitRecord> records);

  Future<String?> readSelectedVisitRecordId();

  Future<void> writeSelectedVisitRecordId(String visitRecordId);
}

class CachedConversationSummary {
  const CachedConversationSummary({
    required this.sessionId,
    required this.title,
    required this.createdAt,
    required this.updatedAt,
    required this.visitRecordId,
    this.finalStatus,
  });

  factory CachedConversationSummary.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'session_id',
      'title',
      'created_at',
      'updated_at',
      'visit_record_id',
      'final_status',
    });
    return CachedConversationSummary(
      sessionId: _requiredString(json, 'session_id'),
      title: _requiredString(json, 'title'),
      createdAt: DateTime.parse(_requiredString(json, 'created_at')),
      updatedAt: DateTime.parse(_requiredString(json, 'updated_at')),
      visitRecordId: _nullableString(json, 'visit_record_id'),
      finalStatus: _nullableString(json, 'final_status'),
    );
  }

  final String sessionId;
  final String title;
  final DateTime createdAt;
  final DateTime updatedAt;
  final String? visitRecordId;
  final String? finalStatus;

  Map<String, Object?> toJson() => <String, Object?>{
    'session_id': sessionId,
    'title': title,
    'created_at': createdAt.toUtc().toIso8601String(),
    'updated_at': updatedAt.toUtc().toIso8601String(),
    'visit_record_id': visitRecordId,
    'final_status': finalStatus,
  };
}

class SyntheticVisitRecord {
  const SyntheticVisitRecord({
    required this.id,
    required this.title,
    required this.department,
    required this.occurredAt,
    required this.profile,
  });

  factory SyntheticVisitRecord.fromProfile(Map<String, Object?> profile) {
    final validated = SyntheticPatientProfileView.fromJson(profile).values;
    final fixtureId = validated['fixture_id'];
    if (fixtureId is! String || fixtureId.isEmpty) {
      throw const FormatException(
        'Synthetic visit profile requires fixture_id',
      );
    }
    final dateText =
        validated['latest_blood_test_date'] ?? validated['discharge_date'];
    if (dateText is! String) {
      throw const FormatException(
        'Synthetic visit profile requires a reference date',
      );
    }
    return SyntheticVisitRecord(
      id: fixtureId,
      title: 'AML 퇴원 후 합성 내원 기록',
      department: '혈액종양내과',
      occurredAt: _parseDate(dateText),
      profile: Map<String, Object?>.unmodifiable(validated),
    );
  }

  factory SyntheticVisitRecord.fromJson(Map<String, Object?> json) {
    _rejectUnexpected(json, const <String>{
      'synthetic',
      'id',
      'title',
      'department',
      'occurred_at',
      'profile',
    });
    if (json['synthetic'] != true) {
      throw const FormatException(
        'Cached visit record must be explicitly synthetic',
      );
    }
    final id = _requiredString(json, 'id');
    final profile = SyntheticPatientProfileView.fromJson(
      _objectMap(json['profile'], 'profile'),
    ).values;
    if (profile['fixture_id'] != id) {
      throw const FormatException(
        'Visit record and profile identifiers must match',
      );
    }
    return SyntheticVisitRecord(
      id: id,
      title: _requiredString(json, 'title'),
      department: _requiredString(json, 'department'),
      occurredAt: DateTime.parse(_requiredString(json, 'occurred_at')),
      profile: Map<String, Object?>.unmodifiable(profile),
    );
  }

  final String id;
  final String title;
  final String department;
  final DateTime occurredAt;
  final Map<String, Object?> profile;

  Map<String, Object?> toJson() => <String, Object?>{
    'synthetic': true,
    'id': id,
    'title': title,
    'department': department,
    'occurred_at': occurredAt.toUtc().toIso8601String(),
    'profile': profile,
  };

  List<String> readableFacts() => SyntheticPatientProfileView.fromJson(
    profile,
  ).readableFacts().toList(growable: false);
}

class SharedPreferencesCareonLocalDataStore implements CareonLocalDataStore {
  const SharedPreferencesCareonLocalDataStore();

  static const _conversationKey = 'careon.ablation.conversation_summaries.v1';
  static const _visitRecordKey = 'careon.ablation.visit_records.v1';
  static const _selectedVisitRecordKey =
      'careon.ablation.selected_visit_record.v1';
  static const _maximumConversations = 20;

  @override
  Future<List<CachedConversationSummary>> readConversationSummaries() async {
    final preferences = await SharedPreferences.getInstance();
    return _decodeList(
      preferences.getStringList(_conversationKey) ?? const <String>[],
      CachedConversationSummary.fromJson,
    );
  }

  @override
  Future<void> upsertConversationSummary(
    CachedConversationSummary summary,
  ) async {
    final current = await readConversationSummaries();
    final updated = <CachedConversationSummary>[
      summary,
      ...current.where((item) => item.sessionId != summary.sessionId),
    ]..sort((left, right) => right.updatedAt.compareTo(left.updatedAt));
    final preferences = await SharedPreferences.getInstance();
    await preferences.setStringList(
      _conversationKey,
      updated
          .take(_maximumConversations)
          .map((item) => jsonEncode(item.toJson()))
          .toList(growable: false),
    );
  }

  @override
  Future<List<SyntheticVisitRecord>> readVisitRecords() async {
    final preferences = await SharedPreferences.getInstance();
    return _decodeList(
      preferences.getStringList(_visitRecordKey) ?? const <String>[],
      SyntheticVisitRecord.fromJson,
    );
  }

  @override
  Future<void> writeVisitRecords(List<SyntheticVisitRecord> records) async {
    final preferences = await SharedPreferences.getInstance();
    await preferences.setStringList(
      _visitRecordKey,
      records.map((item) => jsonEncode(item.toJson())).toList(growable: false),
    );
  }

  @override
  Future<String?> readSelectedVisitRecordId() async {
    final preferences = await SharedPreferences.getInstance();
    return preferences.getString(_selectedVisitRecordKey);
  }

  @override
  Future<void> writeSelectedVisitRecordId(String visitRecordId) async {
    final preferences = await SharedPreferences.getInstance();
    await preferences.setString(_selectedVisitRecordKey, visitRecordId);
  }
}

List<T> _decodeList<T>(
  List<String> encoded,
  T Function(Map<String, Object?> json) decode,
) => encoded
    .map((item) {
      final value = jsonDecode(item);
      if (value is! Map<String, Object?>) {
        throw const FormatException('Cached record must be an object');
      }
      return decode(value);
    })
    .toList(growable: false);

Map<String, Object?> _objectMap(Object? value, String field) {
  if (value is! Map<String, Object?>) {
    throw FormatException('$field must be an object');
  }
  return value;
}

String _requiredString(Map<String, Object?> json, String field) {
  final value = json[field];
  if (value is! String || value.isEmpty) {
    throw FormatException('$field must be a non-empty string');
  }
  return value;
}

String? _nullableString(Map<String, Object?> json, String field) {
  final value = json[field];
  if (value == null) return null;
  if (value is! String || value.isEmpty) {
    throw FormatException('$field must be null or a non-empty string');
  }
  return value;
}

void _rejectUnexpected(Map<String, Object?> json, Set<String> allowed) {
  final unexpected = json.keys.where((key) => !allowed.contains(key));
  if (unexpected.isNotEmpty) {
    throw FormatException('Unexpected fields: ${unexpected.join(', ')}');
  }
}

DateTime _parseDate(String value) =>
    RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(value)
    ? DateTime.parse('${value}T00:00:00Z')
    : DateTime.parse(value);
