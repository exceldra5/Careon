import 'package:careon_web/src/api/ablation_demo_api.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  test(
    'HTTP demo API converts a stalled request into a timeout error',
    () async {
      final client = MockClient((request) async {
        await Future<void>.delayed(const Duration(milliseconds: 50));
        return http.Response('{}', 200);
      });
      final api = HttpAblationDemoApi(
        baseUri: Uri.parse('http://127.0.0.1:8000'),
        client: client,
        requestTimeout: const Duration(milliseconds: 10),
      );

      await expectLater(
        api.createSyntheticSession(),
        throwsA(
          isA<AblationDemoApiException>().having(
            (error) => error.code,
            'code',
            'request_timeout',
          ),
        ),
      );
    },
  );
}
