import os

from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import apology, login_required, lookup, usd

# Configure application
app = Flask(__name__)

# Custom filter
app.jinja_env.filters["usd"] = usd

# Configure session to use filesystem (instead of signed cookies)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Configure CS50 Library to use SQLite database
db = SQL("sqlite:///finance.db")

@app.after_request
def after_request(response):
    """Ensure responses aren't cached"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


@app.route("/")
@login_required
def index():
    user_i = session["user_id"]

    rows1 = db.execute(
            "SELECT symbol, SUM(shares) AS total_shares FROM transactions WHERE user_id = ? GROUP BY symbol HAVING SUM(shares) > 0", user_i
        )
    grand_total = 0
    cash_rows = db.execute("SELECT cash FROM users WHERE id = ?", user_i)
    cash = cash_rows[0]["cash"] if len(cash_rows) == 1 else 0
    for row in rows1:
        quote = lookup(row["symbol"])          # returns dict like {"price": 221.47, ...}
        price = quote["price"]

        row["price"] = price                   # append to existing dict
        row["total"] = row["total_shares"] * price

        grand_total += row["total"]





    return render_template("index.html", rr =rows1,total = grand_total, balance = cash)


@app.route("/buy", methods=["GET", "POST"])
@login_required
def buy():
    """Buy shares of stock"""
    user_i = session["user_id"]
    rows = db.execute(
            "SELECT cash FROM users WHERE id = ?", user_i)


        # Ensure username exists and password is correct

    if request.method == "POST":
        symbol = request.form.get("symbol")
        shares_str = request.form.get("shares")
        quoted = lookup(symbol)
        if not shares_str.isdigit():
            return apology("shares must be a positive integer", 400)
        shares = int(shares_str)

        if not quoted or not request.form.get("symbol"):
            return apology("must provide right symbol", 400)
        if shares <= 0:
            return apology("must provide positive number", 400)
        if rows[0]["cash"] < shares*quoted["price"]:
            return apology("Not enough money", 400)
        if quoted is None:
            return apology("invalid symbol", 400)

        if not symbol:
            return apology("must provide symbol", 400)

        if quoted is None:
            return apology("invalid symbol", 400)

        # Shares validation FIRST



        db.execute("INSERT INTO transactions (user_id,symbol,shares,price) VALUES (?,?,?,?)",user_i,request.form.get("symbol"),shares,quoted["price"])
        rc = rows[0]["cash"] - shares*quoted["price"]
        db.execute("UPDATE users SET cash = ? WHERE id = ?",rc, user_i)
        return redirect("/")

    else:
        return render_template("buy.html")



@app.route("/history")
@login_required
def history():
    """Show history of transactions"""
    user_i = session["user_id"]

    rows1 = db.execute(
            "SELECT * FROM transactions WHERE user_id = ?", user_i
        )

    return render_template("history.html", rr = rows1)



@app.route("/login", methods=["GET", "POST"])
def login():
    """Log user in"""

    # Forget any user_id
    session.clear()

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":
        # Ensure username was submitted
        if not request.form.get("username"):
            return apology("must provide username", 400)

        # Ensure password was submitted
        elif not request.form.get("password"):
            return apology("must provide password", 400)

        # Query database for username
        rows = db.execute(
            "SELECT * FROM users WHERE username = ?", request.form.get("username")
        )

        # Ensure username exists and password is correct
        if len(rows) != 1 or not check_password_hash(
            rows[0]["hash"], request.form.get("password")
        ):
            return apology("invalid username and/or password", 400)

        # Remember which user has logged in
        session["user_id"] = rows[0]["id"]

        # Redirect user to home page
        return redirect("/")

    # User reached route via GET (as by clicking a link or via redirect)
    else:
        return render_template("login.html")


@app.route("/logout")
def logout():
    """Log user out"""

    # Forget any user_id
    session.clear()

    # Redirect user to login form
    return redirect("/")


@app.route("/quote", methods=["GET", "POST"])
@login_required
def quote():
    if request.method == "POST":
        quoted = lookup(request.form.get("symbol"))
        if not quoted:
            return apology("must provide right symbol", 400)
        if quoted is None:
            return apology("invalid symbol", 400)
        else:
            return render_template("quoted.html",value =quoted)
    else:
        return render_template("quote.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Register user"""
    if request.method == "POST":
        # Ensure username was submitted
        if not request.form.get("username"):
            return apology("must provide username", 400)

        # Ensure password was submitted
        elif not request.form.get("password"):
            return apology("must provide password", 400)

        elif not request.form.get("confirmation"):
            return apology("must provide password", 400)

        elif not request.form.get("confirmation") == request.form.get("password"):
            return apology(" passwords dont match", 400)

        # Query database for username
        rows = db.execute(
            "SELECT * FROM users WHERE username = ?", request.form.get("username")
        )

        # Ensure username exists and password is correct
        if len(rows) != 0 :
            return apology("Username already taken", 400)
        hashed_password = generate_password_hash(request.form.get("password"), method='scrypt', salt_length=16)
        db.execute("INSERT INTO users (username, hash) VALUES (?, ?)",request.form.get("username"),hashed_password)
        return redirect("/login")
    else:
        return render_template("register.html")



@app.route("/sell", methods=["GET", "POST"])
@login_required
def sell():

    user_i = session["user_id"]
    rows = db.execute(
            "SELECT cash FROM users WHERE id = ?", user_i)
    cash_1 = rows[0]["cash"]

    rows1 = db.execute(
            "SELECT symbol, SUM(shares) AS total_shares FROM transactions WHERE user_id = ? GROUP BY symbol HAVING SUM(shares) > 0", user_i
        )


        # Ensure username exists and password is correct


    if request.method == "POST":
        symbol = request.form.get("symbol")
        shares_str = (request.form.get("shares") or "").strip()
        quoted = lookup(symbol)
        if not shares_str.isdigit():
            return apology("shares must be a positive integer", 400)
        shares = int(shares_str)
        if not quoted or not symbol:
            return apology("must provide right symbol", 400)
        if shares <= 0:
            return apology("must provide positive number", 400)
        if quoted is None:
            return apology("invalid symbol", 400)
        for x in rows1:
            if x["symbol"] == symbol:
                if shares > x["total_shares"]:
                    return apology("too many shares", 400)
                break
        else:
            return apology("You dont own it", 400)
        shares = -shares

        db.execute("INSERT INTO transactions (user_id,symbol,shares,price) VALUES (?,?,?,?)",user_i,request.form.get("symbol"),shares,quoted["price"])
        rc = rows[0]["cash"] - shares*quoted["price"]
        db.execute("UPDATE users SET cash = ? WHERE id = ?",rc, user_i)
        return redirect("/")

    else:
        return render_template("sell.html",symbols=[r["symbol"] for r in rows1])

@app.route("/add_cash", methods=["GET", "POST"])
@login_required
def add_cash():
    if request.method == "POST":
        amount_str = (request.form.get("amount") or "").strip()

        try:
            amount = float(amount_str)
        except ValueError:
            return apology("invalid amount", 400)

        if amount <= 0:
            return apology("amount must be positive", 400)

        user_id = session["user_id"]
        db.execute("UPDATE users SET cash = cash + ? WHERE id = ?", amount, user_id)
        return redirect("/")

    else:
        return render_template("add_cash.html")
