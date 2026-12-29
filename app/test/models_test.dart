import 'package:flutter_test/flutter_test.dart';
import 'package:provider_shopper/models/cart.dart';
import 'package:provider_shopper/models/catalog.dart';

void main() {
  group('CatalogModel', () {
    test('wraps ids around the generated catalogue', () {
      final catalog = CatalogModel();
      expect(catalog.getById(0).name, CatalogModel.itemNames[0]);
      expect(
        catalog.getById(CatalogModel.itemNames.length).name,
        CatalogModel.itemNames[0],
      );
    });

    test('returns the position as id', () {
      final catalog = CatalogModel();
      final item = catalog.getByPosition(4);
      expect(item.id, 4);
      expect(item.name, CatalogModel.itemNames[4]);
    });

    test('items with the same id are equal', () {
      final catalog = CatalogModel();
      expect(catalog.getById(3), catalog.getByPosition(3));
    });
  });

  group('CartModel', () {
    late CartModel cart;
    late CatalogModel catalog;

    setUp(() {
      catalog = CatalogModel();
      cart = CartModel()..catalog = catalog;
    });

    test('starts empty', () {
      expect(cart.items, isEmpty);
      expect(cart.totalPrice, 0);
    });

    test('adds items and sums their prices', () {
      cart.add(catalog.getById(0));
      cart.add(catalog.getById(1));
      expect(cart.items.length, 2);
      expect(cart.totalPrice, 84);
    });

    test('removes an item and keeps the total in sync', () {
      final first = catalog.getById(0);
      cart.add(first);
      cart.add(catalog.getById(1));
      cart.remove(first);
      expect(cart.items, [catalog.getById(1)]);
      expect(cart.totalPrice, 42);
    });

    test('notifies listeners on add and remove', () {
      var notifications = 0;
      cart.addListener(() => notifications++);
      final item = catalog.getById(2);
      cart.add(item);
      cart.remove(item);
      expect(notifications, 2);
    });
  });
}
