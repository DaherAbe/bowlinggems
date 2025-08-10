
import os
from uuid import uuid4
from flask import Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy import select, or_
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.utils import secure_filename

from db import SessionLocal, engine, Base
from models import Ball, Photo, Accessory
from storage import LocalStorage

ADMIN_USER = os.getenv("ADMIN_USER", "admin")
ADMIN_PASS = os.getenv("ADMIN_PASS", "gems123")
ALLOW_ORIGINS = os.getenv("ALLOW_ORIGINS", "*")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "LOCAL").upper()

app = Flask(__name__, static_url_path="/uploads", static_folder=UPLOAD_DIR)
CORS(app, resources={r"/api/*": {"origins": ALLOW_ORIGINS}})
Base.metadata.create_all(bind=engine)

if STORAGE_BACKEND == "LOCAL":
    storage = LocalStorage(UPLOAD_DIR, base_url="/uploads")
else:
    from storage import S3Storage
    storage = S3Storage(
        bucket=os.getenv("S3_BUCKET"),
        region=os.getenv("AWS_REGION", "us-east-1"),
        prefix=os.getenv("S3_PREFIX", "bowlinggems/uploads")
    )

@app.teardown_appcontext
def remove_session(exc):
    SessionLocal.remove()

@app.route("/api/login", methods=["POST"])
def login():
    data = request.json or {}
    if data.get("username") == ADMIN_USER and data.get("password") == ADMIN_PASS:
        return jsonify({"success": True}), 200
    return jsonify({"success": False}), 401

# Balls
@app.route("/api/balls", methods=["GET"])
def list_balls():
    q = request.args.get("search", "", type=str).strip()
    session = SessionLocal()
    stmt = select(Ball)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Ball.name.ilike(like), Ball.brand.ilike(like), Ball.serial_number.ilike(like)))
    rows = session.execute(stmt.order_by(Ball.brand, Ball.name)).scalars().all()
    data = [{
        "id": r.id, "brand": r.brand, "name": r.name, "serial_number": r.serial_number,
        "weight": r.weight, "top_weight": r.top_weight, "pin_distance": r.pin_distance,
        "inventory_count": r.inventory_count, "owner": r.owner,
        "cost": float(r.cost) if r.cost is not None else None,
        "price": float(r.price) if r.price is not None else None,
        "position": r.position, "notes": r.notes,
    } for r in rows]
    session.close()
    return jsonify({"items": data})

@app.route("/api/balls/<int:ball_id>", methods=["GET"])
def get_ball(ball_id):
    session = SessionLocal()
    b = session.get(Ball, ball_id)
    if not b:
        session.close()
        return jsonify({"error": "not found"}), 404
    data = {
        "id": b.id, "brand": b.brand, "name": b.name, "serial_number": b.serial_number,
        "weight": b.weight, "top_weight": b.top_weight, "pin_distance": b.pin_distance,
        "inventory_count": b.inventory_count, "owner": b.owner, "cost": float(b.cost) if b.cost is not None else None,
        "price": float(b.price) if b.price is not None else None, "position": b.position, "notes": b.notes
    }
    session.close()
    return jsonify(data)

@app.route("/api/balls", methods=["POST"])
def create_ball():
    p = request.json or {}
    name = (p.get("name") or "").strip()
    if not name:
        return jsonify({"error": "name is required"}), 400
    ball = Ball(
        brand=(p.get("brand") or "").strip() or None, name=name,
        serial_number=(p.get("serial_number") or "").strip() or None,
        weight=(p.get("weight") or "").strip() or None,
        top_weight=(p.get("top_weight") or "").strip() or None,
        pin_distance=(p.get("pin_distance") or "").strip() or None,
        inventory_count=int(p.get("inventory_count") or 1),
        owner=(p.get("owner") or "BG").strip() or "BG",
        cost=p.get("cost"), price=p.get("price"),
        position=(p.get("position") or "").strip() or None,
        notes=(p.get("notes") or "").strip() or None,
    )
    session = SessionLocal()
    try:
        session.add(ball); session.commit(); session.refresh(ball)
        return jsonify({"id": ball.id}), 201
    except SQLAlchemyError as e:
        session.rollback(); return jsonify({"error": str(e)}), 500
    finally:
        session.close()

