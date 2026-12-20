from datetime import datetime
from functools import wraps
import secrets

import os

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from dotenv import load_dotenv
from flask_wtf.csrf import CSRFProtect

from models import db, User, Event, Registration

load_dotenv()

# Initialize Flask
app = Flask(__name__)

# Application configuration
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

# Enable CSRF protection
csrf = CSRFProtect(app)

# Database configuration
database_url = os.getenv("DATABASE_URL", "sqlite:///eventra.db")

if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
elif database_url.startswith("postgresql://"):
    database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Initialize database
db.init_app(app)

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message_category = "info"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# Administrator access protection
def admin_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("login"))

        if current_user.role != "admin":
            flash("You do not have permission to access that page.", "danger")
            return redirect(url_for("dashboard"))

        return view_function(*args, **kwargs)

    return wrapped_view



# Homepage
@app.route("/")
def home():
    return render_template("index.html")


# Events page
# Events page
# Events page
@app.route("/events")
def events():
    all_events = Event.query.filter_by(
        status="Published"
    ).order_by(Event.event_date.asc()).all()

    return render_template(
        "events.html",
        events=all_events
    )


# Event details
@app.route("/event-details/<int:event_id>")
def event_details(event_id):
    event = Event.query.get_or_404(event_id)

    return render_template(
        "event_details.html",
        event=event
    )


# Event Registration
@app.route(
    "/event-details/<int:event_id>/register",
    methods=["GET", "POST"]
)
@login_required
def register_for_event(event_id):

    event = Event.query.get_or_404(event_id)

    if request.method == "GET":
        return redirect(url_for("event_details", event_id=event.id))

    if event.status != "Published":
        flash("This event is currently unavailable.", "danger")
        return redirect(url_for("event_details", event_id=event.id))

    if event.event_date < datetime.utcnow():
        flash("Registration for this event has closed.", "danger")
        return redirect(url_for("event_details", event_id=event.id))

    existing_registration = Registration.query.filter_by(
        user_id=current_user.id,
        event_id=event.id
    ).first()

    if existing_registration:
        flash("You have already registered for this event.", "info")
        return redirect(url_for("dashboard"))

    if event.available_tickets <= 0:
        flash("Sorry, this event is fully booked.", "danger")
        return redirect(url_for("event_details", event_id=event.id))

    if event.ticket_price and event.ticket_price > 0:
        flash("Online payment for this event is not yet available.", "warning")
        return redirect(url_for("event_details", event_id=event.id))

    ticket_code = "EVT-" + secrets.token_hex(6).upper()

    registration = Registration(
        user_id=current_user.id,
        event_id=event.id,
        ticket_code=ticket_code,
        payment_status="Not Required",
        status="Confirmed"
    )

    try:
        event.available_tickets -= 1
        db.session.add(registration)
        db.session.commit()

        flash(
            f"Registration successful! Your ticket code is {ticket_code}",
            "success"
        )

        return redirect(url_for("dashboard"))

    except Exception:
        db.session.rollback()
        flash("Registration failed. Please try again.", "danger")
        return redirect(url_for("event_details", event_id=event.id))


# Login page
@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        if current_user.role == "admin":
            return redirect(url_for("admin_dashboard"))
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user)
            flash("Welcome back!", "success")

            next_page = request.args.get("next")
            if next_page and next_page.startswith("/") and not next_page.startswith("//"):
                return redirect(next_page)

            if user.role == "admin":
                return redirect(url_for("admin_dashboard"))

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")


# Registration page
@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not full_name or not email or not password:
            flash("Please fill in all required fields.", "danger")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return redirect(url_for("register"))

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("An account with this email already exists.", "danger")
            return redirect(url_for("register"))

        user = User(full_name=full_name, email=email)
        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash("Your account has been created successfully!", "success")
        return redirect(url_for("dashboard"))

    return render_template("register.html")


# Logout
@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out successfully.", "success")
    return redirect(url_for("home"))



# My Registrations
@app.route("/my-registrations")
@login_required
def my_registrations():
    registrations = Registration.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Registration.registration_date.desc()
    ).all()

    return render_template(
        "my_registrations.html",
        registrations=registrations
    )


# Digital Ticket
@app.route("/ticket/<int:registration_id>")
@login_required
def digital_ticket(registration_id):
    registration = Registration.query.filter_by(
        id=registration_id,
        user_id=current_user.id
    ).first_or_404()

    return render_template(
        "digital_ticket.html",
        registration=registration
    )


