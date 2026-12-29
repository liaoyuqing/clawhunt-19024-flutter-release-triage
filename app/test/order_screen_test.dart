import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider_shopper/models/order.dart';
import 'package:provider_shopper/screens/order.dart';
import 'package:provider_shopper/services/order_repository.dart';

void main() {
  testWidgets('shows an order supplied by the repository', (tester) async {
    final repository = CachedOrderRepository(<String, Order>{
      'A-100': const Order(
        id: 'A-100',
        status: 'out-for-delivery',
        courier: 'demo-courier',
      ),
    });

    await tester.pumpWidget(MaterialApp(
      home: OrderScreen(orderId: 'A-100', source: repository),
    ));
    await tester.pumpAndSettle();

    expect(find.text('Order A-100'), findsWidgets);
    expect(find.text('Status: out-for-delivery'), findsOneWidget);
    expect(find.text('Courier: demo-courier'), findsOneWidget);
  });

  testWidgets('falls back to an offline order for unknown ids', (tester) async {
    final repository = CachedOrderRepository(<String, Order>{});

    await tester.pumpWidget(MaterialApp(
      home: OrderScreen(orderId: 'missing', source: repository),
    ));
    await tester.pumpAndSettle();

    expect(find.text('Status: offline'), findsOneWidget);
    expect(find.text('Courier: unassigned'), findsOneWidget);
  });
}
