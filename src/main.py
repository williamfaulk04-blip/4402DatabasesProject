import argparse
from collections import Counter
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / 'data/restaurant.db'


def connect(path=DEFAULT_DB):
    db = sqlite3.connect(path)
    db.execute('PRAGMA foreign_keys=ON')
    try:
        ensure_inventory(db)
    except sqlite3.Error:
        db.close()
        raise
    return db


def ensure_inventory(db):
    columns = db.execute('PRAGMA table_info(MenuItem)').fetchall()
    if not columns or any(column[1] == 'stock_quantity' for column in columns):
        return
    db.execute('BEGIN IMMEDIATE')
    with db:
        columns = db.execute('PRAGMA table_info(MenuItem)').fetchall()
        if not any(column[1] == 'stock_quantity' for column in columns):
            db.execute(
                """ALTER TABLE MenuItem ADD COLUMN stock_quantity INTEGER NOT NULL DEFAULT 0
                   CHECK(typeof(stock_quantity) = 'integer' AND stock_quantity >= 0)"""
            )


def adjust_stock(db, item, change):
    if type(change) is not int or change == 0:
        raise ValueError('Enter a positive quantity to add or remove.')
    with db:
        updated = db.execute(
            """UPDATE MenuItem SET stock_quantity = stock_quantity + ?
               WHERE menu_item_id = ? AND stock_quantity + ? >= 0""",
            (change, item, change),
        )
        row = db.execute(
            'SELECT stock_quantity FROM MenuItem WHERE menu_item_id = ?', (item,)
        ).fetchone()
        if row is None:
            raise ValueError('Menu item does not exist.')
        if not updated.rowcount:
            raise ValueError(f'Cannot remove {-change} units. Only {row[0]} in stock.')
    return row[0]


def balance(db, customer):
    if not db.execute('SELECT 1 FROM Customer WHERE customer_id=?', (customer,)).fetchone():
        raise ValueError('Customer does not exist')
    return db.execute(
        'SELECT COALESCE(SUM(points_change), 0) FROM RewardsTransaction WHERE customer_id = ?',
        (customer,),
    ).fetchone()[0]


