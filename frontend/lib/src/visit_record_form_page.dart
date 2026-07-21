import 'package:careon_web/src/local_cache.dart';
import 'package:careon_web/src/submission_presentation.dart';
import 'package:flutter/material.dart';

class VisitRecordFormPage extends StatefulWidget {
  const VisitRecordFormPage({this.initialRecord, super.key});

  final SyntheticVisitRecord? initialRecord;

  @override
  State<VisitRecordFormPage> createState() => _VisitRecordFormPageState();
}

class _VisitRecordFormPageState extends State<VisitRecordFormPage> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _titleController;
  late final TextEditingController _departmentController;
  late final TextEditingController _visitDateController;
  late final TextEditingController _ageController;
  late final TextEditingController _latestBloodTestDateController;
  late final TextEditingController _ancValueController;
  late final TextEditingController _ancUnitController;
  late final TextEditingController _plateletValueController;
  late final TextEditingController _plateletUnitController;
  late final TextEditingController _latestChemotherapyDateController;
  late final TextEditingController _dischargeDateController;
  late final TextEditingController _nextOutpatientDateController;
  String? _elnRiskGroup;
  String? _mrdStatus;
  bool? _stemCellTransplantReceived;
  bool? _centralVenousCatheterPresent;
  bool? _neutropeniaFromCancerTherapy;
  bool? _ancExpectedBelow500Within48h;

  Map<String, Object?> get _initialProfile =>
      widget.initialRecord?.profile ?? const <String, Object?>{};

  @override
  void initState() {
    super.initState();
    final profile = _initialProfile;
    _titleController = TextEditingController(
      text: widget.initialRecord == null
          ? ''
          : visitRecordTitle(widget.initialRecord!),
    );
    _departmentController = TextEditingController(
      text: widget.initialRecord?.department ?? '혈액종양내과',
    );
    _visitDateController = TextEditingController(
      text: _date(widget.initialRecord?.occurredAt ?? DateTime.now()),
    );
    _ageController = TextEditingController(text: _text(profile['age_years']));
    _latestBloodTestDateController = TextEditingController(
      text: _text(profile['latest_blood_test_date']),
    );
    final anc = _measurement(profile['anc']);
    _ancValueController = TextEditingController(text: _text(anc?['value']));
    _ancUnitController = TextEditingController(text: _text(anc?['unit']));
    final platelet = _measurement(profile['platelet']);
    _plateletValueController = TextEditingController(
      text: _text(platelet?['value']),
    );
    _plateletUnitController = TextEditingController(
      text: _text(platelet?['unit']),
    );
    _latestChemotherapyDateController = TextEditingController(
      text: _text(profile['latest_chemotherapy_date']),
    );
    _dischargeDateController = TextEditingController(
      text: _text(profile['discharge_date']),
    );
    _nextOutpatientDateController = TextEditingController(
      text: _text(profile['next_outpatient_date']),
    );
    _elnRiskGroup = _nullableText(profile['eln_risk_group']);
    _mrdStatus = _nullableText(profile['mrd_status']);
    _stemCellTransplantReceived =
        profile['stem_cell_transplant_received'] as bool?;
    _centralVenousCatheterPresent =
        profile['central_venous_catheter_present'] as bool?;
    _neutropeniaFromCancerTherapy =
        profile['neutropenia_from_cancer_therapy'] as bool?;
    _ancExpectedBelow500Within48h =
        profile['anc_expected_below_500_within_48h'] as bool?;
  }

  @override
  void dispose() {
    for (final controller in <TextEditingController>[
      _titleController,
      _departmentController,
      _visitDateController,
      _ageController,
      _latestBloodTestDateController,
      _ancValueController,
      _ancUnitController,
      _plateletValueController,
      _plateletUnitController,
      _latestChemotherapyDateController,
      _dischargeDateController,
      _nextOutpatientDateController,
    ]) {
      controller.dispose();
    }
    super.dispose();
  }

  void _save() {
    if (!_formKey.currentState!.validate()) return;
    final id =
        widget.initialRecord?.id ??
        'VISIT_LOCAL_${DateTime.now().toUtc().microsecondsSinceEpoch}';
    final profile = <String, Object?>{'fixture_id': id};
    _putInt(profile, 'age_years', _ageController.text);
    _putText(profile, 'eln_risk_group', _elnRiskGroup);
    _putText(profile, 'mrd_status', _mrdStatus);
    _putBool(
      profile,
      'stem_cell_transplant_received',
      _stemCellTransplantReceived,
    );
    _putBool(
      profile,
      'central_venous_catheter_present',
      _centralVenousCatheterPresent,
    );
    _putBool(
      profile,
      'neutropenia_from_cancer_therapy',
      _neutropeniaFromCancerTherapy,
    );
    _putText(
      profile,
      'latest_blood_test_date',
      _latestBloodTestDateController.text,
    );
    _putMeasurement(
      profile,
      'anc',
      _ancValueController.text,
      _ancUnitController.text,
    );
    _putBool(
      profile,
      'anc_expected_below_500_within_48h',
      _ancExpectedBelow500Within48h,
    );
    _putMeasurement(
      profile,
      'platelet',
      _plateletValueController.text,
      _plateletUnitController.text,
    );
    _putText(
      profile,
      'latest_chemotherapy_date',
      _latestChemotherapyDateController.text,
    );
    _putText(profile, 'discharge_date', _dischargeDateController.text);
    _putText(
      profile,
      'next_outpatient_date',
      _nextOutpatientDateController.text,
    );

    Navigator.of(context).pop(
      SyntheticVisitRecord(
        id: id,
        title: _titleController.text.trim(),
        department: _departmentController.text.trim(),
        occurredAt: _parseDate(_visitDateController.text),
        profile: Map<String, Object?>.unmodifiable(profile),
      ),
    );
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: Text(widget.initialRecord == null ? '기록 추가' : '기록 수정'),
    ),
    bottomNavigationBar: SafeArea(
      minimum: const EdgeInsets.fromLTRB(20, 8, 20, 16),
      child: FilledButton.icon(
        key: const ValueKey('save-visit-record'),
        onPressed: _save,
        icon: const Icon(Icons.save_outlined),
        label: Text(
          widget.initialRecord == null ? '기록 저장 및 채팅에 적용' : '수정 내용 저장',
        ),
      ),
    ),
    body: Form(
      key: _formKey,
      child: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Card(
            color: Theme.of(context).colorScheme.secondaryContainer,
            child: const Padding(
              padding: EdgeInsets.all(16),
              child: Text(
                '개인 식별정보는 입력하지 마세요. 이 브라우저 저장소는 '
                '암호화된 의료정보 저장소가 아닙니다.',
              ),
            ),
          ),
          const SizedBox(height: 16),
          Text('기본 정보', style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 12),
          TextFormField(
            key: const ValueKey('visit-title-input'),
            controller: _titleController,
            maxLength: 100,
            decoration: const InputDecoration(
              labelText: '기록 이름',
              border: OutlineInputBorder(),
            ),
            validator: (value) => _required(value, '기록 이름'),
          ),
          const SizedBox(height: 12),
          TextFormField(
            key: const ValueKey('visit-department-input'),
            controller: _departmentController,
            maxLength: 60,
            decoration: const InputDecoration(
              labelText: '진료과',
              border: OutlineInputBorder(),
            ),
            validator: (value) => _required(value, '진료과'),
          ),
          const SizedBox(height: 12),
          _DateField(
            controller: _visitDateController,
            label: '내원일',
            required: true,
          ),
          const SizedBox(height: 24),
          Text('진료 당시 정보', style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 4),
          const Text('알고 있는 항목만 입력해도 됩니다. 빈 항목은 채팅 판단에 사용하지 않습니다.'),
          const SizedBox(height: 12),
          TextFormField(
            key: const ValueKey('visit-age-input'),
            controller: _ageController,
            keyboardType: TextInputType.number,
            decoration: const InputDecoration(
              labelText: '나이',
              suffixText: '세',
              border: OutlineInputBorder(),
            ),
            validator: _validateAge,
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<String>(
            initialValue: _elnRiskGroup,
            decoration: const InputDecoration(
              labelText: 'ELN 위험군',
              border: OutlineInputBorder(),
            ),
            items: const [
              DropdownMenuItem(value: 'favorable', child: Text('Favorable')),
              DropdownMenuItem(
                value: 'intermediate',
                child: Text('Intermediate'),
              ),
              DropdownMenuItem(value: 'adverse', child: Text('Adverse')),
            ],
            onChanged: (value) => setState(() => _elnRiskGroup = value),
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<String>(
            initialValue: _mrdStatus,
            decoration: const InputDecoration(
              labelText: 'MRD 상태',
              border: OutlineInputBorder(),
            ),
            items: const [
              DropdownMenuItem(value: 'positive', child: Text('Positive')),
              DropdownMenuItem(value: 'negative', child: Text('Negative')),
              DropdownMenuItem(value: 'unknown', child: Text('Unknown')),
            ],
            onChanged: (value) => setState(() => _mrdStatus = value),
          ),
          const SizedBox(height: 12),
          _NullableBooleanField(
            label: '조혈모세포이식 여부',
            value: _stemCellTransplantReceived,
            onChanged: (value) {
              setState(() => _stemCellTransplantReceived = value);
            },
          ),
          const SizedBox(height: 12),
          _NullableBooleanField(
            label: '중심정맥관 유무',
            value: _centralVenousCatheterPresent,
            onChanged: (value) {
              setState(() => _centralVenousCatheterPresent = value);
            },
          ),
          const SizedBox(height: 12),
          _NullableBooleanField(
            fieldKey: const ValueKey('visit-neutropenia-status-input'),
            label: '항암치료 관련 호중구 감소 상태',
            value: _neutropeniaFromCancerTherapy,
            onChanged: (value) {
              setState(() => _neutropeniaFromCancerTherapy = value);
            },
          ),
          const SizedBox(height: 8),
          const Text(
            '명시적 상태가 없으면 최근 72시간 이내의 ANC를 검토 기준에 따라 '
            '판정에 사용할 수 있습니다. 단위가 불명확하거나 오래된 값은 적용하지 않습니다.',
          ),
          const SizedBox(height: 24),
          Text('검사 및 일정', style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 12),
          _DateField(
            controller: _latestBloodTestDateController,
            label: '최근 혈액검사일',
          ),
          const SizedBox(height: 12),
          _MeasurementFields(
            label: '절대호중구수(ANC)',
            helperText: '감염 위험을 살피는 데 참고하는 혈액검사 수치입니다.',
            valueKey: const ValueKey('visit-anc-value-input'),
            unitKey: const ValueKey('visit-anc-unit-input'),
            valueController: _ancValueController,
            unitController: _ancUnitController,
          ),
          const SizedBox(height: 12),
          _NullableBooleanField(
            label: '48시간 이내 ANC 500/µL 미만 감소 예상',
            value: _ancExpectedBelow500Within48h,
            onChanged: (value) {
              setState(() => _ancExpectedBelow500Within48h = value);
            },
          ),
          const SizedBox(height: 12),
          _MeasurementFields(
            label: '혈소판(Platelet)',
            helperText: '출혈 위험을 살피는 데 참고하는 혈액검사 수치입니다.',
            valueKey: const ValueKey('visit-platelet-value-input'),
            unitKey: const ValueKey('visit-platelet-unit-input'),
            valueController: _plateletValueController,
            unitController: _plateletUnitController,
          ),
          const SizedBox(height: 12),
          _DateField(
            controller: _latestChemotherapyDateController,
            label: '최근 항암치료일',
          ),
          const SizedBox(height: 12),
          _DateField(controller: _dischargeDateController, label: '퇴원일'),
          const SizedBox(height: 12),
          _DateField(
            controller: _nextOutpatientDateController,
            label: '다음 외래일',
          ),
          const SizedBox(height: 24),
        ],
      ),
    ),
  );
}

