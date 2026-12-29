import 'package:flutter_test/flutter_test.dart';
import 'package:provider_shopper/config/app_config.dart';

void main() {
  group('AppConfig', () {
    test('recognises the staging host', () {
      expect(
        AppConfig.looksLikeStaging('https://staging-api.shopper.example'),
        isTrue,
      );
    });

    test('does not treat the production host as staging', () {
      expect(
        AppConfig.looksLikeStaging('https://api.shopper.example'),
        isFalse,
      );
    });

    test('labels a cleartext local endpoint', () {
      expect(
        AppConfig.environmentLabel('http://10.0.2.2:8080'),
        'local (cleartext)',
      );
    });

    test('labels an unconfigured build', () {
      expect(AppConfig.environmentLabel(''), 'unconfigured');
    });
  });
}
