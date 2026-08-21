import sqlite3
from datetime import datetime, timedelta

conn = sqlite3.connect('library.db')
cursor = conn.cursor()


def get_int_input(prompt):
    while True:
        value = input(prompt).strip()
        if value.isdigit():
            return int(value)
        print("Please enter a valid number.")

def find_item():
    title = input("Enter title or part of title: ")
    cursor.execute("SELECT * FROM Library_Items WHERE Title LIKE ?", ('%' + title + '%',))
    items = cursor.fetchall()
    if items:
        for item in items:
            print(item)
    else:
        print("No items found.")

def add_item():
    title = input("Enter item title").strip()
    item_type = input ("Enter item type (e.g. Book, DVD, Magazine): ").strip()
    if not title or not item_type:
        print("Title and type are required - item not added.")
        return
    genre = input("Enter genre (optional, press enter to skip): ").strip() or None
    pub_date = input ("Enter publication date YYYY-MM-DD (optional): ").strip() or None

    cursor.execute(
        """INSERT INTO Library_Items (Title, Type, Genre, Availability, Publication_Date)
        VALUES (?, ?, ?, 'Available', ?)""",
        (title, item_type, genre, pub_date),
    )

    conn.commit()
    print (f"Item '{title}' added successfully with ItemID {cursor.lastrowid}.")

def add_member():
    name = input("Enter member name: ").strip()
    contact = input("Enter contact info: ").strip()
    membership_type = input("Enter membership type (e.g. Standard, Premium): ").strip()

    if not name or not contact or not membership_type:
        print("All fields are required - member not registered.")
        return

    cursor.execute(
        "INSERT INTO Member (Name, Contact, MembershipType) VALUES (?, ?, ?)",
        (name, contact, membership_type),
    )
    conn.commit()
    print(f"Member '{name}' registered successfully with MemberID {cursor.lastrowid}.")


def get_unpaid_fine_total (member_id):
    cursor.execute(
         """SELECT COALESCE(SUM(f.Amount), 0)
           FROM Fine f
           JOIN Transactions t ON f.TransactionID = t.TransactionID
           WHERE t.MemberID = ? AND f.Status = 'Unpaid'""",
        (member_id,),
    )
    return cursor.fetchone()[0]

def borrow_item():
    item_id = get_int_input("Enter ItemID to borrow: ")
    member_id = get_int_input("Enter your MemberID: ")

    cursor.execute("SELECT MemberID FROM Member WHERE MemberID = ?", (member_id,))
    if not cursor.fetchone():
        print("No member found with that MemberID: ")
        return

    unpaid = get_unpaid_fine_total(member_id)
    if unpaid >= 5.00:
        print(f"Borrowing blocked - you have ${unpaid:.2f} in unpaid fines. Please pay before borrowing.")
        return

    cursor.execute("SELECT Availability FROM Library_Items WHERE ItemID = ?", (item_id,))
    row = cursor.fetchone()
    if row and row[0] == 'Available':
        borrow_date = datetime.now()
        due_date = borrow_date + timedelta(days=14)
        cursor.execute("""
            INSERT INTO Transactions (Borrow_Date, Return_Status, ItemID, MemberID)
            VALUES (?, 'Not Returned', ?, ?)
        """, (borrow_date.strftime('%Y-%m-%d'), item_id, member_id))
        cursor.execute("UPDATE Library_Items SET Availability = 'Borrowed' WHERE ItemID = ?", (item_id,))
        conn.commit()
        print(f"Item borrowed successfully. Due date is {due_date.strftime('%Y-%m-%d')}.")
    else:
        print("Item not available or does not exist.")