class _DateField extends StatelessWidget {
  const _DateField({
    required this.controller,
    required this.label,
    this.required = false,
  });

  final TextEditingController controller;
  final String label;
  final bool required;

  Future<void> _pickDate(BuildContext context) async {
    final initialDate = DateTime.tryParse(controller.text) ?? DateTime.now();
    final selected = await showDatePicker(
      context: context,
      initialDate: initialDate,
      firstDate: DateTime(2000),
      lastDate: DateTime(2100),
    );
    if (selected != null) controller.text = _date(selected);
  }

  @override
  Widget build(BuildContext context) => TextFormField(
    controller: controller,
    keyboardType: TextInputType.datetime,
    decoration: InputDecoration(
      labelText: label,
      hintText: 'YYYY-MM-DD',
      border: const OutlineInputBorder(),
      suffixIcon: IconButton(
        tooltip: '$label 선택',
        onPressed: () => _pickDate(context),
        icon: const Icon(Icons.calendar_month_outlined),
      ),
    ),
    validator: (value) => _validateDate(value, label, required: required),
  );
}

class _MeasurementFields extends StatelessWidget {
  const _MeasurementFields({
    required this.label,
    required this.valueKey,
    required this.unitKey,
    required this.valueController,
    required this.unitController,
    required this.helperText,
  });

