# Vicious Biscuit database — Run instructions

This project uses SQLite and a Python command-line interface to manage menu items, customers, orders, and reward points. All records and reward rules are fictional classroom examples.

## 1. Requirements and setup

Install Python 3.10 or newer. SQLite support is included with Python; no third-party Python packages, database server, or pip installation is required.

Clone this repository, or download its ZIP from GitHub and extract it. Open the project folder in your IDE, then open its terminal. Run every command below from the folder containing `README.md`, `src`, `scripts`, and `data`.

```sh
git clone https://github.com/williamfaulk04-blip/4402DatabasesProject.git
cd 4402DatabasesProject
python3 --version
python3 src/main.py --help
```

On Windows, replace `python3` with `py -3` in every command. If your installation uses `python`, verify that it reports Python 3.10 or newer before using it instead.

## 2. Open and inspect the database

The populated database is included at `data/restaurant.db`. No initialization is needed after downloading the project.

```sh
python3 src/main.py menu
python3 src/main.py customers
python3 src/main.py employees
python3 src/main.py balance 1
```

These commands display menu items, registered customers, employees, and customer 1's reward balance. The initial database contains 12 customers, 4 employees, 8 menu items, 32 orders, 63 order items, and 27 rewards transactions. Customer 1 starts with 40 points.

You can also open `data/restaurant.db` with an IDE's SQLite database viewer. For direct SQL connections, execute `PRAGMA foreign_keys = ON;` to enable foreign-key enforcement. Table definitions and constraints are in `sql/schema.sql`.

## 3. Choose a database for practice

Commands that enroll customers, place orders, or change menu items save their changes immediately. To preserve the supplied query results, create a separate practice copy with a new filename:

```sh
python3 -c "import shutil; from pathlib import Path; p=Path('data/cli-practice.db'); assert not p.exists(), 'Choose a new filename; this copy already exists'; shutil.copy2('data/restaurant.db', p)"
python3 src/main.py --db data/cli-practice.db menu
```

Place `--db PATH` **before** the command name. Without `--db`, commands use `data/restaurant.db`. Continue using the same practice copy throughout the examples below.

## 4. Use the command-line interface

### Enroll a customer and check points

```sh
python3 src/main.py --db data/cli-practice.db enroll "Jamie Taylor"
python3 src/main.py --db data/cli-practice.db balance 13
```

Enrollment prints the new customer ID. On a fresh practice copy it is 13; if you have added customers already, use the ID actually printed in all subsequent commands. A new customer starts with zero points. Put names containing spaces in quotes.

### Place an order and earn points

```sh
python3 src/main.py --db data/cli-practice.db order --employee 1 --customer 13 --item 1:10
python3 src/main.py --db data/cli-practice.db balance 13
```

`--item ID:QUANTITY` selects a menu item and a positive whole-number quantity. This example buys ten $10 sandwiches for $100 and earns 100 points. The command prints the completed order ID and simulated amount paid. Repeat `--item` to include different products. Use `menu`, `customers`, and `employees` to find valid IDs.

For a guest purchase, omit the customer:

```sh
python3 src/main.py --db data/cli-practice.db order --employee 1 --item 3:2
```

Guest purchases earn no reward points. Orders complete immediately; this CLI does not process real payments or provide an order cancellation command.

### Redeem rewards

After the $100 member purchase above:

```sh
python3 src/main.py --db data/cli-practice.db order --employee 1 --customer 13 --item 1:2 --item 6:1 --redeem
python3 src/main.py --db data/cli-practice.db balance 13
```

The $25 subtotal receives a $5 discount, so the customer pays $20 and finishes with 20 points. Redemption requires at least 100 existing points and a subtotal of at least $5. Each redemption spends 100 points. Customers earn one point per whole dollar paid after discounts; points from the current purchase cannot fund that purchase's redemption.

Invalid orders display an error and are rolled back without saving a partial order.

### Add, update, and delete menu items

```sh
python3 src/main.py --db data/cli-practice.db menu-add "Honey Biscuit" "Side" 450
python3 src/main.py --db data/cli-practice.db menu-update 9 --price-cents 550 --available 0
python3 src/main.py --db data/cli-practice.db menu
python3 src/main.py --db data/cli-practice.db menu-delete 9
```

Use the item ID printed by `menu-add` (9 on a fresh copy). Prices are positive integer cents: 450 means $4.50. Availability is 1 for available and 0 for unavailable. `menu-update` accepts a price, availability, or both. Unavailable items remain visible in the menu listing but cannot be ordered.

Only items with no order history can be deleted. Retire a purchased item using `menu-update ID --available 0`. Historical order items retain their original purchase prices.

### Command help

```sh
python3 src/main.py --help
python3 src/main.py order --help
python3 src/main.py menu-update --help
```

## 5. Execute the five test queries

Run the following against the unchanged supplied database:

```sh
python3 src/main.py queries
```

The command executes every query in `sql/test_queries.sql` and prints labeled result tables:

1. Line items and totals for order 1.
2. Completed order counts and sales totals by date.
3. Units sold for each menu item.
4. Orders handled by each employee.
5. Reward balances for all registered customers.

Compare the output with `docs/sample-query-results.txt` and the report's sample outcomes. Prices and sales totals are in cents. Results will change if you modify the selected database. To query your practice data instead:

```sh
python3 src/main.py --db data/cli-practice.db queries
```

The SQL file can also be executed in a SQLite-compatible IDE query console connected to the database.

## 6. Run automated tests and the rewards demonstration

```sh
python3 -m unittest discover -s tests -v
python3 scripts/demo.py
```

The automated suite currently runs 12 tests and should finish with `OK`. It covers rewards, invalid orders, transaction rollback, historical prices, and the included local interface's data operations. Some tests start a temporary loopback HTTP server; allow local connections when running the full suite. Tests use temporary databases rather than modifying the supplied database.

To run just the five database/rewards tests:

```sh
python3 -m unittest discover -s tests -p test_rewards.py -v
```

The standalone demo uses an in-memory seeded database. It shows earning 120 points, redeeming 100 points on a $25 order, paying $20, finishing with 40 points, and rejecting a further redemption. It does not change `data/restaurant.db`.

## 7. Rebuild the sample database when needed

The synthetic data generator is `scripts/seed.py`. If the default database is missing, create it with:

```sh
python3 scripts/seed.py
```

To deliberately replace an existing default database with the original sample records:

```sh
python3 scripts/seed.py --reset
```

**The reset command deletes the current `data/restaurant.db` and its changes. Back it up first if needed.** It does not reset your separate practice copy.

## Troubleshooting

- **Python command not found:** use the appropriate interpreter command from section 1.
- **Cannot open `src/main.py`:** change to the extracted project root before running commands.
- **Database not found:** check the path after `--db`. The seed script creates only the default database; create a practice copy separately.
- **Missing or unavailable menu item:** run `menu` and choose an item whose availability is 1.
- **Not enough reward points:** check `balance CUSTOMER_ID`; redemption requires 100 existing points.
- **Item has order history:** mark it unavailable instead of deleting it.
- **Full test suite cannot start its local server:** run in a terminal that permits loopback connections, or run the database/rewards subset above to isolate the issue.
