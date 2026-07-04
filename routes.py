from flask import flash, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy.orm import joinedload, selectinload

from app import app
from extensions import bcrypt, db
from models import Auction, Comment, Like, Notification, Plant, Post, Story, User, Watchlist

print("✅ routes.py loaded")


@app.template_filter("money")
def money(value):
    if value is None:
        return ""
    amount = float(value)
    if amount.is_integer():
        return f"₹{int(amount):,}"
    return f"₹{amount:,.2f}"


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.session.get(User, user_id)


def require_user():
    user = current_user()
    if not user:
        session.clear()
        return None
    return user


def workspace_context(user):
    posts = (
        Post.query.options(
            joinedload(Post.user),
            joinedload(Post.plant).selectinload(Plant.images),
            joinedload(Post.plant).selectinload(Plant.stories),
            selectinload(Post.comments).joinedload(Comment.user),
            selectinload(Post.likes),
            selectinload(Post.auctions).selectinload(Auction.bids),
            joinedload(Post.story),
        )
        .filter(Post.status == "published")
        .order_by(Post.created_at.desc())
        .all()
    )

    liked_post_ids = {
        like.post_id for like in Like.query.filter_by(user_id=user.user_id).all()
    }
    watched_plant_ids = {
        item.plant_id for item in Watchlist.query.filter_by(user_id=user.user_id).all()
    }
    watched_posts = [
        post for post in posts if post.plant_id in watched_plant_ids
    ]
    stories = (
        Story.query.options(joinedload(Story.plant))
        .filter(Story.status == "active")
        .order_by(Story.expires_at.asc())
        .limit(6)
        .all()
    )
    notifications = (
        Notification.query.filter_by(user_id=user.user_id)
        .order_by(Notification.created_at.desc())
        .limit(8)
        .all()
    )

    return {
        "active_room": "feed",
        "composer": {
            "placeholder": "Share a styling note, seasonal update, or new tree...",
            "upload_image_url": "https://images.unsplash.com/photo-1459411621453-7b03977f4bfc?auto=format&fit=crop&w=1200&q=85",
        },
        "current_user": user,
        "liked_post_ids": liked_post_ids,
        "notifications": notifications,
        "posts": posts,
        "stories": stories,
        "username": user.username,
        "watched_plant_ids": watched_plant_ids,
        "watched_posts": watched_posts,
    }


# ------------------------
# Home
# ------------------------
@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("home.html", username=session["username"])


@app.route("/workspace")
def workspace():
    user = require_user()
    if not user:
        return redirect(url_for("login"))

    return render_template("workspace_feed.html", **workspace_context(user))


# ------------------------
# Workspace JSON actions
# ------------------------
@app.post("/api/posts/<int:post_id>/like")
def toggle_like(post_id):
    user = require_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401

    post = db.session.get(Post, post_id)
    if not post:
        return jsonify({"error": "Post not found"}), 404

    existing = Like.query.filter_by(post_id=post_id, user_id=user.user_id).first()
    liked = existing is None

    if existing:
        db.session.delete(existing)
    else:
        db.session.add(Like(post_id=post_id, user_id=user.user_id))
        story = post.display_story
        if story:
            story.extend_for_like()
        if post.user_id != user.user_id:
            db.session.add(
                Notification(
                    user_id=post.user_id,
                    actor_id=user.user_id,
                    post_id=post.post_id,
                    plant_id=post.plant_id,
                    kind="like",
                    message=f"{user.username} liked your tree.",
                )
            )

    db.session.commit()

    return jsonify(
        {
            "liked": liked,
            "like_count": Like.query.filter_by(post_id=post_id).count(),
            "story_remaining": post.display_story.remaining_life if post.display_story else None,
        }
    )


@app.post("/api/plants/<int:plant_id>/watch")
def toggle_watchlist(plant_id):
    user = require_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401

    plant = db.session.get(Plant, plant_id)
    if not plant:
        return jsonify({"error": "Plant not found"}), 404

    existing = Watchlist.query.filter_by(plant_id=plant_id, user_id=user.user_id).first()
    watched = existing is None

    if existing:
        db.session.delete(existing)
    else:
        db.session.add(Watchlist(plant_id=plant_id, user_id=user.user_id))
        if plant.owner_id != user.user_id:
            db.session.add(
                Notification(
                    user_id=plant.owner_id,
                    actor_id=user.user_id,
                    plant_id=plant.plant_id,
                    kind="watch",
                    message=f"{user.username} added {plant.title} to their watchlist.",
                )
            )

    db.session.commit()

    return jsonify(
        {
            "watched": watched,
            "watch_count": Watchlist.query.filter_by(plant_id=plant_id).count(),
        }
    )