  final String label;
  final Key valueKey;
  final Key unitKey;
  final TextEditingController valueController;
  final TextEditingController unitController;
  final String helperText;

  @override
  Widget build(BuildContext context) => Row(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Expanded(
        child: TextFormField(
          key: valueKey,
          controller: valueController,
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
          decoration: InputDecoration(
            labelText: '$label 값',
            helperText: helperText,
            helperMaxLines: 2,
            border: const OutlineInputBorder(),
          ),
          validator: (value) =>
              _validateMeasurement(value, unitController.text, label),
        ),
      ),
      const SizedBox(width: 12),
      Expanded(
        child: TextFormField(
          key: unitKey,
          controller: unitController,
          decoration: InputDecoration(
            labelText: '$label 단위',
            hintText: '10^9/L',
            border: const OutlineInputBorder(),
          ),
          validator: (unit) =>
              _validateMeasurement(valueController.text, unit, label),
        ),
      ),
    ],
  );
}

class _NullableBooleanField extends StatelessWidget {
  const _NullableBooleanField({
    this.fieldKey,
    required this.label,
    required this.value,
    required this.onChanged,
  });

  final Key? fieldKey;
  final String label;
  final bool? value;
  final ValueChanged<bool?> onChanged;

  @override
  Widget build(BuildContext context) => DropdownButtonFormField<bool?>(
    key: fieldKey,
    initialValue: value,
    decoration: InputDecoration(
      labelText: label,
      border: const OutlineInputBorder(),
    ),
    items: const [
      DropdownMenuItem<bool?>(value: null, child: Text('모름 / 미입력')),
      DropdownMenuItem<bool?>(value: true, child: Text('예')),
      DropdownMenuItem<bool?>(value: false, child: Text('아니요')),
    ],
    onChanged: onChanged,
  );
}