def return_item():
    transaction_id = input("Enter your TransactionID: ")
    cursor.execute("SELECT ItemID, Borrow_Date FROM Transactions WHERE TransactionID = ? AND Return_Status = 'Not Returned'", (transaction_id,))
    result = cursor.fetchone()

    if result:
        item_id, borrow_date = result
        borrow_date_obj = datetime.strptime(borrow_date, '%Y-%m-%d')
        today = datetime.now()
        overdue_days = (today - borrow_date_obj).days - 14

        if overdue_days > 0:
            fine_amount = overdue_days * 0.50
            cursor.execute("INSERT INTO Fine (Amount, Status, Issue_Date, TransactionID) VALUES (?, 'Unpaid', ?, ?)",
                           (fine_amount, today.strftime('%Y-%m-%d'), transaction_id))
            cursor.execute("INSERT INTO Late_Return (TransactionID) VALUES (?)", (transaction_id,))
            print(f"You returned the item late. A fine of ${fine_amount:.2f} has been issued.")
        cursor.execute("UPDATE Transactions SET Return_Status = 'Returned' WHERE TransactionID = ?", (transaction_id,))
        cursor.execute("UPDATE Library_Items SET Availability = 'Available' WHERE ItemID = ?", (item_id,))
        conn.commit()
        print("Item returned successfully.")
    else:
        print("Invalid TransactionID or item already returned.")

def pay_fine():
    fine_id = get_int_input("Enter FineID to mark as paid: ")
    cursor.execute("Select Status FROM Fine WHERE FineID = ?", (fine_id,))
    row = cursor.fetchone()
    if not row:
        print("No fine found with that FineID.")
        return
    if row[0] == 'Paid':
        print("This fine has already been paid.")
        return

    cursor.execute("UPDATE Fine SET Status = 'Paid' WHERE FineID = ?", (fine_id,))
    conn.commit()
    print("Fine marked as paid. Thank you!")

def donate_item():
    title = input("Enter title of the item you want to donate: ").strip()
    if not title:
        print("Title is required.")
        return
    arrival_date = datetime.now().strftime('%Y-%m-%d')
    cursor.execute("INSERT INTO Future_Acquisitions (Arrival_Date, Title) VALUES (?, ?)", (arrival_date, title))
    conn.commit()
    print("Thank you for your donation! It has been recorded for future acquisition.")

def find_event():
    name = input("Enter event name or part of name: ").strip()
    cursor.execute("SELECT * FROM Event WHERE Event_Name LIKE ?", ('%' + name + '%',))
    events = cursor.fetchall()
    if events:
        for event in events:
            print(event)
    else:
        print("No events found.")

def register_event():
    reg_num = get_int_input("Enter your Attendee Reg_Number: ")
    event_id = get_int_input("Enter EventID to register for: ")
    try:
        cursor.execute("INSERT INTO Register (Reg_Number, EventID) VALUES (?, ?)", (reg_num, event_id))
        conn.commit()
        print("Successfully registered for the event.")
    except sqlite3.IntegrityError:
        print("Registration failed. Ensure the attendee and event exist and you're not already registered.")

def volunteer():
    name = input("Enter your name: ").strip()
    role = input("Enter your volunteer role: ").strip()
    contact = input("Enter your contact info: ").strip()
    if not name or not role or not contact:
        print("All fields are required.")
        return
    hire_date = datetime.now().strftime('%Y-%m-%d')

    cursor.execute("INSERT INTO Personnel (Name, Role, Hire_Date, Contact) VALUES (?, ?, ?, ?)",
                   (name, role, hire_date, contact))
    conn.commit()
    print("Thanks for volunteering!")

def ask_help():
    cursor.execute("SELECT Name, Contact FROM Personnel WHERE Role LIKE '%Librarian%'")
    librarians = cursor.fetchall()
    if librarians:
        for lib in librarians:
            print(f"Librarian: {lib[0]}, Contact: {lib[1]}")
    else:
        print("No librarians available at the moment.")

def main():
    options = {
        '1': find_item,
        '2': borrow_item,
        '3': return_item,
        '4': donate_item,
        '5': find_event,
        '6': register_event,
        '7': volunteer,
        '8': ask_help,
        '9': add_member,
        '10': add_item,
        '11': pay_fine,
        '12': exit,
    }

    while True:
        print("""
Library System Menu:
1. Find an item
2. Borrow an item
3. Return an item
4. Donate an item
5. Find an event
6. Register for an event
7. Volunteer
8. Ask for help from librarian
9. Register as a new member
10. Add a new item to the catalog
11. Pay a fine
12. Exit
""")
        choice = input("Choose an option (1-12): ").strip()
        action = options.get(choice)
        if action:
            try:
                action()
            except Exception as e:
                print(f"Something went wrong: {e}")
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()
