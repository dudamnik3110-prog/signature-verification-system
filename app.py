from flask import Flask, render_template, request, redirect
import sqlite3
import os
import cv2
import numpy as np
import base64

app = Flask(__name__)
app.secret_key = "secretkey"

UPLOAD_FOLDER = "static/signatures"

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


# ---------------- DATABASE ---------------- #

def init_db():

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        password TEXT,
        signature TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()


# ---------------- SIGNATURE COMPARISON ---------------- #

def compare_signatures(img1_path, img2_path):

    img1 = cv2.imread(img1_path,0)
    img2 = cv2.imread(img2_path,0)

    img1 = cv2.resize(img1,(300,150))
    img2 = cv2.resize(img2,(300,150))

    diff = cv2.absdiff(img1,img2)

    score = np.mean(diff)

    similarity = max(0,100-score)

    if similarity > 80:
        return True, similarity
    else:
        return False, similarity


# ---------------- ROUTES ---------------- #

@app.route("/")
def home():
    return render_template("login.html")


# ---------------- REGISTER ---------------- #

@app.route("/register", methods=["GET","POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        signature_data = request.form.get("signature_data")
        file = request.files.get("signature_file")

        conn = sqlite3.connect("database.db")
        c = conn.cursor()

        c.execute("SELECT * FROM users WHERE email=?", (email,))
        existing = c.fetchone()

        if existing:
            conn.close()
            return "User already registered!"

        path = os.path.join(UPLOAD_FOLDER,email+"_signature.png")

        # DRAW SIGNATURE
        if signature_data:

            image_data = signature_data.split(",")[1]
            image = base64.b64decode(image_data)

            with open(path,"wb") as f:
                f.write(image)

        # UPLOAD IMAGE
        elif file and file.filename != "":
            file.save(path)

        else:
            return "Please upload or draw a signature."

        c.execute(
            "INSERT INTO users(name,email,password,signature) VALUES(?,?,?,?)",
            (name,email,password,path)
        )

        conn.commit()
        conn.close()

        return redirect("/")

    return render_template("register.html")


# ---------------- LOGIN ---------------- #

@app.route("/login", methods=["POST"])
def login():

    email = request.form["email"]
    password = request.form["password"]

    signature_data = request.form.get("signature_data")
    file = request.files.get("signature_file")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT * FROM users WHERE email=? AND password=?", (email,password))
    user = c.fetchone()

    conn.close()

    if not user:
        return "Invalid Login"

    stored_signature = user[4]

    test_path = os.path.join(UPLOAD_FOLDER,email+"_test.png")

    # DRAW SIGNATURE
    if signature_data:

        image_data = signature_data.split(",")[1]
        image = base64.b64decode(image_data)

        with open(test_path,"wb") as f:
            f.write(image)

    # UPLOAD SIGNATURE
    elif file and file.filename != "":
        file.save(test_path)

    else:
        return "Please draw or upload signature."

    result, similarity = compare_signatures(stored_signature,test_path)

    if result:
        status = f"Signature Verified ✅ ({similarity:.2f}% match)"
    else:
        status = f"Signature Not Match ❌ ({similarity:.2f}% match)"

    return render_template(
        "dashboard.html",
        name=user[1],
        status=status,
        signature=stored_signature
    )


# ---------------- RUN APP ---------------- #

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)