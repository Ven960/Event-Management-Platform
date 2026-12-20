# Eventra – Modern Event Management Platform

Eventra is a Flask-based event management and registration platform.

## Features

### Customer
- Account registration and login.
- Browse published events.
- View event details.
- Register for free events.
- Receive digital ticket codes.
- View personal registrations and tickets.

### Administrator
- Administrator dashboard and statistics.
- Create and edit events.
- Publish events or save drafts.
- View and search customer registrations.

## Security
- Password hashing.
- Flask-Login authentication.
- Role-based access control.
- CSRF protection using Flask-WTF.
- Environment-based secret key.
- Secure POST logout.

## Technologies
- Python
- Flask
- Flask-SQLAlchemy
- SQLite
- Flask-Login
- Flask-WTF
- HTML5, CSS3 and JavaScript
- Jinja2

## Installation

1. Clone the repository.
2. Create a virtual environment:

   `python -m venv venv`

3. Activate it:

   `.\venv\Scripts\Activate.ps1`

4. Install dependencies:

   `pip install -r requirements.txt`

5. Create a `.env` file containing a secure `SECRET_KEY`.

6. Start the application:

   `python main.py`

7. Visit `http://127.0.0.1:5000`.

## Database Models
- User
- Event
- Registration

## Project Status

Free event registration is implemented. Paid event registration and payment integration remain future enhancements.

Developed as a web-based event management project.
