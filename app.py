import os
from io import BytesIO
from datetime import datetime, timedelta

from flask import (
    Flask,
    render_template,
    redirect,
    url_for,
    request,
    flash,
    make_response
)

from flask_sqlalchemy import SQLAlchemy

from flask_login import (
    LoginManager,   
    UserMixin,
    login_user,
    login_required,
    logout_user,
    current_user
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from werkzeug.utils import secure_filename

from reportlab.pdfgen import canvas


# =========================================================
# APP CONFIG
# =========================================================

app = Flask(__name__)

app.config['SECRET_KEY'] = 'secret-key'

app.config['SQLALCHEMY_DATABASE_URI'] = \
    'sqlite:///apartment_management.db'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

app.config['UPLOAD_FOLDER'] = 'static/uploads'

os.makedirs(
    app.config['UPLOAD_FOLDER'],
    exist_ok=True
)

db = SQLAlchemy(app)

login_manager = LoginManager(app)

login_manager.login_view = 'index'


# =========================================================
# MODELS
# =========================================================

class Resident(UserMixin, db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    username = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    bookings = db.relationship(
        'Booking',
        backref='resident',
        lazy=True
    )

    def get_id(self):
        return f"resident-{self.id}"


class Owner(UserMixin, db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    username = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    apartments = db.relationship(
        'Apartment',
        backref='owner',
        lazy=True
    )

    def get_id(self):
        return f"owner-{self.id}"


class Admin(UserMixin, db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    username = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    def get_id(self):
        return f"admin-{self.id}"


class Apartment(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    owner_id = db.Column(
        db.Integer,
        db.ForeignKey('owner.id'),
        nullable=False
    )

    apartment_name = db.Column(
        db.String(150),
        nullable=False
    )

    flat_number = db.Column(
        db.String(50),
        unique=True,
        nullable=False
    )

    location = db.Column(
        db.String(250),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=False
    )

    apartment_type = db.Column(
        db.String(100)
    )

    rent_per_month = db.Column(
        db.Integer,
        nullable=False
    )

    is_booked = db.Column(
        db.Boolean,
        default=False
    )

    image = db.Column(
        db.String(255)
    )

    bookings = db.relationship(
        'Booking',
        backref='apartment',
        lazy=True
    )


class Booking(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    resident_id = db.Column(
        db.Integer,
        db.ForeignKey('resident.id'),
        nullable=False
    )

    apartment_id = db.Column(
        db.Integer,
        db.ForeignKey('apartment.id'),
        nullable=False
    )

    amount_paid = db.Column(
        db.Integer,
        nullable=False
    )

    payment_date = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    next_payment_due = db.Column(
        db.DateTime
    )

    status = db.Column(
        db.String(50),
        default='Pending Approval'
    )

    id_proof_path = db.Column(
        db.String(255)
    )


# =========================================================
# LOGIN LOADER
# =========================================================

@login_manager.user_loader
def load_user(user_id):

    try:

        user_type, uid = user_id.split('-')

        if user_type == 'resident':
            return db.session.get(
                Resident,
                int(uid)
            )

        elif user_type == 'owner':
            return db.session.get(
                Owner,
                int(uid)
            )

        elif user_type == 'admin':
            return db.session.get(
                Admin,
                int(uid)
            )

    except:
        return None


# =========================================================
# HOME PAGE
# =========================================================

@app.route('/')
def index():
    return render_template('index.html')


# =========================================================
# RESIDENT SIGNUP
# =========================================================

@app.route(
    '/signup/resident',
    methods=['GET', 'POST']
)

def signup_resident():

    if request.method == 'POST':

        username = request.form.get(
            'username'
        )

        password = request.form.get(
            'password'
        )

        existing_user = Resident.query.filter_by(
            username=username
        ).first()

        if existing_user:

            flash(
                'Username already exists',
                'danger'
            )

            return redirect(
                url_for('signup_resident')
            )

        hashed_password = generate_password_hash(
            password
        )

        new_user = Resident(
            username=username,
            password=hashed_password
        )

        db.session.add(new_user)

        db.session.commit()

        login_user(new_user)

        flash(
            'Registration successful',
            'success'
        )

        return redirect(
            url_for('resident_dashboard')
        )

    return render_template(
        'signup_resident.html'
    )


# =========================================================
# RESIDENT LOGIN
# =========================================================

@app.route(
    '/login/resident',
    methods=['GET', 'POST']
)

def login_resident():

    if request.method == 'POST':

        username = request.form.get(
            'username'
        )

        password = request.form.get(
            'password'
        )

        user = Resident.query.filter_by(
            username=username
        ).first()

        if user and check_password_hash(
            user.password,
            password
        ):

            login_user(user)

            flash(
                'Login successful',
                'success'
            )

            return redirect(
                url_for('resident_dashboard')
            )

        flash(
            'Invalid credentials',
            'danger'
        )

    return render_template(
        'login_resident.html'
    )


# =========================================================
# OWNER SIGNUP
# =========================================================

@app.route(
    '/signup/owner',
    methods=['GET', 'POST']
)

def signup_owner():

    if request.method == 'POST':

        username = request.form.get(
            'username'
        )

        password = request.form.get(
            'password'
        )

        existing_owner = Owner.query.filter_by(
            username=username
        ).first()

        if existing_owner:

            flash(
                'Username already exists',
                'danger'
            )

            return redirect(
                url_for('signup_owner')
            )

        hashed_password = generate_password_hash(
            password
        )

        owner = Owner(
            username=username,
            password=hashed_password
        )

        db.session.add(owner)

        db.session.commit()

        login_user(owner)

        flash(
            'Owner account created',
            'success'
        )

        return redirect(
            url_for('owner_dashboard')
        )

    return render_template(
        'signup_owner.html'
    )


# =========================================================
# OWNER LOGIN
# =========================================================

@app.route(
    '/login/owner',
    methods=['GET', 'POST']
)

def login_owner():

    if request.method == 'POST':

        username = request.form.get(
            'username'
        )

        password = request.form.get(
            'password'
        )

        owner = Owner.query.filter_by(
            username=username
        ).first()

        if owner and check_password_hash(
            owner.password,
            password
        ):

            login_user(owner)

            flash(
                'Login successful',
                'success'
            )

            return redirect(
                url_for('owner_dashboard')
            )

        flash(
            'Invalid credentials',
            'danger'
        )

    return render_template(
        'login_owner.html'
    )


# =========================================================
# ADMIN LOGIN
# =========================================================

@app.route(
    '/admin/login',
    methods=['GET', 'POST']
)

def admin_login():

    if request.method == 'POST':

        username = request.form.get(
            'username'
        )

        password = request.form.get(
            'password'
        )

        admin = Admin.query.filter_by(
            username=username
        ).first()

        if admin and check_password_hash(
            admin.password,
            password
        ):

            login_user(admin)

            flash(
                'Admin login successful',
                'success'
            )

            return redirect(
                url_for('admin_dashboard')
            )

        flash(
            'Invalid admin credentials',
            'danger'
        )

    return render_template(
        'admin_login.html'
    )


# =========================================================
# LOGOUT
# =========================================================

@app.route('/logout')
@login_required
def logout():

    logout_user()

    flash(
        'Logged out successfully',
        'success'
    )

    return redirect(
        url_for('index')
    )


# =========================================================
# RESIDENT DASHBOARD
# =========================================================

@app.route('/resident/dashboard')
@login_required
def resident_dashboard():

    if not current_user.get_id().startswith(
        'resident-'
    ):

        return redirect(
            url_for('index')
        )

    apartments = Apartment.query.filter_by(
        is_booked=False
    ).all()

    resident_id = int(
        current_user.get_id().split('-')[1]
    )

    my_bookings = Booking.query.filter_by(
        resident_id=resident_id
    ).all()

    return render_template(
        'resident_dashboard.html',
        apartments=apartments,
        my_bookings=my_bookings
    )


# =========================================================
# DASHBOARD HELPERS
# =========================================================


def get_apartment_data(apartments):

    apartment_data = []

    for apartment in apartments:

        active_bookings = [
            booking for booking in apartment.bookings
            if booking.status == 'Active'
        ]

        pending_bookings = [
            booking for booking in apartment.bookings
            if booking.status == 'Pending Approval'
        ]

        current_residents = ', '.join(
            booking.resident.username
            for booking in active_bookings
            if booking.resident
        ) or 'No resident'

        apartment_data.append(
            {
                'apartment': apartment,
                'occupancy_status': 'Occupied'
                if apartment.is_booked
                else 'Available',
                'current_residents': current_residents,
                'pending_requests': len(pending_bookings)
            }
        )

    return apartment_data


def get_owner_booking_or_redirect(booking_id, owner_id):

    booking = db.session.get(Booking, booking_id)

    if not booking:
        flash('Booking not found', 'danger')
        return None

    if booking.apartment.owner_id != owner_id:
        flash('You are not allowed to manage this booking', 'danger')
        return None

    return booking


# =========================================================
# OWNER DASHBOARD
# =========================================================

@app.route('/owner/dashboard')
@login_required
def owner_dashboard():

    if not current_user.get_id().startswith(
        'owner-'
    ):

        return redirect(
            url_for('index')
        )

    owner_id = int(
        current_user.get_id().split('-')[1]
    )

    apartments = Apartment.query.filter_by(
        owner_id=owner_id
    ).all()

    apartment_ids = [a.id for a in apartments]

    bookings = Booking.query.filter(
        Booking.apartment_id.in_(apartment_ids)
    ).all() if apartment_ids else []

    apartment_data = get_apartment_data(apartments)

    return render_template(
        'owner_dashboard.html',
        apartments=apartments,
        bookings=bookings,
        apartment_data=apartment_data
    )


# =========================================================
# ADMIN DASHBOARD
# =========================================================

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():

    if not current_user.get_id().startswith(
        'admin-'
    ):

        return redirect(
            url_for('admin_login')
        )

    residents = Resident.query.all()

    owners = Owner.query.all()

    apartments = Apartment.query.all()

    bookings = Booking.query.all()

    total_revenue = sum(
        b.amount_paid
        for b in bookings
        if b.status == 'Active'
    )

    apartment_data = get_apartment_data(apartments)

    return render_template(
        'admin_dashboard.html',
        residents=residents,
        owners=owners,
        apartments=apartments,
        bookings=bookings,
        total_revenue=total_revenue,
        apartment_data=apartment_data
    )


# =========================================================
# ADD APARTMENT
# =========================================================

@app.route(
    '/add_apartment',
    methods=['GET', 'POST']
)

@login_required
def add_apartment():

    if not current_user.get_id().startswith(
        'owner-'
    ):

        return redirect(
            url_for('index')
        )

    if request.method == 'POST':

        apartment_name = request.form.get(
            'apartment_name'
        )

        floor = request.form.get(
            'floor'
        )

        house_number = request.form.get(
            'house_number'
        )

        location = request.form.get(
            'location'
        )

        description = request.form.get(
            'description'
        )

        apartment_type = request.form.get(
            'apartment_type'
        )

        rent = int(
            request.form.get('rent')
        )

        try:
            floor_num = int(floor)
            house_num = int(house_number)
        except (TypeError, ValueError):
            flash(
                'Please select a valid floor and house number.',
                'danger'
            )
            return redirect(
                url_for('add_apartment')
            )

        if floor_num not in range(1, 5):
            flash(
                'Floor must be between 1 and 4.',
                'danger'
            )
            return redirect(
                url_for('add_apartment')
            )

        house_start = (floor_num - 1) * 2 + 1
        house_end = house_start + 1

        if house_num not in range(house_start, house_end + 1):
            flash(
                f'For floor {floor_num}, house number must be {house_start} or {house_end}.',
                'danger'
            )
            return redirect(
                url_for('add_apartment')
            )

        flat_number = f"{floor_num}{house_num:02d}"

        image = request.files.get('image')

        filename = None

        if image and image.filename != '':

            filename = secure_filename(
                image.filename
            )

            image.save(
                os.path.join(
                    app.config['UPLOAD_FOLDER'],
                    filename
                )
            )

        existing_flat = Apartment.query.filter_by(
            flat_number=flat_number
        ).first()

        if existing_flat:

            flash(
                'Flat number already exists',
                'danger'
            )

            return redirect(
                url_for('add_apartment')
            )

        owner_id = int(
            current_user.get_id().split('-')[1]
        )

        apartment = Apartment(
            owner_id=owner_id,
            apartment_name=apartment_name,
            flat_number=flat_number,
            location=location,
            description=description,
            apartment_type=apartment_type,
            rent_per_month=rent,
            is_booked=False,
            image=filename
        )

        db.session.add(apartment)

        db.session.commit()

        flash(
            'Apartment added successfully',
            'success'
        )

        return redirect(
            url_for('owner_dashboard')
        )

    return render_template(
        'add_apartment.html'
    )


# =========================================================
# BOOK APARTMENT
# =========================================================

@app.route('/book/<int:apartment_id>')
@login_required
def book_apartment(apartment_id):

    apartment = db.session.get(
        Apartment,
        apartment_id
    )

    if not apartment:

        flash(
            'Apartment not found',
            'danger'
        )

        return redirect(
            url_for('resident_dashboard')
        )

    return render_template(
        'payment.html',
        apartment=apartment
    )


# =========================================================
# PROCESS PAYMENT
# =========================================================

@app.route(
    '/process_payment/<int:apartment_id>',
    methods=['POST']
)

@login_required
def process_payment(apartment_id):

    if not current_user.get_id().startswith(
        'resident-'
    ):

        flash(
            'Only residents can book',
            'danger'
        )

        return redirect(
            url_for('index')
        )

    apartment = db.session.get(
        Apartment,
        apartment_id
    )

    if apartment.is_booked:

        flash(
            'Apartment already booked',
            'danger'
        )

        return redirect(
            url_for('resident_dashboard')
        )

    resident_id = int(
        current_user.get_id().split('-')[1]
    )

    existing_booking = Booking.query.filter(
        Booking.resident_id == resident_id,
        Booking.status.in_([
            'Pending Approval',
            'Active'
        ])
    ).first()

    if existing_booking:

        flash(
            'You can only book one apartment',
            'danger'
        )

        return redirect(
            url_for('resident_dashboard')
        )

    id_proof = request.files.get(
        'id_proof'
    )

    filename = None

    if id_proof and id_proof.filename != '':

        filename = secure_filename(
            id_proof.filename
        )

        id_proof.save(
            os.path.join(
                app.config['UPLOAD_FOLDER'],
                filename
            )
        )

    apartment.is_booked = True

    booking = Booking(
        resident_id=resident_id,
        apartment_id=apartment.id,
        amount_paid=apartment.rent_per_month,
        next_payment_due=datetime.utcnow()
        + timedelta(days=30),
        status='Pending Approval',
        id_proof_path=filename
    )

    db.session.add(booking)

    db.session.commit()

    flash(
        'Apartment booked successfully',
        'success'
    )

    return redirect(
        url_for('resident_dashboard')
    )


# =========================================================
# APPROVE BOOKING
# =========================================================

@app.route(
    '/approve_booking/<int:booking_id>',
    methods=['POST']
)

@login_required
def approve_booking(booking_id):

    if not current_user.get_id().startswith('owner-'):

        flash(
            'Only owners can approve bookings',
            'danger'
        )

        return redirect(url_for('index'))

    owner_id = int(current_user.get_id().split('-')[1])

    booking = get_owner_booking_or_redirect(booking_id, owner_id)

    if not booking:
        return redirect(url_for('owner_dashboard'))

    if booking.status != 'Pending Approval':

        flash(
            'This booking is already processed',
            'warning'
        )

        return redirect(url_for('owner_dashboard'))

    booking.status = 'Active'
    booking.apartment.is_booked = True

    db.session.commit()

    flash(
        'Resident approved successfully',
        'success'
    )

    return redirect(
        url_for('owner_dashboard')
    )


# =========================================================
# REJECT BOOKING
# =========================================================

@app.route(
    '/reject_booking/<int:booking_id>',
    methods=['POST']
)

@login_required
def reject_booking(booking_id):

    if not current_user.get_id().startswith('owner-'):

        flash(
            'Only owners can reject bookings',
            'danger'
        )

        return redirect(url_for('index'))

    owner_id = int(current_user.get_id().split('-')[1])

    booking = get_owner_booking_or_redirect(booking_id, owner_id)

    if not booking:
        return redirect(url_for('owner_dashboard'))

    if booking.status != 'Pending Approval':

        flash(
            'This booking is already processed',
            'warning'
        )

        return redirect(url_for('owner_dashboard'))

    booking.status = 'Rejected'
    booking.apartment.is_booked = False

    db.session.commit()

    flash(
        'Booking rejected',
        'danger'
    )

    return redirect(
        url_for('owner_dashboard')
    )


# =========================================================
# ACCEPT PAYMENT
# =========================================================

@app.route(
    '/accept_payment/<int:booking_id>',
    methods=['POST']
)

@login_required
def accept_payment(booking_id):

    if not current_user.get_id().startswith('owner-'):

        flash(
            'Only owners can accept payments',
            'danger'
        )

        return redirect(url_for('index'))

    owner_id = int(current_user.get_id().split('-')[1])

    booking = get_owner_booking_or_redirect(booking_id, owner_id)

    if not booking:
        return redirect(url_for('owner_dashboard'))

    if booking.status != 'Active':

        flash(
            'Payment cannot be accepted for this booking',
            'warning'
        )

        return redirect(url_for('owner_dashboard'))

    booking.status = 'Payment Accepted'

    db.session.commit()

    flash(
        'Payment accepted successfully',
        'success'
    )

    return redirect(
        url_for('owner_dashboard')
    )


# =========================================================
# REJECT PAYMENT
# =========================================================

@app.route(
    '/reject_payment/<int:booking_id>',
    methods=['POST']
)

@login_required
def reject_payment(booking_id):

    if not current_user.get_id().startswith('owner-'):

        flash(
            'Only owners can reject payments',
            'danger'
        )

        return redirect(url_for('index'))

    owner_id = int(current_user.get_id().split('-')[1])

    booking = get_owner_booking_or_redirect(booking_id, owner_id)

    if not booking:
        return redirect(url_for('owner_dashboard'))

    if booking.status != 'Active':

        flash(
            'Payment cannot be rejected for this booking',
            'warning'
        )

        return redirect(url_for('owner_dashboard'))

    booking.status = 'Payment Rejected'

    db.session.commit()

    flash(
        'Payment rejected',
        'danger'
    )

    return redirect(
        url_for('owner_dashboard')
    )


# =========================================================
# PDF RECEIPT
# =========================================================

@app.route('/receipt/<int:booking_id>')
@login_required
def generate_receipt(booking_id):

    booking = db.session.get(
        Booking,
        booking_id
    )

    buffer = BytesIO()

    pdf = canvas.Canvas(buffer)

    pdf.setTitle("Receipt")

    pdf.setFont(
        "Helvetica-Bold",
        18
    )

    pdf.drawString(
        180,
        800,
        "APARTMENT RECEIPT"
    )

    pdf.setFont(
        "Helvetica",
        12
    )

    pdf.drawString(
        50,
        740,
        f"Receipt ID: {booking.id}"
    )

    pdf.drawString(
        50,
        710,
        f"Resident: "
        f"{booking.resident.username}"
    )

    pdf.drawString(
        50,
        680,
        f"Apartment: "
        f"{booking.apartment.apartment_name}"
    )

    pdf.drawString(
        50,
        650,
        f"Flat Number: "
        f"{booking.apartment.flat_number}"
    )

    pdf.drawString(
        50,
        620,
        f"Amount Paid: "
        f"₹{booking.amount_paid}"
    )

    pdf.drawString(
        50,
        590,
        f"Status: "
        f"{booking.status}"
    )

    pdf.drawString(
        50,
        560,
        f"Payment Date: "
        f"{booking.payment_date.strftime('%d-%m-%Y')}"
    )

    pdf.save()

    buffer.seek(0)

    response = make_response(
        buffer.getvalue()
    )

    response.headers[
        'Content-Type'
    ] = 'application/pdf'

    response.headers[
        'Content-Disposition'
    ] = (
        f'attachment; '
        f'filename=receipt_{booking.id}.pdf'
    )

    return response


# =========================================================
# MAIN
# =========================================================
if __name__ == '__main__':

    with app.app_context():

        db.create_all()

        admin_exists = Admin.query.filter_by(
            username='admin'
        ).first()

        if not admin_exists:

            admin = Admin(
                username='admin',
                password=generate_password_hash(
                    'admin123'
                )
            )

            db.session.add(admin)

            db.session.commit()

    app.run(
        debug=True,
        port=5001
    )