# Create Event
@app.route("/admin/events/new", methods=["GET", "POST"])
@login_required
@admin_required
def admin_create_event():

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip()
        event_date_text = request.form.get("event_date", "").strip()
        venue = request.form.get("venue", "").strip()
        image = request.form.get("image", "").strip()

        try:
            ticket_price = float(request.form.get("ticket_price", "0"))
            available_tickets = int(request.form.get("available_tickets", "100"))

            event_date = datetime.strptime(
                event_date_text,
                "%Y-%m-%dT%H:%M"
            )

            status = request.form.get("status", "Draft")

            if status not in ["Published", "Draft"]:
                raise ValueError("Invalid event status.")

            if not all([title, description, category, event_date_text, venue]):
                raise ValueError("Please complete all required fields.")

            if ticket_price < 0 or available_tickets < 0:
                raise ValueError("Price and ticket quantity cannot be negative.")

            new_event = Event(
                title=title,
                description=description,
                category=category,
                event_date=event_date,
                venue=venue,
                ticket_price=ticket_price,
                available_tickets=available_tickets,
                image=image or None,
                status=status
            )

            db.session.add(new_event)
            db.session.commit()

            flash("Event created successfully!", "success")
            return redirect(url_for("admin_events"))

        except ValueError as error:
            flash(str(error), "danger")

        except Exception:
            db.session.rollback()
            flash("Unable to create event. Please try again.", "danger")

    return render_template("admin_event_form.html", event=None)




# Edit Event
@app.route("/admin/events/<int:event_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def admin_edit_event(event_id):
    event = Event.query.get_or_404(event_id)

    if request.method == "POST":
        try:
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()
            category = request.form.get("category", "").strip()
            event_date_text = request.form.get("event_date", "").strip()
            venue = request.form.get("venue", "").strip()
            image = request.form.get("image", "").strip()

            ticket_price = float(request.form.get("ticket_price", "0"))
            available_tickets = int(request.form.get("available_tickets", "100"))
            status = request.form.get("status", "Draft")

            if not all([title, description, category, event_date_text, venue]):
                raise ValueError("Please complete all required fields.")

            if ticket_price < 0 or available_tickets < 0:
                raise ValueError("Price and ticket quantity cannot be negative.")

            if status not in ["Published", "Draft"]:
                raise ValueError("Invalid event status.")

            event.event_date = datetime.strptime(
                event_date_text,
                "%Y-%m-%dT%H:%M"
            )

            event.title = title
            event.description = description
            event.category = category
            event.venue = venue
            event.ticket_price = ticket_price
            event.available_tickets = available_tickets
            event.image = image or None
            event.status = status

            db.session.commit()

            flash("Event updated successfully!", "success")
            return redirect(url_for("admin_events"))

        except ValueError as error:
            flash(str(error), "danger")

        except Exception:
            db.session.rollback()
            flash("Unable to update event. Please try again.", "danger")

    return render_template("admin_event_form.html", event=event)


# Admin Event Management
@app.route("/admin/events")
@login_required
@admin_required
def admin_events():
    all_events = Event.query.order_by(
        Event.event_date.desc()
    ).all()

    return render_template(
        "admin_events.html",
        events=all_events
    )




# Admin Registrations Management
@app.route("/admin/registrations")
@login_required
@admin_required
def admin_registrations():
    search_query = request.args.get("q", "").strip()

    query = Registration.query.join(User).join(Event).order_by(
        Registration.registration_date.desc()
    )

    if search_query:
        search_pattern = f"%{search_query}%"

        query = query.filter(
            (User.full_name.ilike(search_pattern)) |
            (User.email.ilike(search_pattern)) |
            (Event.title.ilike(search_pattern)) |
            (Registration.ticket_code.ilike(search_pattern))
        )

    registrations = query.all()

    return render_template(
        "admin_registrations.html",
        registrations=registrations,
        search_query=search_query
    )


# Administrator Dashboard
@app.route("/admin/dashboard")
@login_required
@admin_required
def admin_dashboard():
    total_events = Event.query.count()

    published_events = Event.query.filter_by(
        status="Published"
    ).count()

    total_registrations = Registration.query.count()

    confirmed_registrations = Registration.query.filter_by(
        status="Confirmed"
    ).count()

    total_users = User.query.filter_by(role="customer").count()

    recent_registrations = Registration.query.order_by(
        Registration.registration_date.desc()
    ).limit(8).all()

    return render_template(
        "admin_dashboard.html",
        total_events=total_events,
        published_events=published_events,
        total_registrations=total_registrations,
        confirmed_registrations=confirmed_registrations,
        total_users=total_users,
        recent_registrations=recent_registrations
    )

# Dashboard
@app.route("/dashboard")
@login_required
def dashboard():
    now = datetime.utcnow()

    total_events = Event.query.filter_by(status="Published").count()

    upcoming_events = Event.query.filter(
        Event.event_date >= now,
        Event.status == "Published"
    ).order_by(Event.event_date.asc()).limit(5).all()

    my_registrations = Registration.query.filter_by(
        user_id=current_user.id
    ).order_by(Registration.registration_date.desc()).all()

    total_registrations = len(my_registrations)

    recent_registrations = my_registrations[:5]

    return render_template(
        "dashboard.html",
        total_events=total_events,
        upcoming_events=upcoming_events,
        total_registrations=total_registrations,
        recent_registrations=recent_registrations
    )


# Initialize database tables
with app.app_context():
    db.create_all()
    print("Eventra database initialized successfully!")


# Run application
if __name__ == "__main__":
    app.run(debug=True)







