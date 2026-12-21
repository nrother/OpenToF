import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:opentof_app/domain/changelog.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('the bundled project changelog has content for both tabs', () async {
    final log = Changelog.parse(await rootBundle.loadString('../Changelog.md'));
    expect(log.preamble, isNotEmpty);
    for (final part in ChangelogPart.values) {
      final releases = log.releasesFor(part);
      expect(releases.length, greaterThanOrEqualTo(3), reason: '$part');
      for (final r in releases) {
        expect(r.title, isNotEmpty);
        expect(
          r.sectionsFor(part).expand((s) => s.blocks),
          isNotEmpty,
          reason: '$part: "${r.title}" has no text',
        );
      }
    }
    // Sections named after one part are not mistaken for shared ones.
    final titles = [
      for (final r in log.releases)
        for (final s in r.sections)
          if (s.part == null) s.title,
    ];
    expect(titles.toSet(), {
      'Sensor ↔ app protocol (breaking)',
      'Known limitations',
    });
  });
}