@app.route("/api/balls/<int:ball_id>", methods=["PUT"])
def update_ball(ball_id):
    p = request.json or {}
    session = SessionLocal()
    ball = session.get(Ball, ball_id)
    if not ball:
        session.close(); return jsonify({"error": "not found"}), 404
    for field in ["brand","name","serial_number","weight","top_weight","pin_distance","owner","position","notes"]:
        if field in p: setattr(ball, field, (p.get(field) or "").strip() or None)
    if "inventory_count" in p: ball.inventory_count = int(p.get("inventory_count") or 0)
    if "cost" in p: ball.cost = p.get("cost")
    if "price" in p: ball.price = p.get("price")
    try:
        session.commit(); return jsonify({"ok": True})
    except SQLAlchemyError as e:
        session.rollback(); return jsonify({"error": str(e)}), 500
    finally:
        session.close()

@app.route("/api/balls/<int:ball_id>", methods=["DELETE"])
def delete_ball(ball_id):
    session = SessionLocal()
    ball = session.get(Ball, ball_id)
    if not ball:
        session.close(); return jsonify({"error": "not found"}), 404
    try:
        if isinstance(storage, LocalStorage):
            for p in ball.photos:
                try: os.remove(os.path.join(UPLOAD_DIR, p.path))
                except FileNotFoundError: pass
        session.delete(ball); session.commit(); return jsonify({"ok": True})
    except SQLAlchemyError as e:
        session.rollback(); return jsonify({"error": str(e)}), 500
    finally:
        session.close()

ALLOWED_EXT = {"png", "jpg", "jpeg", "webp", "gif"}

@app.route("/api/balls/<int:ball_id>/photos", methods=["GET"])
def list_photos(ball_id):
    session = SessionLocal()
    ball = session.get(Ball, ball_id)
    if not ball:
        session.close(); return jsonify({"error": "not found"}), 404
    out = []
    for p in ball.photos:
        url = f"/uploads/{p.path}" if isinstance(storage, LocalStorage) else p.path
        out.append({"id": p.id, "url": url, "caption": p.caption})
    session.close(); return jsonify({"items": out})

@app.route("/api/balls/<int:ball_id>/photos", methods=["POST"])
def upload_photo(ball_id):
    session = SessionLocal()
    ball = session.get(Ball, ball_id)
    if not ball:
        session.close(); return jsonify({"error": "not found"}), 404
    if "file" not in request.files:
        session.close(); return jsonify({"error": "file is required (multipart/form-data)"}), 400
    f = request.files["file"]
    if not f.filename:
        session.close(); return jsonify({"error": "empty filename"}), 400
    ext = f.filename.rsplit(".", 1)[-1].lower() if "." in f.filename else ""
    if ext not in ALLOWED_EXT:
        session.close(); return jsonify({"error": "unsupported file type"}), 400
    key = os.path.join("balls", str(ball_id), f"{uuid4().hex}.{ext}")
    if isinstance(storage, LocalStorage):
        url = storage.save_file(f, key); photo_path = key; public_url = url
    else:
        url = storage.save_file(f, key); photo_path = url; public_url = url
    photo = Photo(ball_id=ball_id, path=photo_path, caption=request.form.get("caption"))
    try:
        session.add(photo); session.commit(); session.refresh(photo)
        return jsonify({"id": photo.id, "url": public_url})
    except SQLAlchemyError as e:
        session.rollback(); return jsonify({"error": str(e)}), 500
    finally:
        session.close()