def checkout(db, employee, customer, items, redeem=False, timestamp=None):
    quantities = Counter()
    for item, quantity in items:
        if type(quantity) is not int or quantity <= 0:
            raise ValueError('Quantities must be positive whole numbers')
        quantities[item] += quantity
    if not quantities:
        raise ValueError('An order needs at least one item')
    db.execute('BEGIN IMMEDIATE')
    with db:
        if not db.execute('SELECT 1 FROM Employee WHERE employee_id=?', (employee,)).fetchone():
            raise ValueError('Employee does not exist')
        points = balance(db, customer) if customer is not None else 0
        lines = []
        for item, quantity in quantities.items():
            row = db.execute(
                'SELECT name, price_cents, stock_quantity FROM MenuItem WHERE menu_item_id=? AND available=1',
                (item,),
            ).fetchone()
            if row is None:
                raise ValueError(f'Menu item {item} is missing or unavailable')
            name, price, stock = row
            if stock == 0:
                raise ValueError(f'{name} is out of stock.')
            if quantity > stock:
                raise ValueError(f'Only {stock} in stock for {name}. Requested {quantity}.')
            lines.append((item, quantity, price))
        subtotal = sum(qty * price for _, qty, price in lines)
        if redeem and (customer is None or points < 100 or subtotal < 500):
            raise ValueError('Redemption requires a member with 100 points and a subtotal of at least $5')
        discount = 500 if redeem else 0
        paid = subtotal - discount
        db.executemany(
            'UPDATE MenuItem SET stock_quantity = stock_quantity - ? WHERE menu_item_id = ?',
            [(quantity, item) for item, quantity, _ in lines],
        )
        order_id = db.execute(
            '''INSERT INTO CustomerOrder
               (customer_id, employee_id, created_at, subtotal_cents, discount_cents, paid_cents)
               VALUES (?, ?, COALESCE(?, CURRENT_TIMESTAMP), ?, ?, ?)''',
            (customer, employee, timestamp, subtotal, discount, paid),
        ).lastrowid
        db.executemany(
            'INSERT INTO OrderItem VALUES (?, ?, ?, ?)',
            [(order_id, *line) for line in lines],
        )
        if customer is not None:
            changes = [('redeem', -100 if redeem else 0), ('earn', paid // 100)]
            db.executemany(
                '''INSERT INTO RewardsTransaction
                   (customer_id, order_id, points_change, transaction_type, created_at)
                   VALUES (?, ?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP))''',
                [(customer, order_id, change, kind, timestamp) for kind, change in changes if change],
            )
    return order_id, paid


def print_rows(cursor):
    print(' | '.join(col[0] for col in cursor.description))
    for row in cursor:
        print(' | '.join(str(value) for value in row))


def queries(db):
    for i, statement in enumerate((ROOT/'sql/test_queries.sql').read_text().split(';')):
        if statement.strip():
            print(f'Query {i+1}')
            print_rows(db.execute(statement))
            print()


def order_item(value):
    try:
        item_id, quantity = map(int, value.split(':'))
    except ValueError:
        raise argparse.ArgumentTypeError('Use ID:QUANTITY with integers') from None
    return item_id, quantity


def main():
    parser = argparse.ArgumentParser(description='Manage the Vicious Biscuit menu, inventory, orders, and rewards.')
    parser.add_argument('--db', type=Path, default=DEFAULT_DB)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ['menu','customers','employees','queries']:
        sub.add_parser(name)
    sub.add_parser('enroll').add_argument('name')
    sub.add_parser('balance').add_argument('customer',type=int)
    add = sub.add_parser('menu-add')
    add.add_argument('name')
    add.add_argument('category')
    add.add_argument('price_cents', type=int)
    add.add_argument('--stock', type=int, default=0, help='Starting quantity on hand')
    update = sub.add_parser('menu-update')
    update.add_argument('item', type=int)
    update.add_argument('--price-cents', type=int)
    update.add_argument('--available',type=int,choices=[0,1])
    sub.add_parser('menu-delete').add_argument('item',type=int)
    for command in ('stock-add', 'stock-remove'):
        stock = sub.add_parser(command, help='Adjust the quantity on hand for a menu item')
        stock.add_argument('item', type=int)
        stock.add_argument('quantity', type=int)
    order = sub.add_parser('order')
    order.add_argument('--employee',type=int,required=True)
    order.add_argument('--customer',type=int)
    order.add_argument(
        '--item', type=order_item, action='append', required=True,
        help='ID:QUANTITY (repeat for more items)',
    )
    order.add_argument('--redeem',action='store_true')
    args = parser.parse_args()
    if not args.db.is_file():
        parser.error('Database not found. Run python3 scripts/seed.py first.')
    db = None
    try:
        db = connect(args.db)
        with db:
            if args.command in ['menu','customers','employees']:
                table = {'menu':'MenuItem','customers':'Customer','employees':'Employee'}[args.command]
                print_rows(db.execute(f'SELECT * FROM {table} ORDER BY 1'))
            elif args.command == 'enroll':
                result = db.execute('INSERT INTO Customer(name) VALUES(?)',(args.name,))
                print(f'Enrolled customer {result.lastrowid}')
            elif args.command == 'balance':
                print(f'{balance(db,args.customer)} points')
            elif args.command == 'menu-add':
                if args.stock < 0:
                    raise ValueError('Starting stock must be nonnegative.')
                result = db.execute(
                    'INSERT INTO MenuItem(name,category,price_cents,stock_quantity) VALUES(?,?,?,?)',
                    (args.name, args.category, args.price_cents, args.stock),
                )
                print(f'Created menu item {result.lastrowid}')
            elif args.command == 'menu-update':
                if args.price_cents is None and args.available is None:
                    raise ValueError('Provide --price-cents or --available')
                result = db.execute(
                    '''UPDATE MenuItem
                       SET price_cents = COALESCE(?, price_cents),
                           available = COALESCE(?, available)
                       WHERE menu_item_id = ?''',
                    (args.price_cents, args.available, args.item),
                )
                if not result.rowcount:
                    raise ValueError('Menu item does not exist')
                print('Menu item updated')
            elif args.command == 'menu-delete':
                try:
                    result = db.execute('DELETE FROM MenuItem WHERE menu_item_id = ?', (args.item,))
                except sqlite3.IntegrityError:
                    raise ValueError('This item has order history. Set --available 0 to retire it.') from None
                if not result.rowcount:
                    raise ValueError('Menu item does not exist')
                print('Menu item deleted')
            elif args.command in ('stock-add', 'stock-remove'):
                if args.quantity <= 0:
                    raise ValueError('Quantity must be positive.')
                change = args.quantity if args.command == 'stock-add' else -args.quantity
                print(f'Menu item {args.item}: {adjust_stock(db, args.item, change)} in stock')
            elif args.command == 'queries':
                queries(db)
            elif args.command == 'order':
                order_id, paid = checkout(db, args.employee, args.customer, args.item, args.redeem)
                print(f'Order {order_id} completed. Paid ${paid // 100}.{paid % 100:02d}')
    except (ValueError, OverflowError, sqlite3.Error) as error:
        parser.exit(1, f'Error: {error}\n')
    finally:
        if db is not None:
            db.close()


if __name__ == '__main__':
    main()
