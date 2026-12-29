import 'package:flutter_test/flutter_test.dart';
import 'package:provider_shopper/models/order.dart';

void main() {
  test('Order.fromJson parses a dispatch payload', () {
    final order = Order.fromJson(<String, dynamic>{
      'id': 'A-100',
      'status': 'out-for-delivery',
      'courier': 'demo-courier',
    });
    expect(
      order,
      const Order(
        id: 'A-100',
        status: 'out-for-delivery',
        courier: 'demo-courier',
      ),
    );
  });

  test('Order.fromJson supplies safe defaults', () {
    final order = Order.fromJson(<String, dynamic>{});
    expect(order.id, '');
    expect(order.status, 'unknown');
    expect(order.courier, 'unassigned');
  });
}
