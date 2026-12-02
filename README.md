Vicious Biscuit Database Run Instructions
1. Setup
Install Python 3.10 or newer, download the GitHub repository, and open the project folder in your IDE.
python3 src/main.py --help


For Windows, use py -3 instead of python3 in the commands below.
2. View the database
The database is already populated, so you can run these commands right away.
python3 src/main.py menu
python3 src/main.py customers
python3 src/main.py employees
python3 src/main.py balance 1


3. Create a practice database
Make a copy of data/restaurant.db called cli-practice.db in the same folder so the original data stays unchanged.
4. Enroll a customer
Run the following command to register a new customer.
python3 src/main.py --db data/cli-practice.db enroll "Jamie Taylor"


5. Place an order
Use the employee ID, customer ID, and item ID with its quantity to place an order.
python3 src/main.py --db data/cli-practice.db order --employee 1 --customer 13 --item 1:10


6. Check reward points
Use the customer's ID to check their current points.
python3 src/main.py --db data/cli-practice.db balance 13


7. Redeem reward points
Customers can redeem 100 points for a $5 discount on their order.
python3 src/main.py --db data/cli-practice.db order --employee 1 --customer 13 --item 1:2 --item 6:1 --redeem


8. Manage menu items
Use the following commands to add, update, or delete a menu item, with prices entered in cents.
python3 src/main.py --db data/cli-practice.db menu-add "Honey Biscuit" "Side" 450
python3 src/main.py --db data/cli-practice.db menu-update 9 --price-cents 550 --available 0
python3 src/main.py --db data/cli-practice.db menu-delete 9


9. Manage inventory
The menu command shows the quantity in stock. Add or remove units with the menu item's ID.
python3 src/main.py --db data/cli-practice.db stock-add 1 10
python3 src/main.py --db data/cli-practice.db stock-remove 1 3

Use --stock 10 on menu-add to set an initial quantity. New items and items in older databases start at zero unless you enter stock. A completed order deducts the quantities purchased. If any item has too little stock, the whole order is rejected.

To try inventory in the browser, run python3 scripts/local_app.py and open http://127.0.0.1:8765. Expand a menu item under Manage menu to add or remove units. Browser changes last until you reset or close the demo.

10. Run the SQL queries
Run all five test queries to view the results from the original database.
python3 src/main.py queries


11. Run the tests and demo
Run the automated tests and rewards demonstration to check that everything works.
python3 -m unittest discover -s tests -v
python3 scripts/demo.py


12. Reset the database
If needed, run the following command to restore the original sample data (this removes any changes made to the original database).
python3 scripts/seed.py --reset
