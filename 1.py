from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
import pandas as pd
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import os

app = Flask(__name__)
app.secret_key = "1234"  # For session management

# Dummy user credentials (Replace with a database in production)
users = {"admin": "password123", "user1": "mypassword"}

# Load the financial data
DATA_PATH = r"C:\\Users\\rahul\\Desktop\\ProfitAndLoss (3).csv"

def load_data():
    try:
        if DATA_PATH.endswith('.xls') or DATA_PATH.endswith('.xlsx'):
            df = pd.read_excel(DATA_PATH, skiprows=3)
        elif DATA_PATH.endswith('.csv'):
            df = pd.read_csv(DATA_PATH, skiprows=3)
        else:
            raise ValueError("Unsupported file format")
        return df
    except Exception as e:
        print(f"Error loading data: {e}")
        return None

data = load_data()

if data is not None:
    data.columns = ["Particulars", "Revenue (USD)", "Revenue (KSH)"]
    data.dropna(subset=["Particulars"], inplace=True)
    data["Particulars"] = data["Particulars"].str.lower()

    # TF-IDF Setup
    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(data["Particulars"])
else:
    print("Failed to load financial data!")

# ---- ROUTES ---- #

@app.route("/", methods=["GET"])
def login_page():
    return render_template("chat.html")

@app.route("/login", methods=["POST"])
def handle_login():
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form

    username = data.get("username")
    password = data.get("password")

    if username in users and users[username] == password:
        session["user"] = username
        return jsonify({"success": True})

    return jsonify({"success": False, "message": "Invalid username or password"}), 401

@app.route("/chatbot")
def chatbot():
    if "user" not in session:
        return redirect(url_for("login_page"))
    return render_template("index.html")

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login_page"))

@app.route("/chat", methods=["POST"])
def chat():
    if "user" not in session:
        return jsonify({"response": "Please log in to use the chatbot."})

    user_message = request.json.get("message")
    print("User Query:", user_message)  # Debugging
    response = get_financial_details(user_message)

    return jsonify({"response": response})


def get_financial_details(query):
    if data is None:
        return "Error: Financial data not loaded."

    query = query.lower().strip()

    # Greeting
    if re.search(r"\b(hi|hello|hey)\b", query):
        return "Hello! How can I assist you with financial data?"

    # Count total rows
    if re.search(r"\b(total\s*particulars|how\s*many\s*particulars|number\s*of\s*particulars)\b", query):
        return f"There are {data.shape[0]} particulars in the dataset."

    # Handle "total operations", "total revenue usd", "total profit"
    if re.search(r"total\s*(revenue|operations|profit)\s*(usd|ksh|amount)?", query):
        return data.to_html(index=False)

    # List all particulars
    if "list all particulars" in query:
        return "<br>".join(data["Particulars"].unique())

    # Handle specific profit terms
    profit_terms = {
        "gross profit": "gross profit",
        "operating profit": "profit/(loss) from operations",
        "profit before tax": "profit/(loss) before tax",
        "total profit": "profit/(loss)"
    }

    for key, value in profit_terms.items():
        if key in query:
            matched_rows = data[data["Particulars"].str.contains(value, case=False, na=False)]
            if not matched_rows.empty:
                return matched_rows.to_html(index=False)

    # TF-IDF-based similarity matching for other queries
    query_tfidf = vectorizer.transform([query])
    similarities = cosine_similarity(tfidf_matrix, query_tfidf).flatten()

    threshold = 0.2  # Adjust for better accuracy
    matched_indices = [i for i in similarities.argsort()[::-1] if similarities[i] > threshold]
    matched_particulars = data.iloc[matched_indices]

    if not matched_particulars.empty:
        return matched_particulars.to_html(index=False)

    return "No matching financial data found. Try another keyword or account number."


if __name__ == "__main__":
    app.run(debug=True, port=5002)
