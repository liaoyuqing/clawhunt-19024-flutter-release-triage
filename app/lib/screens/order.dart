import 'package:flutter/material.dart';
import 'package:provider_shopper/config/app_config.dart';
import 'package:provider_shopper/models/order.dart';
import 'package:provider_shopper/services/order_repository.dart';

/// Order status screen. Reached from the catalogue or from the
/// https://shopper.example/orders/<id> app link.
class OrderScreen extends StatefulWidget {
  final String orderId;
  final OrderSource? source;

  const OrderScreen({super.key, required this.orderId, this.source});

  @override
  State<OrderScreen> createState() => _OrderScreenState();
}

class _OrderScreenState extends State<OrderScreen> {
  late Future<Order> _order;

  @override
  void initState() {
    super.initState();
    _order = (widget.source ?? HttpOrderRepository()).fetch(widget.orderId);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Order ${widget.orderId}'),
      ),
      body: FutureBuilder<Order>(
        future: _order,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Text('Could not load this order'),
                    const SizedBox(height: 8),
                    Text(
                      AppConfig.environmentLabel(AppConfig.apiBaseUrl),
                      key: const Key('environment-label'),
                    ),
                  ],
                ),
              ),
            );
          }
          final order = snapshot.data!;
          return ListView(
            padding: const EdgeInsets.all(24),
            children: [
              Text('Order ${order.id}',
                  style: Theme.of(context).textTheme.headlineSmall),
              const SizedBox(height: 12),
              Text('Status: ${order.status}'),
              Text('Courier: ${order.courier}'),
              const SizedBox(height: 24),
              Text(
                'Environment: ${AppConfig.environmentLabel(AppConfig.apiBaseUrl)}',
                key: const Key('environment-label'),
              ),
            ],
          );
        },
      ),
    );
  }
}
