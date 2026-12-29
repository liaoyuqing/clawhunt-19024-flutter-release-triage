import 'dart:convert';

import 'package:flutter/services.dart';

/// Persists the courier session through the Android host. When the host
/// channel is not registered (widget tests, unsupported platforms) the calls
/// are treated as a no-op.
class SessionStore {
  static const MethodChannel _channel = MethodChannel('shopper/session');

  static Future<void> save(Map<String, dynamic> session) async {
    try {
      await _channel.invokeMethod<void>('save', <String, dynamic>{
        'json': jsonEncode(session),
      });
    } on MissingPluginException {
      // Host channel is unavailable; nothing to persist.
    } on PlatformException {
      // Persistence is best effort and must never block sign-in.
    }
  }

  static Future<Map<String, dynamic>?> load() async {
    try {
      final raw = await _channel.invokeMethod<String>('load');
      if (raw == null) return null;
      return jsonDecode(raw) as Map<String, dynamic>;
    } on MissingPluginException {
      return null;
    } on PlatformException {
      return null;
    }
  }
}
