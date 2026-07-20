import 'package:careon_web/src/models/ablation_demo.dart';
import 'package:shared_preferences/shared_preferences.dart';

abstract interface class AblationSessionRecoveryApi {
  Future<AblationSessionSnapshot> readSyntheticSession(String sessionId);
}

abstract interface class AblationSessionCheckpointStore {
  Future<String?> read();

  Future<void> write(String sessionId);

  Future<void> clear();
}

class SharedPreferencesAblationSessionCheckpointStore
    implements AblationSessionCheckpointStore {
  const SharedPreferencesAblationSessionCheckpointStore();

  static const _key = 'careon.ablation.session_id';

  @override
  Future<String?> read() async {
    final preferences = await SharedPreferences.getInstance();
    return preferences.getString(_key);
  }

  @override
  Future<void> write(String sessionId) async {
    final preferences = await SharedPreferences.getInstance();
    await preferences.setString(_key, sessionId);
  }

  @override
  Future<void> clear() async {
    final preferences = await SharedPreferences.getInstance();
    await preferences.remove(_key);
  }
}

class AblationStoredTurn {
  const AblationStoredTurn({
    required this.message,
    required this.response,
    required this.createdAt,
  });

  factory AblationStoredTurn.fromJson(Map<String, Object?> json) {
    final request = _objectMap(json['request'], 'request');
    if (request['synthetic'] != true) {
      throw const FormatException('Restored turn must be synthetic');
    }
    return AblationStoredTurn(
      message: _requiredString(request, 'message'),
      response: AblationDemoResponse.fromJson(
        _objectMap(json['response'], 'response'),
      ),
      createdAt: DateTime.parse(_requiredString(json, 'created_at')),
    );
  }

  final String message;
  final AblationDemoResponse response;
  final DateTime createdAt;
}

class AblationSessionSnapshot {
  const AblationSessionSnapshot({
    required this.sessionId,
    required this.profile,
    required this.createdAt,
    required this.turns,
  });

  factory AblationSessionSnapshot.fromJson(Map<String, Object?> json) {
    if (json['synthetic'] != true) {
      throw const FormatException('Restored session must be synthetic');
    }
    final profile = SyntheticPatientProfileView.fromJson(
      _objectMap(json['profile'], 'profile'),
    );
    return AblationSessionSnapshot(
      sessionId: _requiredString(json, 'session_id'),
      profile: profile.values,
      createdAt: DateTime.parse(_requiredString(json, 'created_at')),
      turns: _objectList(
        json['turns'],
        'turns',
      ).map(AblationStoredTurn.fromJson).toList(growable: false),
    );
  }

  final String sessionId;
  final Map<String, Object?> profile;
  final DateTime createdAt;
  final List<AblationStoredTurn> turns;
}

Map<String, Object?> _objectMap(Object? value, String field) {
  if (value is! Map<String, Object?>) {
    throw FormatException('$field must be an object');
  }
  return value;
}

List<Map<String, Object?>> _objectList(Object? value, String field) {
  if (value is! List<Object?>) {
    throw FormatException('$field must be a list');
  }
  return value.map((item) => _objectMap(item, field)).toList(growable: false);
}

String _requiredString(Map<String, Object?> json, String field) {
  final value = json[field];
  if (value is! String || value.isEmpty) {
    throw FormatException('$field must be a non-empty string');
  }
  return value;
}
