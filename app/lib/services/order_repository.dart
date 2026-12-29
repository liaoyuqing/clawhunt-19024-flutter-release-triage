import 'dart:convert';
import 'dart:io';

import 'package:provider_shopper/config/app_config.dart';
import 'package:provider_shopper/models/order.dart';

abstract class OrderSource {
  Future<Order> fetch(String id);
}

/// Talks to the dispatch backend over the base URL compiled into the app.
class HttpOrderRepository implements OrderSource {
  final String baseUrl;

  HttpOrderRepository({String? baseUrl})
      : baseUrl = baseUrl ?? AppConfig.apiBaseUrl;

  @override
  Future<Order> fetch(String id) async {
    if (baseUrl.isEmpty) {
      throw StateError('API_BASE_URL was not provided at build time');
    }
    final client = HttpClient()
      ..connectionTimeout = const Duration(seconds: 5);
    try {
      final request = await client.getUrl(Uri.parse('$baseUrl/orders/$id'));
      final response = await request.close();
      if (response.statusCode != 200) {
        throw HttpException(
          'order $id returned ${response.statusCode}',
          uri: Uri.parse('$baseUrl/orders/$id'),
        );
      }
      final body = await response.transform(utf8.decoder).join();
      return Order.fromJson(jsonDecode(body) as Map<String, dynamic>);
    } finally {
      client.close(force: true);
    }
  }
}

/// Offline fallback used by widget tests and when the device has no network.
class CachedOrderRepository implements OrderSource {
  final Map<String, Order> cache;

  CachedOrderRepository(this.cache);

  @override
  Future<Order> fetch(String id) async {
    return cache[id] ??
        Order(id: id, status: 'offline', courier: 'unassigned');
  }
}