@app.route("/api/balls/<int:ball_id>/photos/<int:photo_id>", methods=["DELETE"])
def delete_photo(ball_id, photo_id):
    session = SessionLocal()
    photo = session.get(Photo, photo_id)
    if not photo or photo.ball_id != ball_id:
        session.close(); return jsonify({"error": "not found"}), 404
    try:
        if isinstance(storage, LocalStorage):
            try: os.remove(os.path.join(UPLOAD_DIR, photo.path))
            except FileNotFoundError: pass
        session.delete(photo); session.commit(); return jsonify({"ok": True})
    except SQLAlchemyError as e:
        session.rollback(); return jsonify({"error": str(e)}), 500
    finally:
        session.close()

# Accessories CRUD
@app.route("/api/accessories", methods=["GET"])
def list_accessories():
    q = request.args.get("search", "", type=str).strip()
    session = SessionLocal()
    stmt = select(Accessory)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Accessory.name.ilike(like), Accessory.brand.ilike(like)))
    rows = session.execute(stmt.order_by(Accessory.brand, Accessory.name)).scalars().all()
    data = [{
        "id": r.id, "brand": r.brand, "name": r.name, "owner": r.owner,
        "quantity": r.quantity, "cost": float(r.cost) if r.cost is not None else None, "position": r.position,
    } for r in rows]
    session.close(); return jsonify({"items": data})

@app.route("/api/accessories", methods=["POST"])
def create_accessory():
    p = request.json or {}
    name = (p.get("name") or "").strip()
    if not name: return jsonify({"error": "name is required"}), 400
    acc = Accessory(
        brand=(p.get("brand") or "").strip() or None, name=name,
        owner=(p.get("owner") or "BG").strip() or "BG",
        quantity=int(p.get("quantity") or 0), cost=p.get("cost"),
        position=(p.get("position") or "").strip() or None,
    )
    session = SessionLocal()
    try:
        session.add(acc); session.commit(); session.refresh(acc); return jsonify({"id": acc.id}), 201
    except SQLAlchemyError as e:
        session.rollback(); return jsonify({"error": str(e)}), 500
    finally:
        session.close()

@app.route("/api/accessories/<int:acc_id>", methods=["PUT"])
def update_accessory(acc_id):
    p = request.json or {}
    session = SessionLocal()
    acc = session.get(Accessory, acc_id)
    if not acc: session.close(); return jsonify({"error": "not found"}), 404
    for field in ["brand","name","owner","position"]:
        if field in p: setattr(acc, field, (p.get(field) or "").strip() or None)
    if "quantity" in p: acc.quantity = max(int(p.get("quantity") or 0), 0)
    if "cost" in p: acc.cost = p.get("cost")
    try:
        session.commit(); return jsonify({"ok": True})
    except SQLAlchemyError as e:
        session.rollback(); return jsonify({"error": str(e)}), 500
    finally:
        session.close()

@app.route("/api/accessories/<int:acc_id>", methods=["DELETE"])
def delete_accessory(acc_id):
    session = SessionLocal()
    acc = session.get(Accessory, acc_id)
    if not acc: session.close(); return jsonify({"error": "not found"}), 404
    try:
        session.delete(acc); session.commit(); return jsonify({"ok": True})
    except SQLAlchemyError as e:
        session.rollback(); return jsonify({"error": str(e)}), 500
    finally:
        session.close()

@app.route("/api/seed", methods=["POST"])
def seed():
    session = SessionLocal()
    if session.query(Ball).count() == 0:
        session.add_all([
            Ball(brand="Storm", name="Hy-Road", weight="15 lb", top_weight="2.5 oz", pin_distance='3.5"', inventory_count=1, owner="BG", position="A1"),
            Ball(brand="Storm", name="Pitch Black", weight="15 lb", top_weight="2.0 oz", pin_distance='3-4"', inventory_count=1, owner="BG", position="A2"),
        ])
    if session.query(Accessory).count() == 0:
        session.add_all([
            Accessory(brand="Storm", name="Three-Ball Tote", owner="BG", quantity=2, cost=79.99, position="B1"),
            Accessory(brand="Dexter", name="Mens SST 8 Pro", owner="BG", quantity=1, cost=149.99, position="B2"),
        ])
    session.commit(); session.close(); return jsonify({"ok": True})

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_DEBUG") == "1")