@app.post("/api/posts/<int:post_id>/comments")
def add_comment(post_id):
    user = require_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401

    post = db.session.get(Post, post_id)
    if not post:
        return jsonify({"error": "Post not found"}), 404

    payload = request.get_json(silent=True) or request.form
    text = (payload.get("comment") or "").strip()
    if not text:
        return jsonify({"error": "Comment cannot be empty"}), 400

    comment = Comment(post_id=post_id, user_id=user.user_id, comment=text)
    db.session.add(comment)
    if post.user_id != user.user_id:
        db.session.add(
            Notification(
                user_id=post.user_id,
                actor_id=user.user_id,
                post_id=post.post_id,
                plant_id=post.plant_id,
                kind="comment",
                message=f"{user.username} commented on {post.plant.title}.",
            )
        )
    db.session.commit()

    return jsonify(
        {
            "comment": {
                "id": comment.comment_id,
                "username": user.username,
                "text": comment.comment,
            },
            "comment_count": Comment.query.filter_by(post_id=post_id).count(),
        }
    ), 201


# ------------------------
# Profile/account actions
# ------------------------
@app.post("/profile")
def update_profile():
    user = require_user()
    if not user:
        return redirect(url_for("login"))

    user.full_name = request.form.get("full_name") or user.full_name
    user.store_name = request.form.get("store_name") or user.store_name
    user.city = request.form.get("city") or user.city
    user.bio = request.form.get("bio") or user.bio
    db.session.commit()
    flash("Profile updated.")
    return redirect(url_for("workspace"))


@app.post("/profile/photo")
def update_profile_photo():
    user = require_user()
    if not user:
        return redirect(url_for("login"))

    user.profile_image = request.form.get("profile_image") or user.profile_image
    db.session.commit()
    flash("Profile photo updated.")
    return redirect(url_for("workspace"))


@app.post("/profile/cover")
def update_cover_photo():
    user = require_user()
    if not user:
        return redirect(url_for("login"))

    user.cover_image = request.form.get("cover_image") or user.cover_image
    db.session.commit()
    flash("Cover image updated.")
    return redirect(url_for("workspace"))


@app.post("/account/delete")
def delete_account():
    user = require_user()
    if not user:
        return redirect(url_for("login"))

    if not user.username.startswith("test"):
        flash("Delete account is currently enabled only for test users.")
        return redirect(url_for("workspace"))

    db.session.delete(user)
    db.session.commit()
    session.clear()
    flash("Test account deleted.")
    return redirect(url_for("register"))


# ------------------------
# LOGIN
# ------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = User.query.filter(
            (User.username == username) | (User.email == username)
        ).first()

        if user and bcrypt.check_password_hash(user.password_hash, password):
            session["user_id"] = user.user_id
            session["username"] = user.username

            flash(f"Welcome back, {user.username}!")
            return redirect(url_for("home"))

        flash("Invalid username/email or password.")

    return render_template("login.html")


# ------------------------
# REGISTER
# ------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        hashed_password = bcrypt.generate_password_hash(
            request.form["password"]
        ).decode("utf-8")

        new_user = User(
            username=request.form["username"],
            email=request.form["email"],
            password_hash=hashed_password,
            full_name=request.form["full_name"],
            store_name=request.form["store_name"],
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Account created successfully!")
        return redirect(url_for("login"))

    return render_template("register.html")


# ------------------------
# FORGOT PASSWORD
# ------------------------
@app.route("/forgot-password")
def forgot_password():
    return "<h2>Forgot Password - Coming Soon</h2>"


# ------------------------
# TERMS
# ------------------------
@app.route("/terms")
def terms():
    return "<h2>Terms & Conditions - Coming Soon</h2>"


# ------------------------
# PRIVACY
# ------------------------
@app.route("/privacy")
def privacy():
    return "<h2>Privacy Policy - Coming Soon</h2>"


# ------------------------
# Log OUT
# ------------------------
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("login"))
