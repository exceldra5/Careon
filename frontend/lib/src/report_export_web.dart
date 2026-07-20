import 'package:web/web.dart' as web;

void downloadReportMarkdown({
  required String filename,
  required String markdown,
}) {
  final anchor = web.HTMLAnchorElement()
    ..href = 'data:text/markdown;charset=utf-8,${Uri.encodeComponent(markdown)}'
    ..download = filename;
  anchor.click();
}

void printReport() => web.window.print();
