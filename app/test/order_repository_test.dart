import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:provider_shopper/models/order.dart';
import 'package:provider_shopper/services/order_repository.dart';

void main() {
  test('fetches and decodes an order over HTTP', () async {
    final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    server.listen((request) async {
      if (request.uri.path == '/orders/A-100') {
        request.response.headers.contentType = ContentType.json;
        request.response.write(jsonEncode(<String, dynamic>{
          'id': 'A-100',
          'status': 'ready',
          'courier': 'demo-courier',
        }));
      } else {
        request.response.statusCode = HttpStatus.notFound;
      }
      await request.response.close();
    });

    final repository =
        HttpOrderRepository(baseUrl: 'http://127.0.0.1:${server.port}');
    final order = await repository.fetch('A-100');

    expect(
      order,
      const Order(
        id: 'A-100',
        status: 'ready',
        courier: 'demo-courier',
      ),
    );
    await server.close(force: true);
  });

  test('reports a non-200 response as an HttpException', () async {
    final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    server.listen((request) async {
      request.response.statusCode = HttpStatus.notFound;
      await request.response.close();
    });

    final repository =
        HttpOrderRepository(baseUrl: 'http://127.0.0.1:${server.port}');
    await expectLater(
      repository.fetch('missing'),
      throwsA(isA<HttpException>()),
    );
    await server.close(force: true);
  });

  test('refuses to run without a compiled base URL', () async {
    final repository = HttpOrderRepository(baseUrl: '');
    await expectLater(
      repository.fetch('A-100'),
      throwsA(isA<StateError>()),
    );
  });
}
