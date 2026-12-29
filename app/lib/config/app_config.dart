/// Build-time configuration injected with --dart-define.
///
/// The release pipeline must provide API_BASE_URL for every artifact. The
/// value is compiled into the AOT snapshot, so an artifact built for the
/// wrong environment cannot be corrected at runtime.
class AppConfig {
  static const String apiBaseUrl = String.fromEnvironment('API_BASE_URL');

  static bool get hasApiBaseUrl => apiBaseUrl.isNotEmpty;

  static bool looksLikeStaging(String url) => url.contains('staging');

  static String environmentLabel(String url) {
    if (url.isEmpty) return 'unconfigured';
    if (url.startsWith('http://')) return 'local (cleartext)';
    return looksLikeStaging(url) ? 'staging' : 'production';
  }
}
