from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import get_db_connection, close_db_connection
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'your_secret_key_here_12345'  # Change this to any random string

# Home route - redirects to login
@app.route('/')
def home():
    return redirect(url_for('login'))

# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM admin WHERE username = %s AND password = %s", 
                         (username, password))
            admin = cursor.fetchone()
            close_db_connection(connection)
            
            if admin:
                session['logged_in'] = True
                session['username'] = username
                flash('Login successful!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid username or password!', 'error')
        else:
            flash('Database connection error!', 'error')
    
    return render_template('login.html')

# Logout route
@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out!', 'info')
    return redirect(url_for('login'))

# Dashboard route
@app.route('/dashboard')
def dashboard():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        
        # Get statistics
        cursor.execute("SELECT COUNT(*) as total FROM books")
        total_books = cursor.fetchone()['total']
        
        cursor.execute("SELECT SUM(available) as available FROM books")
        available_books = cursor.fetchone()['available'] or 0
        
        cursor.execute("SELECT COUNT(*) as total FROM members")
        total_members = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as issued FROM issued_books WHERE status = 'issued'")
        issued_books = cursor.fetchone()['issued']
        
        close_db_connection(connection)
        
        return render_template('dashboard.html', 
                             total_books=total_books,
                             available_books=available_books,
                             total_members=total_members,
                             issued_books=issued_books)
    
    return render_template('dashboard.html')

# Books route - View all books
@app.route('/books')
def books():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    connection = get_db_connection()
    books_list = []
    
    if connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM books ORDER BY book_id DESC")
        books_list = cursor.fetchall()
        close_db_connection(connection)
    
    return render_template('books.html', books=books_list)

# Add book route
@app.route('/add_book', methods=['POST'])
def add_book():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    title = request.form['title']
    author = request.form['author']
    isbn = request.form['isbn']
    category = request.form['category']
    quantity = request.form['quantity']
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor()
        try:
            cursor.execute("""
                INSERT INTO books (title, author, isbn, category, quantity, available) 
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (title, author, isbn, category, quantity, quantity))
            connection.commit()
            flash('Book added successfully!', 'success')
        except Exception as e:
            flash(f'Error adding book: {str(e)}', 'error')
        finally:
            close_db_connection(connection)
    
    return redirect(url_for('books'))

# Delete book route
@app.route('/delete_book/<int:book_id>')
def delete_book(book_id):
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor()
        try:
            cursor.execute("DELETE FROM books WHERE book_id = %s", (book_id,))
            connection.commit()
            flash('Book deleted successfully!', 'success')
        except Exception as e:
            flash(f'Error deleting book: {str(e)}', 'error')
        finally:
            close_db_connection(connection)
    
    return redirect(url_for('books'))

# Members route - View all members
@app.route('/members')
def members():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    connection = get_db_connection()
    members_list = []
    
    if connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM members ORDER BY member_id DESC")
        members_list = cursor.fetchall()
        close_db_connection(connection)
    
    return render_template('members.html', members=members_list)

# Add member route
@app.route('/add_member', methods=['POST'])
def add_member():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    name = request.form['name']
    email = request.form['email']
    phone = request.form['phone']
    address = request.form['address']
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor()
        try:
            cursor.execute("""
                INSERT INTO members (name, email, phone, address) 
                VALUES (%s, %s, %s, %s)
            """, (name, email, phone, address))
            connection.commit()
            flash('Member added successfully!', 'success')
        except Exception as e:
            flash(f'Error adding member: {str(e)}', 'error')
        finally:
            close_db_connection(connection)
    
    return redirect(url_for('members'))

# Delete member route
@app.route('/delete_member/<int:member_id>')
def delete_member(member_id):
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor()
        try:
            cursor.execute("DELETE FROM members WHERE member_id = %s", (member_id,))
            connection.commit()
            flash('Member deleted successfully!', 'success')
        except Exception as e:
            flash(f'Error deleting member: {str(e)}', 'error')
        finally:
            close_db_connection(connection)
    
    return redirect(url_for('members'))

# Issue book page
@app.route('/issue_book')
def issue_book():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    connection = get_db_connection()
    books_list = []
    members_list = []
    issued_books_list = []
    
    if connection:
        cursor = connection.cursor(dictionary=True)
        
        # Get available books
        cursor.execute("SELECT * FROM books WHERE available > 0")
        books_list = cursor.fetchall()
        
        # Get all members
        cursor.execute("SELECT * FROM members")
        members_list = cursor.fetchall()
        
        # Get issued books
        cursor.execute("""
            SELECT ib.*, b.title, b.author, m.name as member_name 
            FROM issued_books ib
            JOIN books b ON ib.book_id = b.book_id
            JOIN members m ON ib.member_id = m.member_id
            WHERE ib.status = 'issued'
            ORDER BY ib.issue_date DESC
        """)
        issued_books_list = cursor.fetchall()
        
        close_db_connection(connection)
    
    return render_template('issue_book.html', 
                         books=books_list, 
                         members=members_list,
                         issued_books=issued_books_list)

# Issue book action
@app.route('/issue_book_action', methods=['POST'])
def issue_book_action():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    book_id = request.form['book_id']
    member_id = request.form['member_id']
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor()
        try:
            # Insert issue record
            cursor.execute("""
                INSERT INTO issued_books (book_id, member_id) 
                VALUES (%s, %s)
            """, (book_id, member_id))
            
            # Update book availability
            cursor.execute("""
                UPDATE books SET available = available - 1 
                WHERE book_id = %s
            """, (book_id,))
            
            connection.commit()
            flash('Book issued successfully!', 'success')
        except Exception as e:
            flash(f'Error issuing book: {str(e)}', 'error')
        finally:
            close_db_connection(connection)
    
    return redirect(url_for('issue_book'))

# Return book action
@app.route('/return_book/<int:issue_id>')
def return_book(issue_id):
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        try:
            # Get book_id from issued_books
            cursor.execute("SELECT book_id FROM issued_books WHERE issue_id = %s", (issue_id,))
            result = cursor.fetchone()
            
            if result:
                book_id = result['book_id']
                
                # Update issued_books status
                cursor.execute("""
                    UPDATE issued_books 
                    SET status = 'returned', return_date = CURDATE() 
                    WHERE issue_id = %s
                """, (issue_id,))
                
                # Update book availability
                cursor.execute("""
                    UPDATE books SET available = available + 1 
                    WHERE book_id = %s
                """, (book_id,))
                
                connection.commit()
                flash('Book returned successfully!', 'success')
        except Exception as e:
            flash(f'Error returning book: {str(e)}', 'error')
        finally:
            close_db_connection(connection)
    
    return redirect(url_for('issue_book'))

# Reports page
@app.route('/reports')
def reports():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    connection = get_db_connection()
    all_issued_books = []
    
    if connection:
        cursor = connection.cursor(dictionary=True)
        
        # Get all issued books history
        cursor.execute("""
            SELECT ib.*, b.title, b.author, m.name as member_name 
            FROM issued_books ib
            JOIN books b ON ib.book_id = b.book_id
            JOIN members m ON ib.member_id = m.member_id
            ORDER BY ib.issue_date DESC
        """)
        all_issued_books = cursor.fetchall()
        
        close_db_connection(connection)
    
    return render_template('reports.html', issued_books=all_issued_books)

# Run the application
if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)