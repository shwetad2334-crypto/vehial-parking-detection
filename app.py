from flask import (
    Flask,
    render_template,
    request,
    redirect,
    session,
    flash
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from werkzeug.utils import secure_filename

from database import get_connection, init_database

import os

# YOLO
try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None


# =========================================================
# FLASK APP
# =========================================================

app = Flask(__name__)

app.secret_key = "smart_parking_project_secret_key"


# =========================================================
# BASE DIRECTORY
# =========================================================

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


# =========================================================
# FOLDERS
# =========================================================

UPLOAD_FOLDER = os.path.join(
    BASE_DIR,
    "static",
    "uploads"
)

RESULT_FOLDER = os.path.join(
    BASE_DIR,
    "static",
    "results"
)

MODEL_FOLDER = os.path.join(
    BASE_DIR,
    "model"
)


os.makedirs(UPLOAD_FOLDER, exist_ok=True)

os.makedirs(RESULT_FOLDER, exist_ok=True)

os.makedirs(MODEL_FOLDER, exist_ok=True)


app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

app.config["RESULT_FOLDER"] = RESULT_FOLDER


# =========================================================
# ALLOWED IMAGE FILES
# =========================================================

ALLOWED_EXTENSIONS = {
    "png",
    "jpg",
    "jpeg",
    "webp"
}


def allowed_file(filename):

    return (
        "." in filename
        and
        filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


# =========================================================
# DATABASE INITIALIZE
# =========================================================

init_database()


# =========================================================
# YOLO MODEL
# =========================================================

MODEL_PATH = os.path.join(
    MODEL_FOLDER,
    "yolov8n.pt"
)

model = None

if YOLO is not None:

    if os.path.exists(MODEL_PATH):

        try:

            model = YOLO(MODEL_PATH)

            print("YOLO model loaded successfully.")

        except Exception as e:

            print("YOLO model loading error:", e)

    else:

        print(
            "WARNING: yolov8n.pt not found in model folder."
        )

else:

    print(
        "WARNING: ultralytics is not installed."
    )


# =========================================================
# LOGIN CHECK
# =========================================================

def login_required():

    return "user_id" in session


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():

    return render_template("home.html")


# =========================================================
# REGISTER
# =========================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()

        email = request.form.get("email", "").strip()

        password = request.form.get("password", "")

        if not name or not email or not password:

            flash("Please fill all fields.")

            return redirect("/register")

        hashed_password = generate_password_hash(
            password
        )

        conn = get_connection()

        try:

            conn.execute(
                """
                INSERT INTO users
                (name, email, password)
                VALUES (?, ?, ?)
                """,
                (
                    name,
                    email,
                    hashed_password
                )
            )

            conn.commit()

            flash(
                "Registration successful! Please login."
            )

            return redirect("/login")

        except Exception as e:

            print("Register error:", e)

            flash(
                "Email already registered."
            )

        finally:

            conn.close()

    return render_template("register.html")


# =========================================================
# LOGIN
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )

        conn = get_connection()

        user = conn.execute(
            """
            SELECT *
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(
            user["password"],
            password
        ):

            session["user_id"] = user["id"]

            session["user_name"] = user["name"]

            session["user_email"] = user["email"]

            return redirect("/dashboard")

        flash(
            "Invalid email or password."
        )

    return render_template("login.html")


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/dashboard")
def dashboard():

    if not login_required():

        return redirect("/login")

    conn = get_connection()

    # Total vehicle records

    total_vehicles = conn.execute(
        """
        SELECT COUNT(*)
        FROM vehicle_records
        WHERE user_id = ?
        """,
        (session["user_id"],)
    ).fetchone()[0]

    # Occupied slots

    occupied_slots = conn.execute(
        """
        SELECT COUNT(*)
        FROM parking_slots
        WHERE status = 'Occupied'
        """
    ).fetchone()[0]

    # Total slots

    total_slots = conn.execute(
        """
        SELECT COUNT(*)
        FROM parking_slots
        """
    ).fetchone()[0]

    available_slots = (
        total_slots - occupied_slots
    )

    conn.close()

    return render_template(
        "dashboard.html",

        total_vehicles=total_vehicles,

        occupied_slots=occupied_slots,

        available_slots=available_slots,

        total_slots=total_slots
    )


# =========================================================
# PARKING DETECTION
# =========================================================

@app.route(
    "/parking_detection",
    methods=["GET", "POST"]
)
def parking_detection():

    if not login_required():

        return redirect("/login")

    occupied = 0

    total_slots = 10

    available = total_slots

    image = None

    vehicle_types = []

    if request.method == "POST":

        if "image" not in request.files:

            flash("Please select an image.")

            return redirect(
                "/parking_detection"
            )

        file = request.files["image"]

        if file.filename == "":

            flash("Please select an image.")

            return redirect(
                "/parking_detection"
            )

        if not allowed_file(file.filename):

            flash(
                "Only JPG, JPEG, PNG and WEBP files are allowed."
            )

            return redirect(
                "/parking_detection"
            )

        if model is None:

            flash(
                "YOLO model is not available. Put yolov8n.pt inside model folder."
            )

            return render_template(
                "parking_detection.html",

                occupied=0,

                available=total_slots,

                total_slots=total_slots,

                image=None,

                vehicle_types=[]
            )

        # -------------------------------------------------
        # SAVE UPLOADED IMAGE
        # -------------------------------------------------

        filename = secure_filename(
            file.filename
        )

        upload_path = os.path.join(
            UPLOAD_FOLDER,
            filename
        )

        file.save(upload_path)

        try:

            # -------------------------------------------------
            # YOLO DETECTION
            # -------------------------------------------------

            results = model(upload_path)

            result = results[0]

            # Number of detected objects

            occupied = len(result.boxes)

            # Available parking slots

            available = max(
                total_slots - occupied,
                0
            )

            # -------------------------------------------------
            # DETECTED VEHICLE TYPES
            # -------------------------------------------------

            if result.boxes is not None:

                for cls in result.boxes.cls:

                    class_id = int(cls.item())

                    names = result.names

                    vehicle_name = names.get(
                        class_id,
                        "Vehicle"
                    )

                    vehicle_types.append(
                        vehicle_name
                    )

            # -------------------------------------------------
            # SAVE RESULT IMAGE
            # -------------------------------------------------

            result_filename = (
                "result_" + filename
            )

            result_path = os.path.join(
                RESULT_FOLDER,
                result_filename
            )

            result.save(
                filename=result_path
            )

            image = result_filename

            # -------------------------------------------------
            # SAVE VEHICLE RECORDS
            # -------------------------------------------------

            conn = get_connection()

            # Find available slot

            slot = conn.execute(
                """
                SELECT slot_number
                FROM parking_slots
                WHERE status = 'Available'
                ORDER BY id
                LIMIT 1
                """
            ).fetchone()

            slot_number = None

            if slot:

                slot_number = slot["slot_number"]

                conn.execute(
                    """
                    UPDATE parking_slots
                    SET status = 'Occupied'
                    WHERE slot_number = ?
                    """,
                    (slot_number,)
                )

            # -------------------------------------------------
            # INSERT ONE RECORD PER DETECTED VEHICLE
            # -------------------------------------------------

            for i, vehicle_type in enumerate(
                vehicle_types
            ):

                confidence = None

                if result.boxes.conf is not None:

                    if i < len(result.boxes.conf):

                        confidence = float(
                            result.boxes.conf[i].item()
                        ) * 100

                conn.execute(
                    """
                    INSERT INTO vehicle_records
                    (
                        user_id,
                        vehicle_type,
                        slot_number,
                        status,
                        image,
                        confidence
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        session["user_id"],
                        vehicle_type,
                        slot_number,
                        "Detected",
                        image,
                        confidence
                    )
                )

            conn.commit()

            conn.close()

        except Exception as e:

            print(
                "Detection error:",
                e
            )

            flash(
                "Vehicle detection failed."
            )

            return redirect(
                "/parking_detection"
            )

    return render_template(
        "parking_detection.html",

        occupied=occupied,

        available=available,

        total_slots=total_slots,

        image=image,

        vehicle_types=vehicle_types
    )


# =========================================================
# SLOT MANAGEMENT
# =========================================================

@app.route("/slot_management")
def slot_management():

    if not login_required():

        return redirect("/login")

    conn = get_connection()

    slots = conn.execute(
        """
        SELECT *
        FROM parking_slots
        ORDER BY id
        """
    ).fetchall()

    total_slots = len(slots)

    occupied_slots = sum(
        1
        for slot in slots
        if slot["status"] == "Occupied"
    )

    available_slots = (
        total_slots - occupied_slots
    )

    conn.close()

    return render_template(
        "slot_management.html",

        slots=slots,

        total_slots=total_slots,

        occupied_slots=occupied_slots,

        available_slots=available_slots
    )


# =========================================================
# VEHICLE RECORDS
# =========================================================

@app.route("/vehicle_records")
def vehicle_records():

    if not login_required():

        return redirect("/login")

    conn = get_connection()

    records = conn.execute(
        """
        SELECT *
        FROM vehicle_records
        WHERE user_id = ?
        ORDER BY id DESC
        """,
        (session["user_id"],)
    ).fetchall()

    total_vehicles = len(records)

    conn.close()

    return render_template(
        "vehicle_records.html",

        records=records,

        total_vehicles=total_vehicles
    )


# =========================================================
# DELETE VEHICLE RECORD
# =========================================================

@app.route(
    "/delete_vehicle/<int:vehicle_id>",
    methods=["POST"]
)
def delete_vehicle(vehicle_id):

    if not login_required():

        return redirect("/login")

    conn = get_connection()

    # Get record first

    record = conn.execute(
        """
        SELECT *
        FROM vehicle_records
        WHERE id = ?
        AND user_id = ?
        """,
        (
            vehicle_id,
            session["user_id"]
        )
    ).fetchone()

    if record:

        slot_number = record["slot_number"]

        # Delete database record

        conn.execute(
            """
            DELETE FROM vehicle_records
            WHERE id = ?
            AND user_id = ?
            """,
            (
                vehicle_id,
                session["user_id"]
            )
        )

        # Make slot available again

        if slot_number:

            conn.execute(
                """
                UPDATE parking_slots
                SET status = 'Available'
                WHERE slot_number = ?
                """,
                (slot_number,)
            )

        conn.commit()

    conn.close()

    return redirect(
        "/vehicle_records"
    )


# =========================================================
# REPORTS
# =========================================================

@app.route("/reports")
def reports():

    if not login_required():

        return redirect("/login")

    conn = get_connection()

    records = conn.execute(
        """
        SELECT *
        FROM vehicle_records
        WHERE user_id = ?
        ORDER BY id DESC
        """,
        (session["user_id"],)
    ).fetchall()

    total_vehicles = len(records)

    total_detected = len(records)

    total_cars = sum(
        1
        for r in records
        if r["vehicle_type"]
        and r["vehicle_type"].lower() == "car"
    )

    total_bikes = sum(
        1
        for r in records
        if r["vehicle_type"]
        and r["vehicle_type"].lower()
        in ["motorcycle", "motorbike", "bike"]
    )

    total_buses = sum(
        1
        for r in records
        if r["vehicle_type"]
        and r["vehicle_type"].lower() == "bus"
    )

    total_trucks = sum(
        1
        for r in records
        if r["vehicle_type"]
        and r["vehicle_type"].lower() == "truck"
    )

    conn.close()

    return render_template(
        "reports.html",

        records=records,

        total_vehicles=total_vehicles,

        total_detected=total_detected,

        total_cars=total_cars,

        total_bikes=total_bikes,

        total_buses=total_buses,

        total_trucks=total_trucks
    )


# =========================================================
# PROFILE
# =========================================================

@app.route("/profile")
def profile():

    if not login_required():

        return redirect("/login")

    conn = get_connection()

    user = conn.execute(
        """
        SELECT *
        FROM users
        WHERE id = ?
        """,
        (session["user_id"],)
    ).fetchone()

    conn.close()

    return render_template(
        "profile.html",
        user=user
    )


# =========================================================
# ABOUT
# =========================================================

@app.route("/about")
def about():

    if not login_required():

        return redirect("/login")

    return render_template(
        "about.html"
    )


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    print("")
    print("========================================")
    print(" SMART VEHICLE PARKING SYSTEM")
    print("========================================")
    print("Server starting...")
    print("Open: http://127.0.0.1:5000")
    print("========================================")
    print("")

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )