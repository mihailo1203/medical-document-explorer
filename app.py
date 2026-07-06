from datetime import datetime
from pathlib import Path
from uuid import uuid4

from flask import Flask, jsonify, redirect, render_template, request, send_from_directory, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
ALLOWED_EXTENSIONS = {"pdf", "txt", "png", "jpg", "jpeg"}

app = Flask(__name__)

app.config["SECRET_KEY"] = "dev-secret-key"
app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql://postgres:aalen@localhost:5432/medizin"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

db = SQLAlchemy(app)


class PatientFall(db.Model):
    __tablename__ = "patient_fall"

    id = db.Column(db.Integer, primary_key=True)
    vorname = db.Column(db.String(100), nullable=False)
    nachname = db.Column(db.String(100), nullable=False)
    geburtsdatum = db.Column(db.Date, nullable=True)
    diagnose = db.Column(db.String(255), nullable=True)
    notiz = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    dokumente = db.relationship(
        "Dokument",
        backref="patient",
        cascade="all, delete-orphan",
        lazy=True,
    )

    @property
    def vollname(self):
        return f"{self.vorname} {self.nachname}"

    def to_dict(self):
        return {
            "id": self.id,
            "vorname": self.vorname,
            "nachname": self.nachname,
            "vollname": self.vollname,
            "geburtsdatum": self.geburtsdatum.isoformat() if self.geburtsdatum else None,
            "diagnose": self.diagnose,
            "notiz": self.notiz,
            "anzahl_dokumente": len(self.dokumente),
        }


class Dokument(db.Model):
    __tablename__ = "dokument"

    id = db.Column(db.Integer, primary_key=True)
    titel = db.Column(db.String(200), nullable=False)
    inhalt = db.Column(db.Text, nullable=True)
    kategorie = db.Column(db.String(100), nullable=False)
    dateiname = db.Column(db.String(255), nullable=True)
    original_dateiname = db.Column(db.String(255), nullable=True)
    erstellt_am = db.Column(db.DateTime, default=datetime.utcnow)

    patient_id = db.Column(db.Integer, db.ForeignKey("patient_fall.id"), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "titel": self.titel,
            "inhalt": self.inhalt,
            "kategorie": self.kategorie,
            "dateiname": self.dateiname,
            "original_dateiname": self.original_dateiname,
            "erstellt_am": self.erstellt_am.strftime("%d.%m.%Y %H:%M"),
            "patient_id": self.patient_id,
            "patient_name": self.patient.vollname if self.patient else None,
        }


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def parse_date(value):
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d").date()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/patients")
def patients_page():
    return render_template("patients.html")


@app.route("/documents")
def documents_page():
    return render_template("documents.html")


@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# ---------- REST API: Patientenfälle ----------
@app.route("/api/patients", methods=["GET"])
def api_get_patients():
    patients = PatientFall.query.order_by(PatientFall.nachname.asc()).all()
    return jsonify([p.to_dict() for p in patients])


@app.route("/api/patients/<int:patient_id>", methods=["GET"])
def api_get_patient(patient_id):
    patient = PatientFall.query.get_or_404(patient_id)
    data = patient.to_dict()
    data["dokumente"] = [d.to_dict() for d in patient.dokumente]
    return jsonify(data)


@app.route("/api/patients", methods=["POST"])
def api_create_patient():
    data = request.get_json()
    patient = PatientFall(
        vorname=data.get("vorname", "").strip(),
        nachname=data.get("nachname", "").strip(),
        geburtsdatum=parse_date(data.get("geburtsdatum")),
        diagnose=data.get("diagnose", "").strip(),
        notiz=data.get("notiz", "").strip(),
    )
    db.session.add(patient)
    db.session.commit()
    return jsonify(patient.to_dict()), 201


