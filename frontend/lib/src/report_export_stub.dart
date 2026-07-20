void downloadReportMarkdown({
  required String filename,
  required String markdown,
}) {
  throw UnsupportedError('Markdown download is available in the web build');
}

void printReport() {
  throw UnsupportedError('Browser printing is available in the web build');
}
