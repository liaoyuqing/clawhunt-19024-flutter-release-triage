/// A delivery order as returned by the dispatch backend.
class Order {
  final String id;
  final String status;
  final String courier;

  const Order({
    required this.id,
    required this.status,
    required this.courier,
  });

  factory Order.fromJson(Map<String, dynamic> json) {
    return Order(
      id: '${json['id'] ?? ''}',
      status: '${json['status'] ?? 'unknown'}',
      courier: '${json['courier'] ?? 'unassigned'}',
    );
  }

  @override
  bool operator ==(Object other) =>
      other is Order &&
      other.id == id &&
      other.status == status &&
      other.courier == courier;

  @override
  int get hashCode => Object.hash(id, status, courier);
}