Map<String, Object?>? _measurement(Object? value) =>
    value is Map<String, Object?> ? value : null;

String _text(Object? value) => value == null ? '' : '$value';

String? _nullableText(Object? value) =>
    value is String && value.isNotEmpty ? value : null;

String? _required(String? value, String label) =>
    value == null || value.trim().isEmpty ? '$label을 입력해 주세요.' : null;

String? _validateAge(String? value) {
  if (value == null || value.trim().isEmpty) return null;
  final age = int.tryParse(value.trim());
  return age != null && age >= 0 && age <= 150
      ? null
      : '나이는 0~150 사이 정수로 입력해 주세요.';
}

String? _validateDate(String? value, String label, {required bool required}) {
  final text = value?.trim() ?? '';
  if (text.isEmpty) return required ? '$label을 선택해 주세요.' : null;
  if (!RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(text) ||
      DateTime.tryParse(text) == null) {
    return '$label은 YYYY-MM-DD 형식으로 입력해 주세요.';
  }
  return null;
}

String? _validateMeasurement(String? value, String? unit, String label) {
  final valueText = value?.trim() ?? '';
  final unitText = unit?.trim() ?? '';
  if (valueText.isEmpty && unitText.isEmpty) return null;
  if (valueText.isEmpty || unitText.isEmpty) return '$label 값과 단위를 함께 입력해 주세요.';
  final parsed = double.tryParse(valueText);
  if (parsed == null || !parsed.isFinite || parsed < 0) {
    return '$label 값은 0 이상의 숫자로 입력해 주세요.';
  }
  return null;
}

void _putText(Map<String, Object?> target, String key, String? value) {
  final normalized = value?.trim();
  if (normalized != null && normalized.isNotEmpty) target[key] = normalized;
}

void _putInt(Map<String, Object?> target, String key, String value) {
  final normalized = value.trim();
  if (normalized.isNotEmpty) target[key] = int.parse(normalized);
}

void _putBool(Map<String, Object?> target, String key, bool? value) {
  if (value != null) target[key] = value;
}

void _putMeasurement(
  Map<String, Object?> target,
  String key,
  String value,
  String unit,
) {
  final normalizedValue = value.trim();
  final normalizedUnit = unit.trim();
  if (normalizedValue.isEmpty || normalizedUnit.isEmpty) return;
  target[key] = <String, Object?>{
    'value': double.parse(normalizedValue),
    'unit': normalizedUnit,
  };
}

DateTime _parseDate(String value) =>
    DateTime.parse('${value.trim()}T00:00:00Z');

String _date(DateTime value) =>
    '${value.year.toString().padLeft(4, '0')}-'
    '${value.month.toString().padLeft(2, '0')}-'
    '${value.day.toString().padLeft(2, '0')}';