@app.route("/api/patients/<int:patient_id>", methods=["PUT"])
def api_update_patient(patient_id):
    patient = PatientFall.query.get_or_404(patient_id)
    data = request.get_json()
    patient.vorname = data.get("vorname", patient.vorname).strip()
    patient.nachname = data.get("nachname", patient.nachname).strip()
    patient.geburtsdatum = parse_date(data.get("geburtsdatum"))
    patient.diagnose = data.get("diagnose", patient.diagnose).strip()
    patient.notiz = data.get("notiz", patient.notiz).strip()
    db.session.commit()
    return jsonify(patient.to_dict())


@app.route("/api/patients/<int:patient_id>", methods=["DELETE"])
def api_delete_patient(patient_id):
    patient = PatientFall.query.get_or_404(patient_id)
    db.session.delete(patient)
    db.session.commit()
    return jsonify({"message": "Patientenfall gelöscht"})


# ---------- REST API: Dokumente ----------
@app.route("/api/documents", methods=["GET"])
def api_get_documents():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    patient_id = request.args.get("patient_id", "").strip()

    query = Dokument.query.join(PatientFall)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            db.or_(
                Dokument.titel.ilike(pattern),
                Dokument.inhalt.ilike(pattern),
                Dokument.kategorie.ilike(pattern),
                PatientFall.vorname.ilike(pattern),
                PatientFall.nachname.ilike(pattern),
            )
        )

    if category:
        query = query.filter(Dokument.kategorie == category)

    if patient_id:
        query = query.filter(Dokument.patient_id == int(patient_id))

    documents = query.order_by(Dokument.erstellt_am.desc()).all()
    return jsonify([d.to_dict() for d in documents])


@app.route("/api/documents/<int:document_id>", methods=["GET"])
def api_get_document(document_id):
    document = Dokument.query.get_or_404(document_id)
    return jsonify(document.to_dict())


@app.route("/api/documents", methods=["POST"])
def api_create_document():
    file = request.files.get("file")
    saved_filename = None
    original_filename = None

    if file and file.filename:
        if not allowed_file(file.filename):
            return jsonify({"error": "Dateityp nicht erlaubt"}), 400
        original_filename = secure_filename(file.filename)
        extension = original_filename.rsplit(".", 1)[1].lower()
        saved_filename = f"{uuid4().hex}.{extension}"
        file.save(UPLOAD_FOLDER / saved_filename)

    document = Dokument(
        titel=request.form.get("titel", "").strip(),
        inhalt=request.form.get("inhalt", "").strip(),
        kategorie=request.form.get("kategorie", "").strip(),
        patient_id=int(request.form.get("patient_id")),
        dateiname=saved_filename,
        original_dateiname=original_filename,
    )
    db.session.add(document)
    db.session.commit()
    return jsonify(document.to_dict()), 201


@app.route("/api/documents/<int:document_id>", methods=["PUT"])
def api_update_document(document_id):
    document = Dokument.query.get_or_404(document_id)
    document.titel = request.form.get("titel", document.titel).strip()
    document.inhalt = request.form.get("inhalt", document.inhalt).strip()
    document.kategorie = request.form.get("kategorie", document.kategorie).strip()
    document.patient_id = int(request.form.get("patient_id", document.patient_id))

    file = request.files.get("file")
    if file and file.filename:
        if not allowed_file(file.filename):
            return jsonify({"error": "Dateityp nicht erlaubt"}), 400
        original_filename = secure_filename(file.filename)
        extension = original_filename.rsplit(".", 1)[1].lower()
        saved_filename = f"{uuid4().hex}.{extension}"
        file.save(UPLOAD_FOLDER / saved_filename)
        document.dateiname = saved_filename
        document.original_dateiname = original_filename

    db.session.commit()
    return jsonify(document.to_dict())


@app.route("/api/documents/<int:document_id>", methods=["DELETE"])
def api_delete_document(document_id):
    document = Dokument.query.get_or_404(document_id)
    if document.dateiname:
        file_path = UPLOAD_FOLDER / document.dateiname
        if file_path.exists():
            file_path.unlink()
    db.session.delete(document)
    db.session.commit()
    return jsonify({"message": "Dokument gelöscht"})


@app.route("/init-db")
def init_db():
    db.create_all()
    return redirect(url_for("index"))

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
