import 'package:careon_web/src/api/careon_api.dart';
import 'package:careon_web/src/app.dart';
import 'package:flutter/material.dart';

void main() {
  const apiBaseUrl = String.fromEnvironment(
    'CAREON_API_BASE_URL',
    defaultValue: 'http://127.0.0.1:8000',
  );
  runApp(CareonApp(api: HttpCareonApi(baseUri: Uri.parse(apiBaseUrl))));
}
