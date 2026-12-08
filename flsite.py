from flask import Flask, jsonify, render_template, request
import psycopg2
from psycopg2 import errors

app = Flask(__name__)

# Настройки подключения к PostgreSQL (укажите свой пароль в password)
DB_CONFIG = {
    "dbname": "application",
    "user": "postgres",
    "password": "mazik",
    "host": "127.0.0.1",
    "port": "5432",
}

ALLOWED_STATUSES = ("new", "in review", "declined", "Approved")


def get_db():
    return psycopg2.connect(**DB_CONFIG)


def check_application_data(data):
    if not isinstance(data, dict):
        return "Ожидается JSON-объект", 400

    full_name = str(data.get("full_name", "")).strip()
    group_name = str(data.get("group_name", "")).strip()
    phone = str(data.get("phone", "")).strip()
    birth_year = data.get("birth_year")

    if not full_name or not group_name or not phone or birth_year is None:
        return "Заполните все обязательные поля", 400

    if len(full_name) < 3 or len(full_name) > 150:
        return "ФИО должно быть от 3 до 150 символов", 422

    if len(group_name) < 2 or len(group_name) > 20:
        return "Учебная группа должна быть от 2 до 20 символов", 422

    try:
        birth_year = int(birth_year)
    except (TypeError, ValueError):
        return "Год рождения должен быть целым числом", 422

    if birth_year < 1950 or birth_year > 2015:
        return "Год рождения должен быть от 1950 до 2015", 422

    return None, None


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/apply")
def apply_page():
    return render_template("apply.html")


@app.route("/applications")
def applications_page():
    return render_template("applications.html")


@app.route("/manage")
def manage_page():
    return render_template("manage.html")


@app.route("/api/applications", methods=["GET"])
def get_applications():
    status = request.args.get("status", "").strip()
    search = request.args.get("search", "").strip()

    if status and status not in ALLOWED_STATUSES:
        return jsonify({"error": "Недопустимое значение параметра status"}), 400

    sql = """
        SELECT a.id, u.full_name, u.group_name, u.phone, u.birth_year,
               a.status, a.staff_comment, a.created_at, a.decision_date
        FROM admin a
        JOIN users u ON u.id = a.admin_id
        WHERE 1=1
    """
    params = []

    if status:
        sql += " AND a.status = %s"
        params.append(status)

    if search:
        sql += " AND (u.full_name ILIKE %s OR u.group_name ILIKE %s)"
        like_val = f"%{search}%"
        params.extend([like_val, like_val])

    sql += " ORDER BY a.id DESC"

    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()

    items = []
    for row in rows:
        items.append({
            "id": row[0],
            "full_name": row[1],
            "group_name": row[2],
            "phone": row[3],
            "birth_year": row[4],
            "status": row[5],
            "staff_comment": row[6],
            "created_at": row[7].strftime("%Y-%m-%d %H:%M") if row[7] else None,
            "decision_date": row[8].strftime("%Y-%m-%d %H:%M") if row[8] else None,
        })
    return jsonify(items), 200


@app.route("/api/applications", methods=["POST"])
def create_application():
    data = request.get_json(silent=True)
    err_msg, err_code = check_application_data(data)
    if err_msg:
        return jsonify({"error": err_msg}), err_code

    full_name = data["full_name"].strip()
    group_name = data["group_name"].strip()
    phone = data["phone"].strip()
    birth_year = int(data["birth_year"])

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (full_name, group_name, phone, birth_year)
                VALUES (%s, %s, %s, %s)
                RETURNING id
                """,
                (full_name, group_name, phone, birth_year),
            )
            user_id = cur.fetchone()[0]

            cur.execute(
                """
                INSERT INTO admin (admin_id, status)
                VALUES (%s, 'new')
                RETURNING id, created_at
                """,
                (user_id,),
            )
            app_id, created_at = cur.fetchone()
        conn.commit()
    except errors.UniqueViolation:
        conn.rollback()
        return jsonify({"error": "Заявитель с таким телефоном уже существует"}), 409
    finally:
        conn.close()

    return jsonify({
        "id": app_id,
        "status": "new",
        "created_at": created_at.strftime("%Y-%m-%d %H:%M"),
    }), 201


@app.route("/api/applications/<int:app_id>", methods=["GET"])
def get_one_application(app_id):
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT a.id, u.full_name, u.group_name, u.phone, u.birth_year,
                       a.status, a.staff_comment, a.created_at, a.decision_date
                FROM admin a
                JOIN users u ON u.id = a.admin_id
                WHERE a.id = %s
                """,
                (app_id,),
            )
            row = cur.fetchone()

    if not row:
        return jsonify({"error": "Заявка не найдена"}), 404

    return jsonify({
        "id": row[0],
        "full_name": row[1],
        "group_name": row[2],
        "phone": row[3],
        "birth_year": row[4],
        "status": row[5],
        "staff_comment": row[6],
        "created_at": row[7].strftime("%Y-%m-%d %H:%M") if row[7] else None,
        "decision_date": row[8].strftime("%Y-%m-%d %H:%M") if row[8] else None,
    }), 200


@app.route("/api/applications/<int:app_id>/status", methods=["PATCH"])
def update_status(app_id):
    data = request.get_json(silent=True) or {}
    new_status = data.get("status", "")
    comment = data.get("staff_comment")

    if new_status not in ALLOWED_STATUSES:
        return jsonify({"error": "Недопустимое значение статуса"}), 400

    with get_db() as conn:
        with conn.cursor() as cur:
            if new_status in ("Approved", "declined"):
                cur.execute(
                    """
                    UPDATE admin
                    SET status = %s, staff_comment = %s, decision_date = now()
                    WHERE id = %s
                    RETURNING decision_date
                    """,
                    (new_status, comment, app_id),
                )
            else:
                cur.execute(
                    """
                    UPDATE admin
                    SET status = %s, staff_comment = %s
                    WHERE id = %s
                    RETURNING decision_date
                    """,
                    (new_status, comment, app_id),
                )
            row = cur.fetchone()
        conn.commit()

    if not row:
        return jsonify({"error": "Заявка не найдена"}), 404

    return jsonify({
        "id": app_id,
        "status": new_status,
        "staff_comment": comment,
        "decision_date": row[0].strftime("%Y-%m-%d %H:%M") if row[0] else None,
    }), 200


if __name__ == "__main__":
    app.run(debug=True)