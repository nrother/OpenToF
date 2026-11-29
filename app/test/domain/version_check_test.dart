import 'package:flutter_test/flutter_test.dart';
import 'package:opentof_app/domain/version_check.dart';

void main() {
  test('majorMinor reads multi-digit MAJOR.MINOR from any version string', () {
    expect(majorMinor('0.4.0'), (0, 4));
    expect(majorMinor('12.34.5 (7)'), (12, 34));
    expect(majorMinor('v0.4.1-dev'), (0, 4));
    expect(majorMinor('dev'), isNull);
    expect(majorMinor(null), isNull);
  });

  test('versionsCompatible compares MAJOR.MINOR only', () {
    expect(versionsCompatible('0.4.0', '0.4.3'), isTrue);
    expect(versionsCompatible('0.4.0', '0.5.0'), isFalse);
    expect(versionsCompatible('1.4.0', '0.4.0'), isFalse);
  });

  test('an unknown version on either side is compatible', () {
    expect(versionsCompatible(null, '0.5.0'), isTrue);
    expect(versionsCompatible('0.4.0', null), isTrue);
    expect(versionsCompatible('dev', '0.5.0'), isTrue);
    expect(versionsCompatible('0.4.0', 'dev'), isTrue);
    expect(versionsCompatible(null, null), isTrue);
  });
}
